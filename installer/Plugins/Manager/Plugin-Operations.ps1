function Get-LoopbackJson([int]$Port, [string]$Route, [switch]$Post) {
    if ($Port -eq 8091 -and $Route -in 'health','vision/unload') {
        $engines = @(Get-Process -Name 'strata','strata-q4-lite' -ErrorAction SilentlyContinue | Where-Object {
            $_.Path -and $_.Path.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)
        })
        if (!$engines.Count) { return $null }
        $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
            Where-Object LocalAddress -eq '127.0.0.1' | Select-Object -First 1
        $owner = if ($listener) { Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue }
        if (!$owner -or !$owner.Path -or !$owner.Path.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)) {
            if ($Post) { throw '这个端口由另一套安装使用。' }
            return $null
        }
    }
    $request = [Net.HttpWebRequest]::Create("http://127.0.0.1:$Port/$Route")
    $request.Proxy = $null
    $request.AllowAutoRedirect = $false
    $request.Timeout = 320
    $request.ReadWriteTimeout = 320
    if ($Post) {
        $request.Method = 'POST'
        $request.ContentType = 'application/json'
        $request.ContentLength = 0
        $request.Timeout = 12000
        $request.ReadWriteTimeout = 12000
    }
    try {
        $response = $request.GetResponse()
        try {
            $reader = [IO.StreamReader]::new($response.GetResponseStream())
            try { $reader.ReadToEnd() | ConvertFrom-Json } finally { $reader.Dispose() }
        } finally { $response.Dispose() }
    } catch {
        if (!$Post) { return $null }
        if ($_.Exception.Response.StatusCode -eq 409) { throw 'Qwen 正在处理请求，等当前请求结束后再释放。' }
        throw
    }
}

function Save-PluginState($State) {
    $temporary = "$stateFile.$PID.$([Guid]::NewGuid().ToString('N')).tmp"
    try {
        $State | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $temporary -Encoding UTF8
        [IO.File]::Replace($temporary,$stateFile,[NullString]::Value)
    } finally {
        if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
    }
}

function Get-OwnedPath([string]$Relative, [string]$AllowedRoot = (Join-Path $root 'Plugins')) {
    if ([IO.Path]::IsPathRooted($Relative) -or $Relative -match '(^|[/\\])\.\.?([/\\]|$)|[:*?]') {
        throw "工具清单含无效路径：$Relative"
    }
    $absolute = [IO.Path]::GetFullPath((Join-Path $root $Relative))
    if (!$absolute.StartsWith($AllowedRoot + '\',[StringComparison]::OrdinalIgnoreCase)) {
        throw "路径超出插件目录：$Relative"
    }
    $candidate = $absolute
    while ($candidate.Length -ge $root.Length) {
        $item = Get-Item -LiteralPath $candidate -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "不移动链接或挂载点：$candidate"
        }
        if ($candidate -eq $root) { break }
        $candidate = Split-Path -Parent $candidate
    }
    return $absolute
}

function Assert-PlainTree([string]$Path) {
    $pending = [Collections.Generic.Stack[string]]::new()
    $pending.Push($Path)
    while ($pending.Count) {
        $entry = Get-Item -Force -LiteralPath $pending.Pop()
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "不递归移除链接或挂载点：$($entry.FullName)"
        }
        if ($entry.PSIsContainer) {
            foreach ($child in (Get-ChildItem -Force -LiteralPath $entry.FullName)) { $pending.Push($child.FullName) }
        }
    }
}

function Get-UninstallPlan($Tool) {
    if (!$Tool -or !$Tool.uninstall -or !$Tool.uninstall.paths) { throw '这个组件由所属服务或共享环境管理。' }
    $ownerRoot = Get-OwnedPath $Tool.directory
    $paths = @(
        foreach ($relative in $Tool.uninstall.paths) {
            $path = Get-OwnedPath $relative
            if ($path -ne $ownerRoot -and !$path.StartsWith($ownerRoot+'\',[StringComparison]::OrdinalIgnoreCase)) {
                throw "卸载范围超出 $($Tool.Name) 的安装目录。"
            }
            if (Test-Path -LiteralPath $path) { $relative }
        }
    )
    if ($Tool.id -eq 'cloak') {
        $cache = Get-OwnedPath 'Plugins/QwenWeb/cache' $ownerRoot
        if (Test-Path -LiteralPath $cache -PathType Container) {
            foreach ($build in (Get-ChildItem -LiteralPath $cache -Directory)) {
                if ($build.Name -match '^chromium-[0-9]+(?:\.[0-9]+)+-pro$') {
                    $relative = 'Plugins/QwenWeb/cache/' + $build.Name
                    $binaryDir = Get-OwnedPath $relative $cache
                    if (Test-Path -LiteralPath (Join-Path $binaryDir 'chrome.exe') -PathType Leaf) { $paths += $relative }
                }
            }
        }
    }
    $affected = [Collections.Generic.HashSet[string]]::new()
    [void]$affected.Add([string]$Tool.id)
    do {
        $count = $affected.Count
        foreach ($other in $catalog.tools) {
            if ($other.requires | Where-Object { $affected.Contains($_) }) { [void]$affected.Add($other.id) }
        }
    } while ($affected.Count -ne $count)
    $dependents = @($catalog.tools | Where-Object { $_.id -ne $Tool.id -and $affected.Contains($_.id) })
    $details = [ordered]@{
        Id = $Tool.id; Name = $Tool.name; Paths = $paths; Dependents = @($dependents | ForEach-Object name)
        DisabledIds = @($affected | Sort-Object); Keep = @($Tool.uninstall.keep | Where-Object { $_ })
    }
    $fingerprint = $details | ConvertTo-Json -Depth 6 -Compress
    $hash = [Security.Cryptography.SHA256]::Create()
    try { $details.Token = [BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($fingerprint))).Replace('-','').ToLowerInvariant() }
    finally { $hash.Dispose() }
    return [pscustomobject]$details
}

function Invoke-PluginUninstall($Tool,[string]$Token) {
    $plan = Get-UninstallPlan $Tool
    if (!$Token -or $plan.Token -cne $Token -or !$plan.Paths.Count) { throw '卸载清单已变更，请重新预览后确认。' }
    $running = @(Get-Process -Name 'Jan-Desktop','strata','strata-vision','serena','ty' -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -and $_.Path.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) })
    if ($running.Count -or (Get-LoopbackJson 8091 'health').service -eq 'strata') { throw '请先从托盘完全退出 Jan，并停止本地 Qwen 后再卸载。' }
    $paths = @($plan.Paths | ForEach-Object { Get-OwnedPath $_ })
    foreach ($path in $paths) {
        Assert-PlainTree $path
        foreach ($other in $paths) {
            if ($other.StartsWith($path+'\',[StringComparison]::OrdinalIgnoreCase)) { throw '卸载路径互相包含，请修正总清单。' }
        }
    }
    if ($Tool.id -eq 'cloak') {
        $python = Join-Path $root 'strata\control-0.2.29\python\python.exe'
        $browser = Join-Path $root 'Plugins\QwenWeb\browser_session.py'
        $output = & $python $browser --stop
        if ($LASTEXITCODE -ne 0) { throw "Qwen 专用 Cloak 关闭失败。$output" }
    }
    $stageRelative = 'Plugins/.uninstall-' + [Guid]::NewGuid().ToString('N')
    $stage = Get-OwnedPath $stageRelative
    New-Item -ItemType Directory -Path $stage | Out-Null
    $moved = [Collections.Generic.List[object]]::new()
    try {
        foreach ($path in $paths) {
            $target = Get-OwnedPath ($stageRelative + '/' + $moved.Count) $stage
            Move-Item -LiteralPath $path -Destination $target
            $moved.Add(@{ From=$path; To=$target })
        }
        $state.disabled = @( (@($state.disabled) + @($plan.Id)) | Where-Object { $_ } | Sort-Object -Unique )
        Save-PluginState $state
    } catch {
        for ($i=$moved.Count-1; $i -ge 0; $i--) {
            Move-Item -LiteralPath $moved[$i].To -Destination $moved[$i].From
        }
        Remove-Item -LiteralPath $stage
        throw
    }
    try {
        $stage = Get-OwnedPath $stageRelative
        Assert-PlainTree $stage
        Remove-Item -LiteralPath $stage -Recurse -Force
    } catch {
        throw "工具已停用并移出安装目录，但清理临时目录失败。$stage"
    }
    return "$($plan.Name) 已卸载。"
}

function Invoke-PluginRelease([string]$Tool) {
    switch ($Tool) {
        'vision' {
            $health = Get-LoopbackJson 8091 'health'
            if ($health.service -ne 'strata' -or !$health.loaded -or !$health.vision_loaded) { return '视觉编码器当前未加载。' }
            Get-LoopbackJson 8091 'vision/unload' -Post | Out-Null
            return '视觉编码器已释放。下次发图片时按需加载。'
        }
        'cloak' {
            $python = Join-Path $root 'strata\control-0.2.29\python\python.exe'
            & $python (Join-Path $root 'Plugins\QwenWeb\browser_session.py') --stop | Out-Null
            if ($LASTEXITCODE -ne 0) { throw 'Qwen 专用 Cloak 关闭失败。' }
            return 'Qwen 专用 Cloak 已关闭。'
        }
        default { throw '这个工具由 Jan 管理或用完自动释放。' }
    }
}

