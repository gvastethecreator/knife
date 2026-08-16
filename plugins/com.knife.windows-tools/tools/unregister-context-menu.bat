@echo off
setlocal

set PLUGIN_ID=%1
if "%PLUGIN_ID%"=="" set PLUGIN_ID=com.knife.fibo-rmbg

if not exist "%~dp0..\..\..\target\debug\knife-cli.exe" (
  echo target\debug\knife-cli.exe was not found. Run cargo build first.
  exit /b 1
)

"%~dp0..\..\..\target\debug\knife-cli.exe" windows unregister %PLUGIN_ID% --plugins-root "%~dp0..\..\..\plugins"
