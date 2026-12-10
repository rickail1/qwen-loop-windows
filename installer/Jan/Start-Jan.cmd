@echo off
setlocal
set "QWEN_JAN_DIR=%~dp0."
powershell.exe -NoProfile -WindowStyle Hidden -Command "$app=(Resolve-Path -LiteralPath $env:QWEN_JAN_DIR).Path; $root=Split-Path -Parent $app; Start-Process -FilePath (Join-Path $root 'Plugins/QwenWeb/runtime/node.exe') -ArgumentList 'PdfBridge/bridge.cjs' -WorkingDirectory $app -WindowStyle Hidden"
exit /b %ERRORLEVEL%
