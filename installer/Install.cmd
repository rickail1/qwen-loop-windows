@echo off
setlocal
set "PSModulePath=%SystemRoot%\System32\WindowsPowerShell\v1.0\Modules"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0setup\Setup.ps1"
if %ERRORLEVEL% EQU 20 exit /b 0
if errorlevel 1 (
    echo.
    echo Setup stopped. Run Install.cmd again to resume after fixing the error above.
    pause
    exit /b 1
)
call "%~dp0Jan\Start-Jan.cmd"
exit /b
