@echo off
if not exist "%~dp0setup\ready" (
 call "%~dp0Install.cmd"
) else (
 call "%~dp0Jan\Start-Jan.cmd"
)
exit /b %ERRORLEVEL%
