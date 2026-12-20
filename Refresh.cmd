@echo off
cd /d "%~dp0"
echo Gathering the last 24 hours of reporting...
pwsh.exe -NoProfile -File "%~dp0update.ps1"
if errorlevel 1 pause
