@echo off
setlocal

set PLUGIN_ID=%1
if "%PLUGIN_ID%"=="" set PLUGIN_ID=com.knife.fibo-rmbg

if not exist "%~dp0..\..\..\target\debug\knife-cli.exe" (
  echo Compilando knife-cli en modo debug...
  pushd "%~dp0..\..\.."
  cargo build
  popd
)

"%~dp0..\..\..\target\debug\knife-cli.exe" windows register %PLUGIN_ID% --plugins-root "%~dp0..\..\..\plugins" --cli-path "%~dp0..\..\..\target\debug\knife-cli.exe"
