$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root 'strata\control-0.2.29\python\python.exe'
$cloakDir = Join-Path $root 'Plugins\QwenWeb'
$stateFile = Join-Path $PSScriptRoot 'user-settings.json'
$state = if (Test-Path -LiteralPath $stateFile) {
    Get-Content -LiteralPath $stateFile -Raw -Encoding UTF8 | ConvertFrom-Json
} else { [pscustomobject]@{ context = 8192; kv = 'int8'; cloak = $false } }
$mcpPath = Join-Path $root 'Jan\Data\mcp_config.json'
if (Test-Path -LiteralPath $mcpPath) {
    $mcp = Get-Content -LiteralPath $mcpPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $savedCloak = $mcp.mcpServers.'Qwen CloakBrowser'
    if ($null -ne $savedCloak) { $state.cloak = [bool]$savedCloak.active }
}

$form = New-Object Windows.Forms.Form
$form.Text = 'Qwen 设置'
$form.ClientSize = New-Object Drawing.Size(480, 282)
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.StartPosition = 'CenterScreen'
$form.Font = New-Object Drawing.Font('Microsoft YaHei UI', 10)

function Add-Control($control, $x, $y, $width, $height) {
    $control.SetBounds($x, $y, $width, $height)
    $form.Controls.Add($control)
}

$sizes = [ordered]@{'8K'=8192; '16K'=16384; '32K'=32768; '64K'=65536; '128K'=131072; '256K'=262144; '384K'=393216; '512K'=524288; '768K'=786432; '1M'=1048576}
$contextLabel = New-Object Windows.Forms.Label
$contextLabel.Text = '上下文长度'
Add-Control $contextLabel 20 23 126 25
$context = New-Object Windows.Forms.ComboBox
$context.DropDownStyle = 'DropDownList'
$context.Items.AddRange([object[]]@($sizes.Keys))
$context.SelectedItem = $sizes.Keys | Where-Object { $sizes[$_] -eq $state.context } | Select-Object -First 1
Add-Control $context 153 20 156 30

$kvLabel = New-Object Windows.Forms.Label
$kvLabel.Text = 'KV 缓存精度'
Add-Control $kvLabel 20 63 126 25
$kv = New-Object Windows.Forms.ComboBox
$kv.DropDownStyle = 'DropDownList'
$kv.Items.AddRange([object[]]@('FP16', 'INT8', 'FP8', 'K8V4', 'Q4_0'))
$kv.SelectedItem = $state.kv.ToUpperInvariant()
Add-Control $kv 153 60 156 30

$cloak = New-Object Windows.Forms.CheckBox
$cloak.Text = '在 Jan 中启用 CloakBrowser 联网工具'
$cloak.Checked = $state.cloak
Add-Control $cloak 20 106 420 28

$license = New-Object Windows.Forms.Button
$license.Text = '设置浏览器授权'
Add-Control $license 20 145 155 34
$license.Add_Click({
    $script = Join-Path $cloakDir 'cloak_cli.py'
    Start-Process -FilePath $python -ArgumentList @('-B', ('"' + $script + '"')) -WindowStyle Normal -Wait
})

$test = New-Object Windows.Forms.Button
$test.Text = '测试浏览器连接'
Add-Control $test 191 145 155 34
$test.Add_Click({
    $form.UseWaitCursor = $true
    $hint.Text = '正在连接。首次测试会下载 CloakBrowser，可能需要几分钟。'
    $form.Refresh()
    try {
        & $python -B (Join-Path $cloakDir 'browser_session.py') --start
        $hint.Text = if ($LASTEXITCODE -eq 0) {
            '浏览器连接成功。勾选上方选项，保存后在 Jan 中使用。'
        } else { '连接失败。请检查授权和网络。详情见 Plugins\QwenWeb\browser-host.log。' }
    } finally {
        $form.UseWaitCursor = $false
    }
})

$hint = New-Object Windows.Forms.Label
$hint.Text = '保存后重新打开 Jan。聊天记录和已下载的模型会保留。'
Add-Control $hint 20 190 450 47
$save = New-Object Windows.Forms.Button
$save.Text = '保存'
Add-Control $save 354 239 104 31
$save.Add_Click({
    $janPath = Join-Path $root 'Jan\App\Jan-Desktop.exe'
    if (Get-Process -Name 'Jan-Desktop' -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $janPath }) {
        $hint.Text = '请先用托盘菜单完全退出本安装目录的 Jan，再保存。'
        return
    }
    $mode = if ($cloak.Checked) { 'on' } else { 'off' }
    & $python -B (Join-Path $PSScriptRoot 'configure.py') --context ($sizes[$context.SelectedItem]) --kv ($kv.SelectedItem.ToLowerInvariant()) --cloak $mode
    if ($LASTEXITCODE -eq 0) { $form.Close() }
    else { $hint.Text = '保存失败。具体错误显示在启动设置的窗口中。' }
})
$plan = Get-Content -LiteralPath "$PSScriptRoot/install-options.json" -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not $plan.cloak) {
    $license.Enabled = $false
    $test.Enabled = $false
    $cloak.Enabled = $false
    $cloak.Checked = $false
    $cloak.Text = 'CloakBrowser 未选装，可重新打开 Install.cmd 添加'
}
$form.AcceptButton = $save
[void]$form.ShowDialog()
