param([Parameter(Mandatory=$true)][string]$Install)
$ErrorActionPreference = 'Stop'
$dir=(Resolve-Path -LiteralPath (Join-Path $Install 'setup')).Path
foreach($p in Get-ChildItem -LiteralPath $Install -Filter '*.ps1' -Recurse |Where-Object {$_.FullName -notmatch '\\(runtime|wheel-cache|Lib|App|strata|env)\\'}){
  $tokens=$null
  $parseErrors=$null
  [void][Management.Automation.Language.Parser]::ParseFile($p.FullName,[ref]$tokens,[ref]$parseErrors)
  if ($parseErrors.Count) {throw "PowerShell parse error $($p.Name) $parseErrors"}
}
$spec=Get-Content -Raw -Encoding UTF8 -LiteralPath "$dir/downloads.json"|ConvertFrom-Json
$deps=Get-Content -Raw -Encoding UTF8 -LiteralPath "$dir/public-dependencies.json"|ConvertFrom-Json
$src=Get-Content -Raw -Encoding UTF8 -LiteralPath "$dir/Wizard.ps1"
$end=$src.IndexOf('if($win.ShowDialog()')
if($end -lt 1){throw 'Wizard entry changed'}
$script=$src.Substring(0,$end).Replace('$PSScriptRoot','$dir')
. ([scriptblock]::Create($script)) $spec $deps $null
try {
  $seen=0
  foreach($key in $spec.tiers.psobject.Properties.Name){
    Set-Choice $uitier $key
    Show-Total
    if ((Get-Choice $uitier) -ne $key -or $uitotal.Text -notmatch '[0-9]') {throw "Bad tier $key"}
    $seen++
  }
  if($seen -ne @($spec.tiers.psobject.Properties).Count){throw '模型数量不一致'}
  $uimanga.IsChecked=$true
  $expectedSize='{0:N2}' -f (($deps.manga | Measure-Object bytes -Sum).Sum/1e9)
  if(!$uivision.IsChecked -or $uivision.IsEnabled -or $win.FindName('mangaSize').Text -ne $expectedSize){throw 'Manga vision dependency or download size mismatch'}
  $uimanga.IsChecked=$false
  if(!$uivision.IsEnabled){throw 'Vision option locked'}
  $uiocr.IsChecked=$true
  $uiadvanced.IsChecked=$true
  if(!$uiomni.IsChecked -or $uiomni.IsEnabled){throw 'ComfyUI dependency missing'}
  $uiadvanced.IsChecked=$false
  if(!$uiomni.IsEnabled){throw 'Omni option locked'}
  $uidave.IsChecked=$true
  $uicrawl.IsChecked=$true
  if(!$uipdf.IsChecked -or !$uiyolo.IsChecked -or !$uicloak.IsChecked){throw 'Dependency selection failed'}
  Set-Choice $uictx '512K'
  Set-Choice $uikv 'INT8'
  if($sizeMap[(Get-Choice $uictx)] -ne 524288 -or (Get-Choice $uikv) -ne 'INT8'){throw 'Context check failed'}
  if($uivram.Text -or $uiram.Text -or (Confirm-Reserves)){throw 'Expected blank required reserves'}
  $uivram.Text='0'
  $uiram.Text='1.5'
  if(!(Confirm-Reserves) -or $uivram.DataContext -ne 0 -or $uiram.DataContext -ne 1536){throw 'Reserve conversion failed'}
  $uivram.Tag=16384
  foreach($value in '16','17','-1','abc','0.00001'){
    $uivram.Text=$value
    if(Confirm-Reserves){throw "Invalid reserve accepted $value"}
  }
  $uivram.SelectedItem='2'
  if(!(Confirm-Reserves) -or $uivram.DataContext -ne 2048){throw 'Reserve dropdown failed'}
  $Previous=[pscustomobject]@{vramMiB=768}
  Initialize-Reserve $uivram ($win.FindName('vramTotal')) 'vramMiB' 16384
  if($uivram.Text -ne '0.75'){throw 'Reserve restore failed'}
  $uinext.RaiseEvent([Windows.RoutedEventArgs]::new([Windows.Controls.Button]::ClickEvent))
  if ($uisecond.Visibility -ne 'Visible'){throw 'Page two failed'}
  "PASS: $seen tiers, options, dependency selection, second page"
} finally {$win.Close()}
