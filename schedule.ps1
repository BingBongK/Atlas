$ErrorActionPreference='Stop'
$action=New-ScheduledTaskAction -Execute (Get-Command pwsh.exe).Source -Argument ('-WindowStyle Hidden -NoProfile -File "' + $PSScriptRoot + '\update.ps1" -Quiet')
$trigger=New-ScheduledTaskTrigger -Daily -At '07:00'
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'Atlas Daily Brief' -Action $action -Trigger $trigger -Settings $settings -Description 'Refresh the local Atlas news edition at 7 AM.'
'Enabled. To stop, delete Atlas Daily Brief in Windows Task Scheduler.'
