# Register daily incremental ingestion in Windows Task Scheduler
# Default schedule: daily at 07:00 Europe/Belgrade (adjust local machine TZ if needed).
param(
    [string]$TaskName = "SerbianProcurementIntel-DailyIngest",
    [string]$StartTime = "07:00",
    [string]$RepoPath = (Resolve-Path "$PSScriptRoot\..\..").Path,
    [string]$ExportFile = "",
    [int]$LookbackHours = 48
)

$PythonExe = (Get-Command python).Source
$ArgsList = "-m procurement_intel.cli.main ingest-daily --lookback-hours $LookbackHours"
if ($ExportFile -ne "") {
    $ArgsList += " --export-file `"$ExportFile`""
}

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument $ArgsList -WorkingDirectory $RepoPath
$Trigger = New-ScheduledTaskTrigger -Daily -At $StartTime
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null
Write-Output "Registered '$TaskName' daily at $StartTime (StartWhenAvailable enabled for missed-run recovery)."
