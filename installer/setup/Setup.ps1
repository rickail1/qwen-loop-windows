param([switch]$ConfigureOnly, [string]$PresetPath)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$utf8 = [Text.UTF8Encoding]::new($false)
$manifest = Get-Content -LiteralPath "$PSScriptRoot\downloads.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$public = Get-Content -LiteralPath "$PSScriptRoot\public-dependencies.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$matrix = Get-Content -Raw -Encoding UTF8 -LiteralPath "$PSScriptRoot/profiles.json" | ConvertFrom-Json
function Select-Profile($tier) {
    $author = $manifest.tiers.$tier.author
    if ($author -notin @('SC117','DealignAI')) { throw 'Unknown model family' }
    $target = $matrix.$author
    $public.control = $target.control
    $manifest.engine = $target.engine
    $script:controlRoot = Join-Path $root "strata/control-$($target.release)"
    $script:python = Join-Path $controlRoot 'python/python.exe'
    $script:enginePath = Join-Path $root "strata/engine-$($target.engineVersion)"
    $script:variant = Join-Path $PSScriptRoot "variants/$author"
}
function Install-ProfileFiles {
    foreach ($item in Get-ChildItem -LiteralPath "$variant/files" -File -Recurse) {
        $rel = $item.FullName.Substring("$variant/files".Length + 1)
        $dest = Join-Path $root $rel
        if (Test-Path -LiteralPath $dest -PathType Leaf) {
            Copy-Item -LiteralPath $item.FullName -Destination $dest -Force
        }
    }
}

. "$PSScriptRoot/ModelAssets.ps1"

function Get-VerifiedFile($spec, $destination) {
    $parent = Split-Path -Parent $destination
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    if (Test-Path -LiteralPath $destination) {
        if ((Get-Item -LiteralPath $destination).Length -eq $spec.bytes -and
            (-not $spec.sha256 -or (Get-FileHash -LiteralPath $destination).Hash -eq $spec.sha256)) { return }
        throw "Existing file failed verification: $destination"
    }
    $partial = "$destination.part"
    if (-not (Test-Path -LiteralPath $partial) -or (Get-Item -LiteralPath $partial).Length -ne $spec.bytes) {
        Write-Host "正在下载 $($spec.file) ($([math]::Round($spec.bytes / 1GB,2)) GiB)..."
        & "$env:SystemRoot\System32\curl.exe" --fail --location --proto '=https' --proto-redir '=https' --progress-bar --retry 3 --connect-timeout 30 --continue-at - --output $partial $spec.url
        if ($LASTEXITCODE) { throw "下载中断。请重新运行 Install.cmd 继续下载 $($spec.file)。" }
    }
    Write-Host "正在校验 $($spec.file)..."
    if ((Get-Item -LiteralPath $partial).Length -ne $spec.bytes -or
        ($spec.sha256 -and (Get-FileHash -LiteralPath $partial).Hash -ne $spec.sha256)) {
        Move-Item -LiteralPath $partial -Destination "$partial.failed-$PID"
        throw "Downloaded file failed verification. Run Start-Jan.cmd again to retry $($spec.file)."
    }
    Move-Item -LiteralPath $partial -Destination $destination
}

function Install-Jan {
    if (Test-Path -LiteralPath "$root\Jan\App\Jan-Desktop.exe") { return }
    $archive = Join-Path $PSScriptRoot $manifest.jan.file
    Get-VerifiedFile $manifest.jan $archive
    $stage = Join-Path $PSScriptRoot "jan-staging-$PID"
    Write-Host "正在解压 Jan 0.8.8..."
    & "$PSScriptRoot\7zip\7z.exe" x $archive "-o$stage" 'Jan-Desktop.exe' 'bun.exe' 'uv.exe' 'LICENSE' 'resources\*' -y -bso0 -bsp0
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath "$stage\Jan-Desktop.exe")) {
        throw 'Could not extract the official Jan package.'
    }
    & "$root\Plugins\QwenWeb\runtime\node.exe" "$root\Jan\PdfBridge\check-ui-build.cjs" "$stage\Jan-Desktop.exe" | Out-Null
    if ($LASTEXITCODE) { throw 'The downloaded Jan build did not match the pinned UI adapter.' }
    Move-Item -LiteralPath $stage -Destination "$root\Jan\App"
    Remove-Item -LiteralPath $archive
}

function Install-CoreDependencies {
    if (-not (Test-Path -LiteralPath $python)) {
        $archive = Join-Path $PSScriptRoot $public.control.file
        Get-VerifiedFile $public.control $archive
        $stage = Join-Path $PSScriptRoot "control-staging-$PID"
        Write-Host '正在解压 Strata 控制层...'
        Expand-Archive -LiteralPath $archive -DestinationPath $stage
        Copy-Item -Path "$PSScriptRoot\control-overlay\*" -Destination $stage -Recurse -Force
        if (Test-Path -LiteralPath "$variant/overlay") {
            Copy-Item -Path "$variant/overlay/*" -Destination $stage -Recurse -Force
        }
        if (-not (Test-Path -LiteralPath "$stage\python\python.exe")) {
            throw '官方 Strata 控制层中缺少 Python。'
        }
        New-Item -ItemType Directory -Path "$root\strata" -Force | Out-Null
        Move-Item -LiteralPath $stage -Destination $controlRoot
        Remove-Item -LiteralPath $archive
    }

    $node = Join-Path $root 'Plugins\QwenWeb\runtime'
    if (-not (Test-Path -LiteralPath "$node\node.exe")) {
        $archive = Join-Path $PSScriptRoot $public.node.file
        Get-VerifiedFile $public.node $archive
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        New-Item -ItemType Directory -Path $node -Force | Out-Null
        $zip = [IO.Compression.ZipFile]::OpenRead($archive)
        try {
            foreach ($file in @('LICENSE', 'node.exe')) {
                $entry = $zip.GetEntry("$($public.node.root)/$file")
                if ($null -eq $entry) { throw "官方 Node.js 安装包中缺少 $file。" }
                $pending = Join-Path $node "$file.part"
                [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $pending, $true)
                Move-Item -LiteralPath $pending -Destination (Join-Path $node $file) -Force
            }
        } finally { $zip.Dispose() }
        Remove-Item -LiteralPath $archive
    }
}

function Install-Manga {
    $app = Join-Path $root 'Plugins/MangaTranslator'
    $spec = $public.manga[0]
    if (!(Test-Path -LiteralPath $app)) {
        $archive = Join-Path $PSScriptRoot $spec.file
        Get-VerifiedFile $spec $archive
        $stage = Join-Path $PSScriptRoot ("manga-" + [guid]::NewGuid())
        & "$PSScriptRoot\7zip\7z.exe" x $archive "-o$stage" -y -bso0 -bsp0
        if ($LASTEXITCODE -or !(Test-Path -LiteralPath "$stage/packaging/python/python.exe")) {throw '漫画组件解压失败。'}
        Move-Item -LiteralPath $stage -Destination $app
        Remove-Item -LiteralPath $archive
    }
    if (!(Test-Path -LiteralPath "$app/packaging/python/python.exe") -or
        (Get-Content -LiteralPath "$app/packaging/VERSION" -Raw).Trim().TrimStart('v') -ne '3.0.4') {
        throw '漫画插件目录已有不兼容的安装，已保留原文件。'
    }
    foreach ($asset in ($public.manga | Select-Object -Skip 1 | Where-Object { !$_.unpack })) {
        Get-VerifiedFile $asset (Join-Path $app $asset.file)
    }
    # MTU loads its bundled segmenter offline. Keep existing model trees untouched.
    $target = Join-Path $app 'models/rendering/hanlp'
    if (Test-Path -LiteralPath $target) { return }
    try {
        $stage = Join-Path $PSScriptRoot ("linebreak-" + [guid]::NewGuid())
        foreach ($asset in ($public.manga | Where-Object { $_.unpack })) {
            $archive = Join-Path $PSScriptRoot $asset.file
            Get-VerifiedFile $asset $archive
            $out = Join-Path $stage $asset.unpack
            & "$PSScriptRoot/7zip/7z.exe" x $archive "-o$out" -y -bso0 -bsp0
            if ($LASTEXITCODE) { throw "无法解压 $($asset.file)" }
        }
        New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
        Write-Utf8 "$stage/linebreak.ready" '1'
        Move-Item -LiteralPath $stage -Destination $target
    } catch {
        Write-Warning "中文语义断行未安装，保留普通换行。$($_.Exception.Message)"
    }
}

function Install-DaveWeights {
    $destination = Join-Path $root 'Plugins\DAVE\weights'
    $missing = @($public.dave.weights | Where-Object {
        $file = Join-Path $destination $_.file
        -not (Test-Path -LiteralPath $file) -or (Get-Item -LiteralPath $file).Length -ne $_.bytes -or
            (Get-FileHash -LiteralPath $file).Hash -ne $_.sha256
    })
    if ($missing.Count) {
        $archive = Join-Path $PSScriptRoot $public.dave.file
        Get-VerifiedFile $public.dave $archive
        Write-Host '正在校验和解压 DAVE 权重...'
        & $python -B "$PSScriptRoot\extract-dave.py" $archive $destination
        if ($LASTEXITCODE) { throw '无法提取或校验 DAVE 权重。' }
        Remove-Item -LiteralPath $archive
    }
    Get-VerifiedFile $public.daveVerification (Join-Path $destination $public.daveVerification.file)
}

function Install-ToolDependencies {
    $uv = Join-Path $root 'Jan\App\uv.exe'
    $env:UV_CACHE_DIR = Join-Path $PSScriptRoot 'wheel-cache'
    foreach ($tool in @('PaddleOCR','YOLOE','DAVE','PDF','Crawl4AI')) {
        if (-not $features[$tool]) {continue}
        $lock = Join-Path $PSScriptRoot "$tool-wheels.txt"
        $done = Join-Path $PSScriptRoot "$tool-wheels.ready"
        if (-not (Test-Path -LiteralPath $lock)) { continue }
        $destination = if ($tool -eq 'Crawl4AI') { "$root\Plugins\Crawl4AI\lib" } elseif ($tool -eq 'DAVE') { "$root\Plugins\DAVE\deps" } else {
            if ($tool -eq 'PDF') { "$controlRoot\serve\server_parts\pdf-deps" }
            else { "$root\Plugins\$tool\runtime\Lib\site-packages" }
        }
        $probe = @{PaddleOCR='paddleocr'; YOLOE='ultralytics'; Crawl4AI='crawl4ai'; PDF='pymupdf'; DAVE='cloudpickle'}[$tool]
        if ((Test-Path -LiteralPath $done) -and (Test-Path -LiteralPath (Join-Path $destination $probe))) { continue }
        New-Item -ItemType Directory -Path $destination -Force | Out-Null
        Write-Host "正在安装 $tool 依赖..."
        & $uv --no-config --quiet pip install --python $python --target $destination --no-index --no-deps --require-hashes --link-mode copy -r $lock
        if ($LASTEXITCODE) { throw "$tool dependency download failed. Run Start-Jan.cmd again to retry." }
        if ($tool -eq 'Crawl4AI') {
            $probe = '{"html":"<article>article-reader-ok</article>","url":"https://example.org/"}' | & $python -B "$root/Plugins/Crawl4AI/extract.py"
            if ($LASTEXITCODE -ne 0 -or ($probe | ConvertFrom-Json).markdown -notmatch 'article-reader-ok') { throw 'Crawl4AI 正文提取自检失败，请重开 Install.cmd。' }
        }
        Write-Utf8 $done 'ready'
    }
    foreach ($asset in $manifest.tools) {
        if (-not $features[($asset.file -split "/")[1]]) {continue}
        Get-VerifiedFile $asset (Join-Path $root $asset.file)
    }
}

function Assert-Engine($directory) {
    foreach ($file in $manifest.engine.files) {
        $absolute = Join-Path $directory $file.path
        if (-not (Test-Path -LiteralPath $absolute -PathType Leaf) -or
            (Get-Item -LiteralPath $absolute).Length -ne $file.bytes -or
            (Get-FileHash -LiteralPath $absolute).Hash -ne $file.sha256) {
            throw "Strata engine component failed verification: $($file.path)"
        }
    }
}

function Write-Utf8($destination, $value) {
    $parent = Split-Path -Parent $destination
    if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    [IO.File]::WriteAllText($destination, $value + [Environment]::NewLine, $utf8)
}

$guard = [IO.File]::Open("$PSScriptRoot\setup.lock", 'OpenOrCreate', 'ReadWrite', 'None')
try {

    New-Item -ItemType Directory -Path "$root\logs" -Force | Out-Null
    if (-not $ConfigureOnly) {
        Write-Host '正在准备首次安装。下载与模型准备期间，请保持此窗口打开。'
        $disk = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($root))
        $planPath = Join-Path $PSScriptRoot 'install-options.json'
        $previous = if (Test-Path -LiteralPath $planPath) {Get-Content -LiteralPath $planPath -Raw -Encoding UTF8 | ConvertFrom-Json}
        if ($previous -and (Test-Path -LiteralPath "$PSScriptRoot/user-settings.json")) {
            $current = Get-Content -LiteralPath "$PSScriptRoot/user-settings.json" -Raw -Encoding UTF8 | ConvertFrom-Json
            $previous.context = $current.context
            $previous.kv = $current.kv
        }
        if ($PresetPath) {
            $plan = Get-Content -Raw -Encoding UTF8 -LiteralPath $PresetPath | ConvertFrom-Json
            foreach ($k in 'loop','pdf','ocr','vision','yolo','dave','cloak','crawl','context7','serena','jadx') {
                if ($plan.$k -isnot [bool]) { throw "Invalid option: $k" }
            }
            if (($plan.dave -and !$plan.yolo) -or ($plan.ocr -and !$plan.pdf) -or ($plan.crawl -and !$plan.cloak)) { throw 'Missing dependency' }
        } else {
            $plan = & "$PSScriptRoot/Wizard.ps1" $manifest $public $previous
        }
        if (-not $plan) {exit 20}
        if ($plan.manga -and !$plan.vision) {throw '漫画翻译需要 Qwen 图片理解。'}
        foreach ($key in 'vramMiB','ramMiB') {
            if (($plan.$key -isnot [int] -and $plan.$key -isnot [long]) -or $plan.$key -lt 0 -or $plan.$key -gt 2147483647) {
                throw "请重新选择预留显存和系统内存。无效参数 $key"
            }
        }
        Select-Profile $plan.tier
        $janExe = Join-Path $root 'Jan/App/Jan-Desktop.exe'
        if (Get-Process -Name Jan-Desktop -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $janExe}) {throw '请从托盘退出这个安装目录的 Jan，再运行安装器。'}
        if (Test-Path -LiteralPath "$PSScriptRoot/ready") {Remove-Item -LiteralPath "$PSScriptRoot/ready"}
        Write-Utf8 "$planPath.part" ($plan|ConvertTo-Json)
        Move-Item -LiteralPath "$planPath.part" -Destination $planPath -Force
        Write-Utf8 "$PSScriptRoot/model-tier.txt" $plan.tier
        $features = @{PDF=$plan.pdf;PaddleOCR=$plan.ocr;YOLOE=$plan.yolo;DAVE=$plan.dave;Crawl4AI=$plan.crawl}
        $assets = @(Get-ModelAssets $manifest $plan.tier $plan.loop $plan.vision)
        if ($plan.advanced -and !$plan.omni) {throw 'ComfyUI requires Omni'}
        $needed = if ($plan.omni) { 26GB } else { 0L }
        if ($plan.manga) { $needed += 6GB }
        foreach ($asset in $assets) {
            $target = Join-Path "$root\models" $asset.file
            if (-not (Test-Path -LiteralPath $target)) {
                $partial = Get-Item -LiteralPath "$target.part" -ErrorAction SilentlyContinue
                $needed += [Math]::Max(0L, [long]$asset.bytes - [long]$partial.Length)
            }
        }
        $primary = $manifest.tiers.($plan.tier)
        if ($primary.author -eq 'DealignAI' -and -not (Test-Path -LiteralPath "$root/strata/prepared-dealignai/$($plan.tier)/pack")) {
            # Allow for the trunk and the converted expert pack alongside the original file.
            $needed += [long]$primary.bytes
        }
        if ($disk.AvailableFreeSpace -lt ($needed + 8GB)) { throw 'Insufficient free space for the selected model and dependencies.' }
        $restoreCloak = $plan.cloak -and !(Test-Path -LiteralPath "$root/Plugins/QwenWeb/lib/cloakbrowser/__init__.py")
        Install-CoreDependencies
        foreach ($part in 'cloak','dave','ocr','yolo') {
            if ($plan.$part) {
                & $python -m zipfile -e "$PSScriptRoot/optional/$part.zip" $root
                if ($LASTEXITCODE) {throw "无法解压 $part 组件。"}
            }
        }
        Install-ProfileFiles
        if ($manifest.jan) { Install-Jan }
        Install-ToolDependencies
        if ($plan.omni) {
            $omniArgs = @()
            if ($plan.advanced) { $omniArgs += '--web' }
            & $python -X utf8 "$root/Plugins/Omni/install.py" @omniArgs
            if ($LASTEXITCODE) {throw 'Omni installation failed'}
        }
        & "$PSScriptRoot/Install-DeveloperTools.ps1" $root $python $plan $public
        if ($plan.manga) {Install-Manga}
        if ($plan.dave) {Install-DaveWeights}
        if ($plan.ocr) {
        & $python -B "$PSScriptRoot\patch_paddle_paths.py"
        if ($LASTEXITCODE) { throw '无法为 PaddleOCR 准备 Windows 路径兼容。' }
        }
        foreach ($asset in $assets) { Get-VerifiedFile $asset (Join-Path "$root\models" $asset.file) }

        if (-not (Test-Path -LiteralPath $enginePath)) {
            $asset = $manifest.engine
            $archive = Join-Path $PSScriptRoot $asset.file
            Get-VerifiedFile $asset $archive
            $stage = Join-Path $PSScriptRoot "engine-staging-$PID"
            New-Item -ItemType Directory -Path $stage | Out-Null
            & "$env:SystemRoot\System32\tar.exe" -xf $archive -C $stage
            if ($LASTEXITCODE) { throw 'Windows could not extract the Strata engine archive.' }
            $engine = @(Get-ChildItem -LiteralPath $stage -Filter strata.exe -File -Recurse)
            if ($engine.Count -ne 1) { throw 'Unexpected Strata engine archive layout.' }
            Assert-Engine $engine[0].DirectoryName
            Move-Item -LiteralPath $engine[0].DirectoryName -Destination $enginePath
            Remove-Item -LiteralPath $archive
        } else { Assert-Engine $enginePath }

    }

    if ($ConfigureOnly) { Select-Profile ((Get-Content "$PSScriptRoot/model-tier.txt" -Raw).Trim()) }
    $configArgs = @()
    if (-not $ConfigureOnly) { $configArgs = @('--context', $plan.context, '--kv', $plan.kv) }
    & $python -B "$PSScriptRoot\configure.py" @configArgs
    if ($LASTEXITCODE) { throw 'Could not configure the local model and Jan.' }
    $controlPython = Split-Path -Parent $python
    foreach ($tool in @('PaddleOCR','YOLOE')) {
        if (-not (Test-Path -LiteralPath "$root/Plugins/$tool/runtime")) {continue}
        $cfg = "home = $controlPython`ninclude-system-site-packages = false`nversion = 3.12.15"
        Write-Utf8 "$root\Plugins\$tool\runtime\pyvenv.cfg" $cfg
    }
    $appSettings = Join-Path $root 'Jan\State\Jan'
    New-Item -ItemType Directory -Path $appSettings -Force | Out-Null
    Write-Utf8 "$appSettings\settings.json" (@{data_folder="$root\Jan\Data"} | ConvertTo-Json -Compress)
    & "$root\Plugins\QwenWeb\runtime\node.exe" "$root\Jan\PdfBridge\check-ui-build.cjs" "$root\Jan\App\Jan-Desktop.exe" | Out-Null
    if ($LASTEXITCODE) { throw 'The included Jan application did not match its pinned UI adapter.' }
    if (-not $ConfigureOnly) {
        if ($restoreCloak) {
            $state = Get-Content -Raw -Encoding UTF8 -LiteralPath "$root/Plugins/tool-state.json" | ConvertFrom-Json
            if ('cloak' -in $state.disabled) { & "$root/Plugins/Manage-Plugins.ps1" Enable -Id cloak | Out-Null }
        }
        Write-Utf8 "$PSScriptRoot\ready" 'ready'
        Write-Host '安装完成。正在打开 Jan 并启动 Qwen。'
    }
} finally {
    $guard.Dispose()
}
