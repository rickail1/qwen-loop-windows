param(
    [ValidateSet('List','Show','Check','Enable','Disable')]
    [string]$Action = 'List',
    [ValidatePattern('^[a-z][a-z0-9-]*$')]
    [string]$Id
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$catalog = Get-Content -LiteralPath "$PSScriptRoot\tool-catalog.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$stateFile = Join-Path $PSScriptRoot 'tool-state.json'
$state = Get-Content -LiteralPath $stateFile -Raw -Encoding UTF8 | ConvertFrom-Json
if ($catalog.schemaVersion -ne 1 -or $state.schemaVersion -ne 1) { throw 'Unsupported plugin configuration version.' }
$records = @($catalog.tools | Where-Object { -not $Id -or $_.id -eq $Id })
if ($Id -and -not $records) { throw "Unknown plugin ID: $Id" }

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
    if (-not $Id -or -not $records[0].toggle) { throw 'Specify a plugin ID that supports Enable or Disable.' }
    $disabled = Effective-Disabled
    if ($Action -eq 'Enable' -and ($records[0].requires | Where-Object {$disabled.Contains($_)})) {
        throw 'Enable its dependency first. Use Show to inspect the dependencies.'
    }
    $new = @($state.disabled | Where-Object {$_ -ne $Id})
    if ($Action -eq 'Disable') { $new += $Id }
    $state.disabled = $new
    $temporary = "$stateFile.$PID.tmp"
    $state | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $temporary -Encoding UTF8
    [IO.File]::Replace($temporary,$stateFile,[NullString]::Value)
    "$Id $($Action.ToLower())d"
    return
}
if ($Action -eq 'Show') {
    $records | ConvertTo-Json -Depth 30
    return
}
$disabled = Effective-Disabled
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

