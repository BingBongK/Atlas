@echo off
setlocal
set "ps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if /i "%~1"=="-SelfTest" (
  "%ps%" -NoProfile -File "%~dp0Test-Currents.ps1" -SelfTest
  exit /b
)
"%ps%" -NoProfile -File "%~dp0Test-Currents.ps1"
set "rc=%errorlevel%"
if not defined MSYSTEM pause
exit /b %rc%
