param($Manifest,$Public,$Previous)
Add-Type -AssemblyName PresentationFramework
[xml]$layout = @"
<Window xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" Title="Qwen 安装向导" Width="882" Height="696" MinWidth="620" MinHeight="470" WindowStartupLocation="CenterScreen" FontFamily="Microsoft YaHei UI" FontSize="14" Background="#F4F6F9" Foreground="#16283B">
 <Window.Resources>
  <Style TargetType="TextBlock"><Setter Property="TextWrapping" Value="Wrap"/></Style>
  <Style x:Key="Section" TargetType="Border"><Setter Property="Background" Value="White"/><Setter Property="BorderBrush" Value="#D6DFE8"/><Setter Property="BorderThickness" Value="1"/><Setter Property="CornerRadius" Value="8"/><Setter Property="Margin" Value="0,0,0,8"/><Setter Property="Padding" Value="14,10"/></Style>
  <Style x:Key="Label" TargetType="TextBlock" BasedOn="{StaticResource {x:Type TextBlock}}"><Setter Property="FontSize" Value="16"/><Setter Property="FontWeight" Value="SemiBold"/><Setter Property="Margin" Value="0,4,8,0"/></Style>
  <Style x:Key="Help" TargetType="TextBlock" BasedOn="{StaticResource {x:Type TextBlock}}"><Setter Property="Foreground" Value="#495B6D"/><Setter Property="FontSize" Value="13"/><Setter Property="LineHeight" Value="19"/><Setter Property="Margin" Value="0,4,0,0"/></Style>
  <Style TargetType="CheckBox"><Setter Property="FontWeight" Value="SemiBold"/><Setter Property="Padding" Value="4,0"/><Setter Property="VerticalContentAlignment" Value="Center"/></Style>
  <Style TargetType="RadioButton">
   <Setter Property="Margin" Value="0,0,6,3"/><Setter Property="MinWidth" Value="48"/><Setter Property="MinHeight" Value="27"/>
   <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="RadioButton">
    <Border Name="tile" Padding="7,3" CornerRadius="5" Background="#F7F9FB" BorderBrush="#C6D1DC" BorderThickness="1">
     <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center" RecognizesAccessKey="True"/>
    </Border>
    <ControlTemplate.Triggers>
     <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="tile" Property="BorderBrush" Value="#5783A1"/></Trigger>
     <Trigger Property="IsChecked" Value="True"><Setter TargetName="tile" Property="Background" Value="#DCEFFF"/><Setter TargetName="tile" Property="BorderBrush" Value="#3278A7"/><Setter Property="Foreground" Value="#124974"/><Setter Property="FontWeight" Value="Bold"/></Trigger>
     <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="tile" Property="BorderBrush" Value="#143D60"/></Trigger>
    </ControlTemplate.Triggers>
   </ControlTemplate></Setter.Value></Setter>
  </Style>
  <Style TargetType="Button"><Setter Property="Padding" Value="18,7"/><Setter Property="Margin" Value="8,0,0,0"/></Style>
 </Window.Resources>
 <DockPanel Margin="26,18">
  <StackPanel DockPanel.Dock="Bottom"><Separator Margin="0,8"/><DockPanel><TextBlock Name="total" VerticalAlignment="Center"/><StackPanel Orientation="Horizontal" HorizontalAlignment="Right"><Button Name="back" Visibility="Collapsed">上一步</Button><Button Name="next" IsDefault="True">下一步</Button></StackPanel></DockPanel></StackPanel>
  <ScrollViewer Name="scroll" HorizontalScrollBarVisibility="Disabled" HorizontalContentAlignment="Stretch" VerticalScrollBarVisibility="Auto"><StackPanel>
   <StackPanel Name="first">
    <DockPanel Margin="0,0,0,4"><TextBlock DockPanel.Dock="Right" VerticalAlignment="Center"><Hyperlink Name="source">SC117 模型发布页 ↗</Hyperlink></TextBlock><TextBlock FontSize="23" FontWeight="SemiBold">选择模型和运行方式</TextBlock></DockPanel>
    <TextBlock Foreground="#495B6D" Margin="0,0,0,13">基础模型由 Qwen 团队开发。SC117 为 Qwen4-35B-A3B 提供三个无审查版本。</TextBlock>
    <Border Style="{StaticResource Section}"><Grid><Grid.ColumnDefinitions><ColumnDefinition Width="120"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
     <TextBlock Style="{StaticResource Label}">模型版本</TextBlock><StackPanel Grid.Column="1"><WrapPanel Name="tier"/><TextBlock Style="{StaticResource Help}">三档共用 11.52 GB 查找表。Compact 下载最小，Ultra 保留的权重精度最高。换档时需下载新模型。</TextBlock></StackPanel>
    </Grid></Border>
    <Border Style="{StaticResource Section}"><Grid><Grid.ColumnDefinitions><ColumnDefinition Width="120"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
     <TextBlock Style="{StaticResource Label}">KV 缓存精度</TextBlock><StackPanel Grid.Column="1"><WrapPanel Name="kv"/><TextBlock Style="{StaticResource Help}">缓存用来记住当前对话。FP16 占用较高，INT8 更省内存。更改精度可以复用已下载的模型。</TextBlock></StackPanel>
    </Grid></Border>
    <Border Style="{StaticResource Section}"><Grid><Grid.ColumnDefinitions><ColumnDefinition Width="120"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
     <TextBlock Style="{StaticResource Label}">初始上下文</TextBlock><StackPanel Grid.Column="1"><WrapPanel Name="ctx"/><TextBlock Style="{StaticResource Help}">一轮能参考的聊天记录、附件和网页总量。窗口越长通常越占内存。安装后可退出 Jan，在 Qwen Settings.cmd 中调整。</TextBlock></StackPanel>
    </Grid></Border>
    <Border Style="{StaticResource Section}"><Grid><Grid.ColumnDefinitions><ColumnDefinition Width="120"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
     <TextBlock Style="{StaticResource Label}">Loop 推理</TextBlock><StackPanel Grid.Column="1"><CheckBox Name="loop" Margin="0,2,0,1">启用 Loop（建议开启）</CheckBox><TextBlock Style="{StaticResource Help}">重复部分推理计算，复杂问题可能受益，出字可能慢一些。额外下载约 147 MB。</TextBlock></StackPanel>
    </Grid></Border>
    <TextBlock Style="{StaticResource Help}" Margin="3,2,0,0">选不准？把本页截图、显卡型号、显存和系统内存一起发给在线 AI，四项可以一次问清。</TextBlock>
   </StackPanel>
   <StackPanel Name="second" Visibility="Collapsed">
    <TextBlock FontSize="24" FontWeight="SemiBold">附加功能</TextBlock>
    <TextBlock Margin="0,5,0,12">Jan 聊天窗口和 Strata 本地运行引擎会自动安装。以下功能都可以跳过，本地文字聊天照常使用。</TextBlock>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="pdf">PDF 文本读取</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">把带文字层的 PDF 拖入聊天，按页提取文字。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="ocr">扫描件 OCR 和版面识别</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">用 PaddleOCR 读取扫描页、图片文字和表格，同时安装 PDF 文本读取。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="vision">Qwen 图片理解</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">安装原生视觉模型，让 Qwen 查看图片内容。模型约 893 MB。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="yolo">YOLOE 物体检测</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">定位图片中的物体，支持标注和参考图匹配。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="dave">DAVE 重复物体计数</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">给相似物体计数和编号，使用 YOLOE 的运行环境，将同时安装物体检测。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="cloak">CloakBrowser 浏览器接入</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">Jan 自带 Exa 联网搜索，无需自己填写 API 密钥。CloakBrowser 额外提供打开和浏览具体网页的能力，需要自己配置授权。只想搜索，或不确定它有什么用，建议跳过。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="crawl">Crawl4AI 网页正文提取</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">整理 Cloak 已打开的网页，可对照多个来源、按章节续读。会同时选中 Cloak，需自己的 Cloak 授权。依赖约 195 MB。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="context7">Context7 开发文档</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">查公开库的 API 和版本用法。库名和简短问题会发给 Context7，匿名额度由服务方提供。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="serena">Serena 本地代码查询</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">给出可信项目文件夹路径，查找符号、定义和跨文件引用。按需启动语言服务器，首次使用某种语言可能额外下载。</TextBlock></StackPanel></Border>
    <Border Style="{StaticResource Section}" Padding="12,7"><StackPanel><CheckBox Name="jadx">JADX 安卓安装包信息</CheckBox><TextBlock Style="{StaticResource Help}" Margin="22,2,0,0">给出本地 APK 路径，查看包名、SDK、权限和清单。按需启动专用 Java，无需系统安装 Java。</TextBlock></StackPanel></Border>
    <TextBlock Margin="0,18,0,0">确认后开始下载。安装中断时，重新打开 Install.cmd 可沿用原选择续传。</TextBlock>
   </StackPanel>
  </StackPanel></ScrollViewer>
 </DockPanel>
</Window>
"@
$win=[Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($layout))
foreach($name in 'first','second','scroll','next','back','total','source','tier','kv','ctx','loop','pdf','ocr','vision','yolo','dave','cloak','crawl','context7','serena','jadx'){Set-Variable -Name "ui$name" -Value $win.FindName($name)}
$sizeMap=[ordered]@{'8K'=8192;'16K'=16384;'32K'=32768;'64K'=65536;'128K'=131072;'256K'=262144;'384K'=393216;'512K'=524288;'768K'=786432;'1M'=1048576}
function Add-Choices($panel, $values, $labels) {
 foreach($value in $values){
  $option = New-Object Windows.Controls.RadioButton
  $option.GroupName = $panel.Name
  $option.Tag = $value
  $caption = if ($labels -and $labels.ContainsKey($value)) {$labels[$value]} else {$value}
  $option.Content = $caption.Replace("_","__")
  [void]$panel.Children.Add($option)
 }
 $panel.Children[0].IsChecked = $true
}
function Get-Choice($panel) {
 foreach($option in $panel.Children){if($option.IsChecked){return [string]$option.Tag}}
}
function Set-Choice($panel, $value) {
 foreach($option in $panel.Children){if($option.Tag -eq $value){$option.IsChecked=$true; return}}
}
Add-Choices $uitier @('Compact','Balanced','Ultra') @{Compact='Compact  11.49 GB';Balanced='Balanced  22.64 GB';Ultra='Ultra  28.08 GB'}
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
$wheels=Get-Content -LiteralPath "$PSScriptRoot/wheel-sizes.json" -Raw -Encoding UTF8|ConvertFrom-Json
function Show-Total {
 $n=[long]$Manifest.tiers.(Get-Choice $uitier).bytes + $Manifest.jan.bytes + $Manifest.engine.bytes + $Public.node.bytes + $Public.control.bytes
 foreach($a in $Manifest.models){
  if($a.file -like '*Loop*' -and !$uiloop.IsChecked){continue}
  if($a.file -like '*Vision*' -and !$uivision.IsChecked){continue}
  $n+=$a.bytes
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
 $uitotal.Text='全新安装预计下载约 {0:N2} GB' -f ($n/1e9)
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
foreach($option in $uitier.Children){$option.Add_Checked({Show-Total})}
$uiback.Add_Click({$uifirst.Visibility='Visible';$uisecond.Visibility='Collapsed';$uiback.Visibility='Collapsed';$uinext.Content='下一步';$uiscroll.ScrollToTop()})
$uinext.Add_Click({
 if($uifirst.Visibility -eq 'Visible'){
  $uifirst.Visibility='Collapsed';$uisecond.Visibility='Visible';$uiback.Visibility='Visible';$uinext.Content='开始安装';$uiscroll.ScrollToTop()
 }else{$win.DialogResult=$true}
})
Show-Total
if($win.ShowDialog() -eq $true){
 $result=[ordered]@{tier=(Get-Choice $uitier);context=$sizeMap[(Get-Choice $uictx)];kv=(Get-Choice $uikv).ToLowerInvariant()}
 foreach($name in 'loop','pdf','ocr','vision','yolo','dave','cloak','crawl','context7','serena','jadx'){$result[$name]=[bool](Get-Variable "ui$name" -ValueOnly).IsChecked}
 [pscustomobject]$result
}
