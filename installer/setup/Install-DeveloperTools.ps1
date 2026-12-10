param($Root, $Python, $Plan, $Public)

$ErrorActionPreference = 'Stop'
if (-not ($Plan.context7 -or $Plan.serena -or $Plan.jadx)) { return }

$uv = Join-Path $Root 'Jan/App/uv.exe'
$venv = Join-Path $Root 'Plugins/JanDevTools/env'
$runtime = Join-Path $venv 'Scripts/python.exe'
$env:UV_CACHE_DIR = Join-Path $PSScriptRoot 'wheel-cache'
if (-not (Test-Path -LiteralPath $runtime)) {
    & $uv --no-config venv --no-project --python $Python $venv
    if ($LASTEXITCODE) { throw 'Could not create the developer tools environment.' }
}

$groups = @('DevTools')
if ($Plan.serena) { $groups += 'Serena' }
foreach ($group in $groups) {
    & $uv --no-config pip install --python $runtime --no-index --no-deps --require-hashes --link-mode copy -r "$PSScriptRoot/$group-wheels.txt"
    if ($LASTEXITCODE) { throw "Could not install $group. Run Install.cmd again to resume." }
}
if ($Plan.serena) {
    # proxy-tools 0.1.0 ships as a source archive. The build tools are pinned above.
    & $uv --no-config pip install --python $runtime --no-index --no-deps --no-build-isolation --require-hashes -r "$PSScriptRoot/Serena-source.txt"
    if ($LASTEXITCODE) { throw 'Could not prepare the Serena dependencies.' }
}
if ($Plan.jadx) {
    $jadx = Join-Path $Root 'Plugins/JADX'
    Get-VerifiedFile $Public.jadxJar (Join-Path $jadx $Public.jadxJar.file)
    $jre = Join-Path $jadx ([IO.Path]::GetFileNameWithoutExtension($Public.jadxJava.file))
    if (-not (Test-Path -LiteralPath "$jre/bin/java.exe")) {
        $archive = Join-Path $PSScriptRoot $Public.jadxJava.file
        Get-VerifiedFile $Public.jadxJava $archive
        $stage = Join-Path $jadx ("jre-staging-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $stage | Out-Null
        & "$env:SystemRoot/System32/tar.exe" -xf $archive -C $stage --strip-components 1
        if ($LASTEXITCODE -or -not (Test-Path -LiteralPath "$stage/bin/java.exe")) { throw 'Could not extract the private Java runtime.' }
        Move-Item -LiteralPath $stage -Destination $jre
        Remove-Item -LiteralPath $archive
    }
}
& $runtime -B "$Root/Plugins/JanDevTools/server.py" --check
if ($LASTEXITCODE) { throw 'Developer tools failed their startup check.' }
