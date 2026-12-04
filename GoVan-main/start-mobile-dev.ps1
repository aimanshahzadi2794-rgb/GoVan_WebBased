param([string]$Serial, [string]$Outbox)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot
$adb = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
if (!$Serial) {
    $devices = @(& $adb devices | Where-Object { $_ -match '^\S+\s+device$' })
    if ($devices.Count -ne 1) { throw 'Connect one authorized phone, or specify -Serial.' }
    $Serial = ($devices[0] -split '\s+')[0]
}
if ($Serial -notmatch '^[A-Za-z0-9._:-]+$') { throw 'Invalid device identifier.' }
if (!$Outbox) {
    $available = @(Get-ChildItem "$env:LOCALAPPDATA\GoVan\demo-*\outbox" -Directory)
    if ($available.Count -ne 1) { throw 'Specify the existing private development -Outbox path.' }
    $Outbox = $available[0].FullName
}
$outboxPath = (Resolve-Path -LiteralPath $Outbox).Path
$python = (Get-Command python.exe).Source
$supervisor = Join-Path $repo 'backend\scripts\mobile_dev_server.py'
$taskName = 'GoVan Local Mobile Demo'
$action = New-ScheduledTaskAction -Execute $python -Argument ('"{0}" --outbox "{1}" --serial "{2}"' -f $supervisor,$outboxPath,$Serial) -WorkingDirectory $repo
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity
Register-ScheduledTask -TaskName $taskName -Action $action -Settings $settings -Trigger $trigger -Principal $principal -Force | Out-Null
Start-ScheduledTask -TaskName $taskName
Write-Output "Started $taskName for the signed-in Windows user. Status log: $(Split-Path $outboxPath)\mobile-auth-status.log"
