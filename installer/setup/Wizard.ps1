param($Manifest,$Public,$Previous)
. "$PSScriptRoot/ModelAssets.ps1"
Add-Type -AssemblyName PresentationFramework
[xml]$layout = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Wizard.xaml'))
$win=[Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($layout))
foreach($name in 'vram','ram','first','second','scroll','next','back','total','source','tier','dealignTier','dealignSource','kv','ctx','loop','pdf','ocr','vision','manga','yolo','dave','omni','advanced','cloak','crawl','context7','serena','jadx'){Set-Variable -Name "ui$name" -Value $win.FindName($name)}
$mangaBytes=($Public.manga | Measure-Object -Property bytes -Sum).Sum
$win.FindName('mangaSize').Text='{0:N2}' -f ($mangaBytes/1e9)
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
Add-Choices $uitier @($Manifest.tiers.psobject.Properties | Where-Object {$_.Value.author -eq 'SC117'} | ForEach-Object Name) $labels
Add-Choices $uidealignTier @($Manifest.tiers.psobject.Properties | Where-Object {$_.Value.author -eq 'DealignAI'} | ForEach-Object Name) $labels
Add-Choices $uikv @('INT8','FP16','FP8','K8V4','Q4_0') $null
Add-Choices $uictx @($sizeMap.Keys) $null

# Read capacity for display and validation only. Never select a reserve from it.
function Get-VideoMiB {
 $exe=Join-Path $env:SystemRoot 'System32/nvidia-smi.exe'
 if(!(Test-Path -LiteralPath $exe)){return}
 $p=New-Object Diagnostics.Process
 $p.StartInfo.FileName=$exe
 $p.StartInfo.Arguments='--id=0 --query-gpu=memory.total --format=csv,noheader,nounits'
 $p.StartInfo.UseShellExecute=$false
 $p.StartInfo.CreateNoWindow=$true
 $p.StartInfo.RedirectStandardOutput=$true
 try {
  [void]$p.Start()
  if(!$p.WaitForExit(4000)){$p.Kill();return}
  $value=$p.StandardOutput.ReadToEnd().Trim()
  if($p.ExitCode -eq 0 -and $value -match '^[0-9]+$'){return [int]$value}
 } catch {return} finally {$p.Dispose()}
}
function Initialize-Reserve($box,$total,$key,$capacity){
 $box.Tag=$capacity
 $total.Text=if($capacity -gt 0){'共 {0:0.##} GiB' -f ($capacity/1024)}else{'容量未知'}
 foreach($n in 0,0.5,1,1.5,2,3,4,6,8,10,12,16,24,32,48,64){
  if(!$capacity -or $n*1024 -lt $capacity){[void]$box.Items.Add([string]$n)}
 }
 if($Previous -and $null -ne $Previous.$key){$box.Text=[string]($Previous.$key/1024)}
}
function Read-Reserve($box,$label){
 $value=$box.Text.Trim().Replace(',','.')
 if($value -notmatch '^[0-9]{1,7}(\.[0-9]{1,10})?$'){throw "请填写$label（GiB），可输入 0 或正数。"}
 $mib=[math]::Round(([decimal]$value * 1024),0,[MidpointRounding]::AwayFromZero)
 if($mib -gt 2147483647 -or ($mib -eq 0 -and [decimal]$value -gt 0)){throw "$label 超出范围，请按 MiB 或更大的单位换算为 GiB。"}
 if($box.Tag -gt 0 -and $mib -ge $box.Tag){throw "$label 必须小于总容量。"}
 return [int]$mib
}
function Confirm-Reserves {
 $errorLabel=$win.FindName('reserveError')
 $errorLabel.Visibility='Collapsed'
 try {
  $box=$uivram
  $box.DataContext=Read-Reserve $box '预留显存'
  $box=$uiram
  $box.DataContext=Read-Reserve $box '预留系统内存'
  return $true
 } catch {
  $errorLabel.Text=$_.Exception.Message
  $errorLabel.Visibility='Visible'
  [void]$box.Focus()
  $errorLabel.BringIntoView()
  return $false
 }
}
$physical=$null
try {
 $physical=(Get-CimInstance Win32_PhysicalMemory -OperationTimeoutSec 4 -ErrorAction Stop | Measure-Object Capacity -Sum).Sum / 1MB
} catch {}
Initialize-Reserve $uivram ($win.FindName('vramTotal')) 'vramMiB' (Get-VideoMiB)
Initialize-Reserve $uiram ($win.FindName('ramTotal')) 'ramMiB' $physical

$uiloop.IsChecked=$true
$uipdf.IsChecked=$true
if($Previous){
 Set-Choice $uitier $Previous.tier
 Set-Choice $uikv $Previous.kv.ToUpperInvariant()
 Set-Choice $uictx (@($sizeMap.Keys|Where-Object {$sizeMap[$_] -eq $Previous.context})[0])
 foreach($name in 'loop','pdf','ocr','vision','manga','yolo','dave','omni','advanced','cloak','crawl','context7','serena','jadx'){(Get-Variable "ui$name" -ValueOnly).IsChecked=[bool]$Previous.$name}
}
$uisource.Add_Click({Start-Process 'https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata'})
$uidealignSource.Add_Click({Start-Process 'https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF'})
$profilesForSize=Get-Content -Raw -Encoding UTF8 -LiteralPath "$PSScriptRoot/profiles.json"|ConvertFrom-Json
$wheels=Get-Content -LiteralPath "$PSScriptRoot/wheel-sizes.json" -Raw -Encoding UTF8|ConvertFrom-Json
function Show-Total {
 $tierName=Get-Choice $uitier
 $familyName=$Manifest.tiers.$tierName.author
 $choice=$profilesForSize.$familyName
 $n=[long]$Manifest.jan.bytes + $choice.engine.bytes + $Public.node.bytes + $choice.control.bytes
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
 if($uimanga.IsChecked){$n+=$mangaBytes}
 if($uiomni.IsChecked){$n+=19300000000}
 if($uiadvanced.IsChecked){$n+=560000000}
 if($uidave.IsChecked){$n+=$Public.dave.bytes+$Public.daveVerification.bytes}
 $uitotal.Text='约 {0:N2} GB' -f ($n/1e9)
}
$uiocr.Add_Checked({$uipdf.IsChecked=$true;$uipdf.IsEnabled=$false})
$uiocr.Add_Unchecked({$uipdf.IsEnabled=$true})
$uiadvanced.Add_Checked({$uiomni.IsChecked=$true;$uiomni.IsEnabled=$false})
$uiadvanced.Add_Unchecked({$uiomni.IsEnabled=$true})
$uiomni.IsEnabled=!$uiadvanced.IsChecked
$uimanga.Add_Checked({$uivision.IsChecked=$true;$uivision.IsEnabled=$false})
$uimanga.Add_Unchecked({$uivision.IsEnabled=$true})
if($uimanga.IsChecked){$uivision.IsChecked=$true;$uivision.IsEnabled=$false}
$uidave.Add_Checked({$uiyolo.IsChecked=$true;$uiyolo.IsEnabled=$false})
$uidave.Add_Unchecked({$uiyolo.IsEnabled=$true})
$uicrawl.Add_Checked({$uicloak.IsChecked=$true;$uicloak.IsEnabled=$false})
$uicrawl.Add_Unchecked({$uicloak.IsEnabled=$true})
if($uicrawl.IsChecked){$uicloak.IsChecked=$true}
$uicloak.IsEnabled=!$uicrawl.IsChecked
$uipdf.IsEnabled=!$uiocr.IsChecked
$uiyolo.IsEnabled=!$uidave.IsChecked
foreach($box in $uiloop,$uipdf,$uiocr,$uivision,$uimanga,$uiyolo,$uidave,$uiomni,$uiadvanced,$uicrawl,$uicontext7,$uiserena,$uijadx){$box.Add_Checked({Show-Total});$box.Add_Unchecked({Show-Total})}
foreach($option in (Get-Options $uitier)){$option.Add_Checked({Show-Total})}
$uiback.Add_Click({Show-Page $false})
$uinext.Add_Click({
 if ($uifirst.Visibility -eq 'Visible') {if(Confirm-Reserves){Show-Page $true}}
 else {$win.DialogResult=$true}
})
Show-Page $false
Show-Total
if($win.ShowDialog() -eq $true){
 $result=[ordered]@{vramMiB=$uivram.DataContext;ramMiB=$uiram.DataContext;tier=(Get-Choice $uitier);context=$sizeMap[(Get-Choice $uictx)];kv=(Get-Choice $uikv).ToLowerInvariant()}
 foreach($name in 'loop','pdf','ocr','vision','manga','yolo','dave','omni','advanced','cloak','crawl','context7','serena','jadx'){$result[$name]=[bool](Get-Variable "ui$name" -ValueOnly).IsChecked}
 [pscustomobject]$result
}
