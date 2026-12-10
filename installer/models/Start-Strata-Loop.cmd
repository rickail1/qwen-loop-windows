@echo off
setlocal
for %%I in ("%~dp0..") do set "MODEL_ROOT=%%~fI\"
set "STRATA_HOME=%MODEL_ROOT%strata\state"
set "STRATA_INSTALL_DIR=%MODEL_ROOT%strata\control-0.2.29"
set "STRATA_DATA_DIR=%MODEL_ROOT%strata\data"
set "STRATA_COMPONENTS_DIR=%MODEL_ROOT%strata\components"
set "STRATA_PROFILE_DIR=%MODEL_ROOT%strata\profiles"
set "STRATA_RUNTIME_DIR=%MODEL_ROOT%strata\runtime"
set "STRATA_STATE_DIR=%MODEL_ROOT%strata\state"
set "STRATA_NO_ACQUIRE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
if /I "%~1"=="runtime" goto managed
if /I "%~1"=="profile" goto managed
call "%MODEL_ROOT%strata\control-0.2.29\bin\strata.cmd" serve --config "%MODEL_ROOT%Plugins\QwenWeb\sc117.json" --host 127.0.0.1 --port 8091 --parallel 1 %*
exit /b %ERRORLEVEL%
:managed
call "%MODEL_ROOT%strata\control-0.2.29\bin\strata.cmd" %*
