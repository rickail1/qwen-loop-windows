param($Manifest,$Public,$Previous)
. "$PSScriptRoot/ModelAssets.ps1"
Add-Type -AssemblyName PresentationFramework
[xml]$layout = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Wizard.xaml'))
$win=[Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($layout))
foreach($name in 'first','second','scroll','next','back','total','source','tier','dealignTier','dealignSource','kv','ctx','loop','pdf','ocr','vision','yolo','dave','cloak','crawl','context7','serena','jadx'){Set-Variable -Name "ui$name" -Value $win.FindName($name)}
$win.MaxHeight = [Windows.SystemParameters]::WorkArea.Height
$win.MaxWidth = [Windows.SystemParameters]::WorkArea.Width
function Update-Columns {
 $wide = $win.ActualWidth -ge 810
 $column = $win.FindName('rightColumn')
 $gap = $win.FindName('gutter')
 $right = $win.FindName('rightGroups')
 if ($wide) {
  $column.Width = [Windows.GridLength]::new(1, [Windows.GridUnitType]::Star)
  $gap.Width = [Windows.GridLength]::new(16)
  [Windows.Controls.Grid]::SetRow($right,0)
  [Windows.Controls.Grid]::SetColumn($right,2)
  $right.Margin = [Windows.Thickness]::new(0)
 } else {
  $column.Width = [Windows.GridLength]::new(0)
  $gap.Width = [Windows.GridLength]::new(0)
  [Windows.Controls.Grid]::SetRow($right,1)
  [Windows.Controls.Grid]::SetColumn($right,0)
  $right.Margin = [Windows.Thickness]::new(0,14,0,0)
 }
}
$win.Add_SizeChanged({Update-Columns})
function Show-Page([bool]$addons) {
 $uifirst.Visibility = if ($addons) {'Collapsed'} else {'Visible'}
 $uisecond.Visibility = if ($addons) {'Visible'} else {'Collapsed'}
 $uiback.Visibility = $uisecond.Visibility
 $uinext.Content = if ($addons) {'开始安装'} else {'下一步'}
 $win.FindName('stepOne').Background = if ($addons) {'Transparent'} else {'#F0EFED'}
 $win.FindName('stepTwo').Background = if ($addons) {'#F0EFED'} else {'Transparent'}
 $uiscroll.ScrollToTop()
}
$sizeMap=[ordered]@{'8K'=8192;'16K'=16384;'32K'=32768;'64K'=65536;'128K'=131072;'256K'=262144;'384K'=393216;'512K'=524288;'768K'=786432;'1M'=1048576}
function Add-Choices($panel, $values, $labels) {
 foreach($value in $values){
  $option = New-Object Windows.Controls.RadioButton
  $option.GroupName = if ($labels) {'modelTier'} else {$panel.Name}
  [Windows.Automation.AutomationProperties]::SetAutomationId($option, "$($panel.Name)-$value")
  $option.Tag = $value
  if ($labels) {
   $option.Style = $win.FindResource('Model')
   $stack = [Windows.Controls.StackPanel]::new()
   $name = [Windows.Controls.TextBlock]::new()
   $name.Text = $value
   $name.FontSize = 16
   $name.FontWeight = [Windows.FontWeights]::SemiBold
   $size = [Windows.Controls.TextBlock]::new()
   $size.Text = $labels[$value]
   $size.Style = $win.FindResource('Help')
   [void]$stack.Children.Add($name)
   [void]$stack.Children.Add($size)
   $option.Content = $stack
   [Windows.Automation.AutomationProperties]::SetName($option,"$value $($size.Text)")
  } else {
   $option.Content = $value
  }
  [void]$panel.Children.Add($option)
 }
 if ($panel -ne $uidealignTier) {$panel.Children[0].IsChecked = $true}
}
function Get-Options($panel) {
 if ($panel -eq $uitier) {
  $uitier.Children
  $uidealignTier.Children
 } else {
  $panel.Children
 }
}
function Get-Choice($panel) {
 foreach ($option in (Get-Options $panel)) {
  if ($option.IsChecked) {return [string]$option.Tag}
 }
}
function Set-Choice($panel, $value) {
 foreach ($option in (Get-Options $panel)) {
  if ($option.Tag -eq $value) {$option.IsChecked = $true; return}
 }
}
$labels = @{}
foreach ($entry in $Manifest.tiers.psobject.Properties) {
 $labels[$entry.Name] = '{0:N2} GB' -f ($entry.Value.bytes / 1e9)
}
Add-Choices $uitier @('Compact','Balanced','Ultra') $labels
Add-Choices $uidealignTier @('IQ2_XXS','Q4_K_M','Q6_K','Q8_0') $labels
Add-Choices $uikv @('INT8','FP16','FP8','K8V4','Q4_0') $null
Add-Choices $uictx @($sizeMap.Keys) $null
$uiloop.IsChecked=$true
$uipdf.IsChecked=$true
if($Previous){
 Set-Choice $uitier $Previous.tier
 Set-Choice $uikv $Previous.kv.ToUpperInvariant()
 Set-Choice $uictx (@($sizeMap.Keys|Where-Object {$sizeMap[$_] -eq $Previous.context})[0])
 foreach($name in 'loop','pdf','ocr','vision','yolo','dave','cloak','crawl','context7','serena','jadx'){(Get-Variable "ui$name" -ValueOnly).IsChecked=[bool]$Previous.$name}
}
$uisource.Add_Click({Start-Process 'https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata'})
$uidealignSource.Add_Click({Start-Process 'https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF'})
$wheels=Get-Content -LiteralPath "$PSScriptRoot/wheel-sizes.json" -Raw -Encoding UTF8|ConvertFrom-Json
function Show-Total {
 $n=[long]$Manifest.jan.bytes + $Manifest.engine.bytes + $Public.node.bytes + $Public.control.bytes
 foreach($asset in (Get-ModelAssets $Manifest (Get-Choice $uitier) $uiloop.IsChecked $uivision.IsChecked)){
  $n += $asset.bytes
 }
 $unique=@{}
 foreach($item in @(@('PDF',$uipdf),@('PaddleOCR',$uiocr),@('YOLOE',$uiyolo),@('DAVE',$uidave),@('Crawl4AI',$uicrawl))){
  if($item[1].IsChecked){foreach($v in $wheels.($item[0]).psobject.Properties){$unique[$v.Name]=$v.Value}}
 }
 if($uicontext7.IsChecked -or $uiserena.IsChecked -or $uijadx.IsChecked){foreach($v in $wheels.DevTools.psobject.Properties){$unique[$v.Name]=$v.Value}}
 if($uiserena.IsChecked){foreach($v in $wheels.Serena.psobject.Properties){$unique[$v.Name]=$v.Value}}
 if($uijadx.IsChecked){$n+=$Public.jadxJar.bytes+$Public.jadxJava.bytes}
 foreach($v in $unique.Values){$n+=$v}
 foreach($a in $Manifest.tools){if(($uiocr.IsChecked -and $a.file -like 'Plugins/PaddleOCR/*') -or ($uiyolo.IsChecked -and $a.file -like 'Plugins/YOLOE/*')){$n+=$a.bytes}}
 if($uidave.IsChecked){$n+=$Public.dave.bytes+$Public.daveVerification.bytes}
 $uitotal.Text='约 {0:N2} GB' -f ($n/1e9)
}
$uiocr.Add_Checked({$uipdf.IsChecked=$true;$uipdf.IsEnabled=$false})
$uiocr.Add_Unchecked({$uipdf.IsEnabled=$true})
$uidave.Add_Checked({$uiyolo.IsChecked=$true;$uiyolo.IsEnabled=$false})
$uidave.Add_Unchecked({$uiyolo.IsEnabled=$true})
$uicrawl.Add_Checked({$uicloak.IsChecked=$true;$uicloak.IsEnabled=$false})
$uicrawl.Add_Unchecked({$uicloak.IsEnabled=$true})
if($uicrawl.IsChecked){$uicloak.IsChecked=$true}
$uicloak.IsEnabled=!$uicrawl.IsChecked
$uipdf.IsEnabled=!$uiocr.IsChecked
$uiyolo.IsEnabled=!$uidave.IsChecked
foreach($box in $uiloop,$uipdf,$uiocr,$uivision,$uiyolo,$uidave,$uicrawl,$uicontext7,$uiserena,$uijadx){$box.Add_Checked({Show-Total});$box.Add_Unchecked({Show-Total})}
foreach($option in (Get-Options $uitier)){$option.Add_Checked({Show-Total})}
$uiback.Add_Click({Show-Page $false})
$uinext.Add_Click({
 if ($uifirst.Visibility -eq 'Visible') {Show-Page $true}
 else {$win.DialogResult=$true}
})
Show-Page $false
Show-Total
if($win.ShowDialog() -eq $true){
 $result=[ordered]@{tier=(Get-Choice $uitier);context=$sizeMap[(Get-Choice $uictx)];kv=(Get-Choice $uikv).ToLowerInvariant()}
 foreach($name in 'loop','pdf','ocr','vision','yolo','dave','cloak','crawl','context7','serena','jadx'){$result[$name]=[bool](Get-Variable "ui$name" -ValueOnly).IsChecked}
 [pscustomobject]$result
}
