param(
    [switch]$CheckUi,
    [string]$PreviewDirectory
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
$plugins = Split-Path -Parent $PSScriptRoot
$manager = Join-Path $plugins 'Manage-Plugins.ps1'
$markup = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'Manager.xaml') -Raw -Encoding UTF8
$reader = [Xml.XmlReader]::Create([IO.StringReader]::new($markup))
try { $window = [Windows.Markup.XamlReader]::Load($reader) } finally { $reader.Dispose() }

$ui = @{}
foreach ($name in 'All','Optional','Managed','Folder','Refresh','Back','TitleText','ListPage','DetailPage','Release','Uninstall',
    'DetailKind','DetailVersion','DetailDescription','DetailInfo','DetailPath','DetailMaintenance','Website',
    'Location','Search','ListScroll','Rows','Empty','Status') {
    $ui[$name] = $window.FindName($name)
}
$script:items = @()
$script:filter = 'All'
$script:selected = $null
$script:lastSnapshot = ''
$script:refreshError = $false
$script:operation = $null
$script:operationMessage = ''

function Use-Resource($Control, $Property, [string]$Resource) {
    $Control.SetResourceReference($Property,$Resource)
}

function New-Label([string]$Text, [switch]$Muted) {
    $label = [Windows.Controls.TextBlock]::new()
    $label.Text = $Text
    $label.TextWrapping = 'Wrap'
    if ($Muted) { $label.Style = $window.FindResource('Muted') }
    $label
}

function Mark-Filter {
    foreach ($key in 'All','Optional','Managed') {
        $control = $ui[$key]
        if (!$script:selected -and $key -eq $script:filter) {
            Use-Resource $control ([Windows.Controls.Control]::BackgroundProperty) 'Card'
        } else {
            $control.Background = [Windows.Media.Brushes]::Transparent
        }
    }
}

function Get-StateText($Item) {
    if (!$Item.Installed) { return '缺少文件' }
    if ($Item.BlockedBy.Count) { return '依赖未启用' }
    if (!$Item.Enabled) { return '已停用' }
    if (!$Item.Toggle) { return '由所属服务管理' }
    return '已启用'
}

function Get-SelectedItem {
    $script:items | Where-Object Id -eq $script:selected | Select-Object -First 1
}

function Show-Details {
    $item = Get-SelectedItem
    if (!$item) { Show-List; return }
    $ui.TitleText.Text = $item.Name
    $ui.DetailKind.Text = $item.Kind
    $ui.DetailVersion.Text = $item.Version
    $ui.DetailDescription.Text = $item.Description
    $info = @("$(Get-StateText $item)  ·  $($item.Runtime)")
    if ($item.DependsOn.Count) { $info += "依赖 $($item.DependsOn -join '、')" }
    if ($item.UsedBy.Count) { $info += "供 $($item.UsedBy -join '、') 使用" }
    if ($item.InstallerRequires.Count) { $info += "安装器同时配置 $($item.InstallerRequires -join '、')" }
    if ($item.Missing.Count) { $info += "缺少文件 $($item.Missing -join '、')" }
    $ui.DetailInfo.Text = $info -join "`n"
    $ui.DetailPath.Text = if ($item.Directory) { Join-Path (Split-Path -Parent $plugins) $item.Directory } else { '在 Jan 内置设置中配置' }
    $ui.Website.IsEnabled = $item.Url -match '^https://'
    $ui.Location.IsEnabled = [bool]$item.Directory -and (Test-Path -LiteralPath $ui.DetailPath.Text -PathType Container)
    $ui.Release.Visibility = if ($item.Id -in 'vision','cloak') { 'Visible' } else { 'Collapsed' }
    $ui.Release.Content = if ($item.Id -eq 'cloak') { '关闭 Qwen 专用 Cloak' } else { '释放视觉编码器' }
    $ui.Release.IsEnabled = $item.CanRelease
    $ui.Uninstall.Visibility = if ($item.CanUninstall) { 'Visible' } else { 'Collapsed' }
    $notes = @(
        if ($item.Caller) { "调用方式`n$($item.Caller)" }
        if ($item.Update) { "更新`n$($item.Update)" }
        if ($item.Troubleshooting) { "故障排查`n$($item.Troubleshooting)" }
    )
    $ui.DetailMaintenance.Text = $notes -join "`n`n"
}

function Show-List {
    $script:selected = $null
    $ui.TitleText.Text = $ui[$script:filter].Content
    $ui.ListPage.Visibility = 'Visible'
    $ui.DetailPage.Visibility = 'Collapsed'
    $ui.Back.Visibility = 'Collapsed'
    Mark-Filter
    Draw-Rows
}

function Toggle-Tool($Sender) {
    $id = [string]$Sender.Tag
    $enable = [bool]$Sender.IsChecked
    try {
        $op = if ($enable) { 'Enable' } else { 'Disable' }
        & $manager $op -Id $id | Out-Null
        Read-Items -Force
    } catch {
        $Sender.IsChecked = !$enable
        [void][Windows.MessageBox]::Show($window,$_.Exception.Message,'插件状态更新失败','OK','Warning')
    }
}

function Draw-Rows {
    $query = $ui.Search.Text.Trim()
    $matches = @($script:items | Where-Object {
        ($script:filter -eq 'All' -or ($script:filter -eq 'Optional' -and $_.Toggle) -or
            ($script:filter -eq 'Managed' -and !$_.Toggle)) -and
        (!$query -or "$($_.Name) $($_.Kind) $($_.Version) $($_.Description)" -like ('*'+[Management.Automation.WildcardPattern]::Escape($query)+'*'))
    })
    $ui.Rows.Children.Clear()
    $ui.Empty.Visibility = if ($matches.Count) { 'Collapsed' } else { 'Visible' }
    foreach ($item in $matches) {
        $card = [Windows.Controls.Border]::new()
        $card.CornerRadius = [Windows.CornerRadius]::new(12)
        $card.Margin = [Windows.Thickness]::new(0,0,0,8)
        $card.Padding = [Windows.Thickness]::new(14,11,14,11)
        $card.BorderThickness = [Windows.Thickness]::new(1)
        Use-Resource $card ([Windows.Controls.Border]::BackgroundProperty) 'Card'
        Use-Resource $card ([Windows.Controls.Border]::BorderBrushProperty) 'Line'
        $row = [Windows.Controls.Grid]::new()
        $main = [Windows.Controls.ColumnDefinition]::new()
        $side = [Windows.Controls.ColumnDefinition]::new()
        $side.Width = [Windows.GridLength]::Auto
        [void]$row.ColumnDefinitions.Add($main)
        [void]$row.ColumnDefinitions.Add($side)
        $card.Child = $row

        $summary = [Windows.Controls.StackPanel]::new()
        $summary.Margin = [Windows.Thickness]::new(0,0,12,0)
        $head = New-Label $item.Name
        $head.FontSize = 16
        $head.FontWeight = 'SemiBold'
        $meta = New-Label "$($item.Kind)  ·  $($item.Version)" -Muted
        $meta.FontSize = 12
        $meta.Margin = [Windows.Thickness]::new(0,4,0,4)
        $description = New-Label $item.Description
        [void]$summary.Children.Add($head)
        [void]$summary.Children.Add($meta)
        [void]$summary.Children.Add($description)
        [void]$row.Children.Add($summary)

        $actions = [Windows.Controls.StackPanel]::new()
        [Windows.Controls.Grid]::SetColumn($actions,1)
        $actions.MinWidth = 148
        $actions.VerticalAlignment = 'Center'
        $actionRow = [Windows.Controls.StackPanel]::new()
        $actionRow.Orientation = 'Horizontal'
        $actionRow.HorizontalAlignment = 'Right'
        $details = [Windows.Controls.Button]::new()
        $details.Style = $window.FindResource('Pill')
        $details.Content = '详情'
        $details.Tag = $item.Id
        $details.Add_Click({
            param($sender,$eventArgs)
            $script:selected = [string]$sender.Tag
            $ui.ListPage.Visibility = 'Collapsed'
            $ui.DetailPage.Visibility = 'Visible'
            $ui.Back.Visibility = 'Visible'
            $ui.DetailPage.ScrollToTop()
            Mark-Filter
            Show-Details
        })
        [void]$actionRow.Children.Add($details)
        if ($item.Toggle) {
            $switch = [Windows.Controls.Primitives.ToggleButton]::new()
            $switch.Style = $window.FindResource('Switch')
            $switch.Margin = [Windows.Thickness]::new(10,0,0,0)
            $switch.VerticalAlignment = 'Center'
            $switch.Tag = $item.Id
            $switch.IsChecked = [bool]$item.Enabled -and $item.Installed
            $switch.IsEnabled = $item.Installed -and !$item.BlockedBy.Count
            $switch.ToolTip = if ($item.BlockedBy.Count) { '先启用 '+($item.BlockedBy -join '、') } else { '启用或停用 '+$item.Name }
            [Windows.Automation.AutomationProperties]::SetName($switch,$switch.ToolTip)
            $switch.Add_Click({ param($sender,$eventArgs) Toggle-Tool $sender })
            [void]$actionRow.Children.Add($switch)
        }
        $status = New-Label "$(Get-StateText $item)  ·  $($item.Runtime)" -Muted
        $status.Margin = [Windows.Thickness]::new(0,6,0,0)
        $status.FontSize = 12
        $status.HorizontalAlignment = 'Right'
        [void]$actions.Children.Add($actionRow)
        [void]$actions.Children.Add($status)
        [void]$row.Children.Add($actions)
        [void]$ui.Rows.Children.Add($card)
    }
}

function Read-Items([switch]$Force) {
    try {
        $snapshot = & $manager Snapshot
        if ($Force -or $script:lastSnapshot -ne $snapshot) {
            $script:items = $snapshot | ConvertFrom-Json
            $script:lastSnapshot = $snapshot
            if ($script:selected) { Show-Details } else { Draw-Rows }
        }
        $ui.Status.Text = if ($script:operationMessage) { $script:operationMessage } else { "$($script:items.Count) 项 · 状态自动更新" }
        $script:refreshError = $false
    } catch {
        $script:refreshError = $true
        $ui.Status.Text = "读取插件清单失败。$($_.Exception.Message)"
    }
}

function Start-Operation([string]$Action, [string]$Id, [string]$Token, [string]$Message) {
    if ($script:operation) { return }
    try {
        $script:operation = Start-Job -ScriptBlock {
            param($Path,$Action,$Id,$Token)
            $ErrorActionPreference = 'Stop'
            if ($Token) { & $Path $Action -Id $Id -PlanToken $Token }
            else { & $Path $Action -Id $Id }
        } -ArgumentList $manager,$Action,$Id,$Token
        $window.Content.IsEnabled = $false
        $ui.Status.Text = $Message
    } catch {
        [void][Windows.MessageBox]::Show($window,$_.Exception.Message,'执行失败','OK','Warning')
    }
}

function Complete-Operation {
    if (!$script:operation -or $script:operation.State -in 'NotStarted','Running') { return }
    try {
        $script:operationMessage = (Receive-Job $script:operation -ErrorAction Stop | Out-String).Trim()
    } catch {
        $script:operationMessage = $_.Exception.Message
        [void][Windows.MessageBox]::Show($window,$script:operationMessage,'插件管理','OK','Warning')
    } finally {
        Remove-Job $script:operation -Force
        $script:operation = $null
        $window.Content.IsEnabled = $true
        Read-Items -Force
    }
}

$ui.Search.Add_TextChanged({ Draw-Rows })
foreach ($key in 'All','Optional','Managed') {
    $ui[$key].Tag = $key
    $ui[$key].Add_Click({ param($sender,$eventArgs) $script:filter = $sender.Tag; Show-List })
}
$ui.Back.Add_Click({ Show-List })
$ui.Refresh.Add_Click({ Read-Items -Force })
$ui.Folder.Add_Click({ Invoke-Item -LiteralPath $plugins })
$ui.Release.Add_Click({
    $item = Get-SelectedItem
    if (!$item.CanRelease) { return }
    if ($item.Id -eq 'cloak' -and [Windows.MessageBox]::Show($window,
        '关闭 Qwen 专用 Cloak 会关闭它当前的标签页。继续吗？','关闭浏览器','YesNo','Question','No') -ne 'Yes') { return }
    Start-Operation 'Release' $item.Id '' '正在释放资源…'
})
$ui.Uninstall.Add_Click({
    $item = Get-SelectedItem
    if (!$item.CanUninstall) { return }
    try {
        $plan = & $manager UninstallPlan -Id $item.Id | ConvertFrom-Json
        $lines = @("移除 $($plan.Name) 的以下文件或目录",($plan.Paths -join "`n"))
        if ($plan.Dependents.Count) { $lines += "会连带停用 $($plan.Dependents -join '、')" }
        if ($plan.Keep.Count) { $lines += "保留 $($plan.Keep -join '、')" }
        $lines += '请先从托盘完全退出 Jan。确认后文件会直接移除。'
        if ([Windows.MessageBox]::Show($window,($lines -join "`n`n"),'确认卸载','YesNo','Warning','No') -eq 'Yes') {
            Start-Operation 'Uninstall' $item.Id $plan.Token '正在卸载…'
        }
    } catch {
        [void][Windows.MessageBox]::Show($window,$_.Exception.Message,'无法生成卸载预览','OK','Warning')
    }
})
$ui.Website.Add_Click({
    $item = Get-SelectedItem
    if ($item.Url -match '^https://') { Start-Process $item.Url }
})
$ui.Location.Add_Click({
    if ($ui.Location.IsEnabled) { Invoke-Item -LiteralPath $ui.DetailPath.Text }
})
Mark-Filter
Read-Items -Force

if ($CheckUi) {
    if ($script:refreshError -or $ui.Rows.Children.Count -ne $script:items.Count -or !$script:items.Count) {
        throw $ui.Status.Text
    }
    $ui.Search.Text = 'PaddleOCR'
    Draw-Rows
    if (!$ui.Rows.Children.Count -or $ui.Rows.Children.Count -ge $script:items.Count) {
        throw "Filter did not narrow the inventory ($($ui.Rows.Children.Count) of $($script:items.Count))."
    }
    $ui.Search.Clear()
    $script:selected = 'serena'
    Show-Details
    if ($ui.TitleText.Text -ne 'Serena' -or $ui.DetailVersion.Text -ne '2.1.0') { throw 'Incorrect detail binding.' }
    Show-List
    if ($PreviewDirectory) {
        $window.WindowStartupLocation = 'Manual'
        $window.Left = -16000
        $window.Top = -16000
        $window.Width = 1040
        $window.Height = 690
        $window.WindowStyle = 'None'
        $window.ShowActivated = $false
        $window.ShowInTaskbar = $false
        $window.Show()
        foreach ($name in 'manager-light.png','manager-details.png') {
            if ($name -eq 'manager-details.png') {
                $script:selected = 'cloak'
                $ui.ListPage.Visibility = 'Collapsed'
                $ui.DetailPage.Visibility = 'Visible'
                $ui.Back.Visibility = 'Visible'
                Show-Details
            }
            $window.UpdateLayout()
            $window.Dispatcher.Invoke([Action]{},[Windows.Threading.DispatcherPriority]::ApplicationIdle)
            $bitmap = [Windows.Media.Imaging.RenderTargetBitmap]::new(1040,690,96,96,[Windows.Media.PixelFormats]::Pbgra32)
            $bitmap.Render($window)
            $png = [Windows.Media.Imaging.PngBitmapEncoder]::new()
            $png.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($bitmap))
            $stream = [IO.File]::Create((Join-Path $PreviewDirectory $name))
            try { $png.Save($stream) } finally { $stream.Dispose() }
        }
        $window.Close()
    }
    "WPF UI check passed ($($script:items.Count) tools)."
    return
}

$timer = [Windows.Threading.DispatcherTimer]::new()
$timer.Interval = [TimeSpan]::FromSeconds(3)
$timer.Add_Tick({
    if ($script:operation) { Complete-Operation }
    elseif ($window.IsVisible) { Read-Items }
})
$window.Add_Closing({ param($sender,$eventArgs) if ($script:operation) { $eventArgs.Cancel = $true } })
$window.Add_Closed({ $timer.Stop() })
$timer.Start()
[void]$window.ShowDialog()

