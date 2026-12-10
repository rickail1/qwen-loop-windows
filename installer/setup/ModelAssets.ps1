function Get-ModelAssets($Manifest, $Tier, [bool]$Loop, [bool]$Vision) {
    $model = $Manifest.tiers.$Tier
    if (-not $model) { throw "Unknown model: $Tier" }
    $model
    if ($model.author -eq 'DealignAI') {
        if ($Vision) { $Manifest.dealignVision }
        if ($Loop) { $Manifest.models | Where-Object { $_.file -like '*Loop*' } }
    } else {
        $Manifest.models | Where-Object {
            ($Loop -or $_.file -notlike '*Loop*') -and ($Vision -or $_.file -notlike '*Vision*')
        }
    }
}
