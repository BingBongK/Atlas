@echo off
echo Register Atlas Daily Brief in Windows Task Scheduler for 7 AM local time?
choice /C YN
if errorlevel 2 exit /b
pwsh.exe -NoProfile -File "%~dp0schedule.ps1"
pause
