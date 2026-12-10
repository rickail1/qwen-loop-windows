param(
    [ValidateSet('List','Show','Check','Enable','Disable','Snapshot','Release','UninstallPlan','Uninstall')]
    [string]$Action = 'List',
    [ValidatePattern('^[a-z][a-z0-9-]*$')]
    [string]$Id,
    [ValidatePattern('^[a-f0-9]{64}$')]
    [string]$PlanToken
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$catalog = Get-Content -LiteralPath "$PSScriptRoot\tool-catalog.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$stateFile = Join-Path $PSScriptRoot 'tool-state.json'
$state = Get-Content -LiteralPath $stateFile -Raw -Encoding UTF8 | ConvertFrom-Json
if ($catalog.schemaVersion -ne 1 -or $state.schemaVersion -ne 1) { throw 'Unsupported plugin configuration version.' }
$records = @($catalog.tools | Where-Object { -not $Id -or $_.id -eq $Id })
if ($Id -and -not $records) { throw "Unknown plugin ID: $Id" }
. (Join-Path $PSScriptRoot 'Manager\Plugin-Operations.ps1')

function Effective-Disabled {
    $result = [Collections.Generic.HashSet[string]]::new()
    foreach ($name in $state.disabled) { [void]$result.Add($name) }
    do {
        $before = $result.Count
        foreach ($tool in $catalog.tools) {
            if ($tool.requires | Where-Object { $result.Contains($_) }) { [void]$result.Add($tool.id) }
        }
    } until ($before -eq $result.Count)
    return ,$result
}

if ($Action -in 'Enable','Disable') {
    if (-not $Id -or (-not $records[0].toggle -and $Id -ne 'cloak')) { throw 'Specify a plugin ID that supports Enable or Disable.' }
    $disabled = Effective-Disabled
    if ($Action -eq 'Enable' -and ($records[0].requires | Where-Object {$disabled.Contains($_)})) {
        throw 'Enable its dependency first. Use Show to inspect the dependencies.'
    }
    if ($Action -eq 'Enable' -and $records[0].uninstall -and $disabled.Contains($Id)) {
        if (@($records[0].uninstall.paths | Where-Object { !(Test-Path -LiteralPath (Get-OwnedPath $_)) }).Count) {
            throw '插件文件缺失。请先重新安装，再启用。'
        }
    }
    $new = @($state.disabled | Where-Object {$_ -ne $Id})
    if ($Action -eq 'Disable') { $new += $Id }
    $state.disabled = $new
    Save-PluginState $state
    "$Id $($Action.ToLower())d"
    return
}
if ($Action -eq 'Release') { Invoke-PluginRelease $Id; return }
if ($Action -eq 'UninstallPlan') {
    Get-UninstallPlan $records[0] | ConvertTo-Json -Depth 8
    return
}
if ($Action -eq 'Uninstall') { Invoke-PluginUninstall $records[0] $PlanToken; return }
if ($Action -eq 'Show') {
    $records | ConvertTo-Json -Depth 30
    return
}
$disabled = Effective-Disabled
if ($Action -eq 'Snapshot') {
    $active = [Collections.Generic.HashSet[string]]::new()
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    foreach ($file in (Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'activity') -File -ErrorAction SilentlyContinue)) {
        if ($file.Name -notmatch '^[0-9a-f]{32}\.json$') { continue }
        try {
            $job = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($job.pid -gt 0 -and $job.expires -gt $now -and (Get-Process -Id $job.pid -ErrorAction SilentlyContinue)) {
                foreach ($toolId in $job.tools) { [void]$active.Add($toolId) }
            }
        } catch { continue }
    }
    $health = Get-LoopbackJson 8091 'health'
    $cloak = $false
    $portFile = Join-Path $PSScriptRoot 'QwenWeb\profile\DevToolsActivePort'
    if (Test-Path -LiteralPath $portFile) {
        $endpoint = @(Get-Content -LiteralPath $portFile -TotalCount 2 -ErrorAction SilentlyContinue)
        if ($endpoint.Count -eq 2 -and $endpoint[0] -match '^\d{1,5}$' -and
            [int]$endpoint[0] -le 65535 -and [int]$endpoint[0] -gt 0 -and
            $endpoint[1] -match '^/devtools/browser/[a-f0-9-]{36}$') {
            $browser = Get-LoopbackJson ([int]$endpoint[0]) 'json/version'
            $cloak = $browser.webSocketDebuggerUrl -eq ('ws://127.0.0.1:' + ($endpoint -join ''))
        }
    }
    $items = foreach ($tool in $records) {
        $dependencies = @($tool.requires | Where-Object { $_ })
        $blocked = @($dependencies | Where-Object { $disabled.Contains($_) })
        $paths = @($tool.directory,$tool.worker.python,$tool.worker.script,$tool.browserExecutable) + @($tool.requiresFiles)
        $missing = @($paths | Where-Object { $_ } | Select-Object -Unique | Where-Object {
            $candidate = [IO.Path]::GetFullPath((Join-Path $root $_))
            -not $candidate.StartsWith($root+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or
                -not (Test-Path -LiteralPath $candidate)
        })
        $runtime = switch ($tool.id) {
            'strata' { if ($health.loaded) { '运行中' } elseif ($health.service -eq 'strata') { '未就绪' } else { '未连接' } }
            'vision' { if ($health.vision_loaded) { '已加载' } elseif ($health.loaded -and $null -eq $health.vision_loaded) { '状态未知' } else { '未加载' } }
            'cloak' { if ($cloak) { '运行中' } else { '未连接' } }
            'exa' { '在 Jan 中管理' }
            'crawl4ai' { if ($active.Contains($tool.id)) { '处理中' } elseif (!$cloak) { '等待浏览器' } else { '按需调用' } }
            default {
                if ($active.Contains($tool.id)) { '处理中' }
                elseif ($tool.runtime -eq 'job') { '空闲' }
                else { '按需调用' }
            }
        }
        [pscustomobject]@{
            Id = $tool.id; Name = $tool.name; Kind = $tool.kind; Version = $tool.installedVersion
            Description = $tool.description; Url = $tool.url; Directory = $tool.directory
            Toggle = [bool]$tool.toggle; Enabled = !$disabled.Contains($tool.id)
            Installed = $missing.Count -eq 0; Runtime = $runtime; Missing = $missing
            DependsOn = @($catalog.tools | Where-Object id -in $dependencies | ForEach-Object name)
            BlockedBy = @($catalog.tools | Where-Object id -in $blocked | ForEach-Object name)
            UsedBy = @($catalog.tools | Where-Object {$tool.id -in $_.requires} | ForEach-Object name)
            InstallerRequires = @($catalog.tools | Where-Object id -in @($tool.installRequires) | ForEach-Object name)
            CanUninstall = [bool]($tool.uninstall.paths | Where-Object { Test-Path -LiteralPath (Join-Path $root $_) } | Select-Object -First 1)
            CanRelease = ($tool.id -eq 'cloak' -and $cloak) -or ($tool.id -eq 'vision' -and $health.service -eq 'strata' -and $health.vision_loaded)
            Caller = $tool.caller; Update = $tool.update; Troubleshooting = $tool.troubleshooting
        }
    }
    ConvertTo-Json -InputObject @($items) -Depth 8
    return
}
if ($Action -eq 'List') {
    $records | ForEach-Object {
        $status = if (-not $_.toggle) { '由所属服务管理' } elseif ($disabled.Contains($_.id)) { '已禁用' } else { '已启用' }
        [pscustomobject]@{Id=$_.id;Name=$_.name;State=$status;Version=$_.installedVersion;Directory=$_.directory}
    } | Format-Table -AutoSize
    return
}
$failed = @()
foreach ($tool in $records) {
    $paths = @($tool.directory,$tool.worker.python,$tool.worker.script,$tool.browserExecutable) + @($tool.requiresFiles)
    $missing = @($paths | Where-Object {$_} | Select-Object -Unique | Where-Object {
        $candidate = [IO.Path]::GetFullPath((Join-Path $root $_))
        -not $candidate.StartsWith($root+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or
            -not (Test-Path -LiteralPath $candidate)
    })
    if ($missing.Count) { $failed += "$($tool.id): $($missing -join ', ')" }
    [pscustomobject]@{Id=$tool.id;Result=if ($missing.Count) {'缺少文件'} else {'通过'};Missing=$missing -join ', '}
}
if ($failed.Count) { throw ('Missing plugin files: ' + ($failed -join ', ')) }


