[CmdletBinding()]
param([string]$Serial)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root 'backend'
$db = Join-Path $backend 'govan.db'
$supervisor = Join-Path $backend 'scripts\mobile_dev_server.py'
$govanPrivate = Join-Path $env:LOCALAPPDATA 'GoVan'
$logs = Join-Path $govanPrivate 'logs'
$adb = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'

if (!(Test-Path -LiteralPath $db -PathType Leaf)) {
  throw "The expected local SQLite database is missing: $db. No database was created or replaced."
}
if (!(Test-Path -LiteralPath $supervisor -PathType Leaf)) {
  throw "The GoVan service supervisor is missing: $supervisor"
}
New-Item -ItemType Directory -Force -Path $logs | Out-Null

$python = $null
$venvPython = Join-Path $backend 'venv\Scripts\python.exe'
if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
  & $venvPython -c 'import fastapi, uvicorn, sqlalchemy' *> $null
  if ($LASTEXITCODE -eq 0) { $python = $venvPython }
}
if (!$python) {
  $candidate = Get-Command python.exe -ErrorAction SilentlyContinue
  if ($candidate) {
    & $candidate.Source -c 'import fastapi, uvicorn, sqlalchemy' *> $null
    if ($LASTEXITCODE -eq 0) { $python = $candidate.Source }
  }
}
if (!$python) {
  throw 'GoVan Python dependencies are unavailable. Activate backend\venv and install backend\requirements.txt.'
}
if (!(Get-Command node.exe -ErrorAction SilentlyContinue)) {
  throw 'Node.js is unavailable. Install/use the project Node runtime before starting the web portals.'
}

$outboxes = @(
  Get-ChildItem -Path (Join-Path $govanPrivate 'demo-*\outbox') -Directory -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending
)
if ($outboxes.Count -gt 0) {
  $outbox = $outboxes[0].FullName
} else {
  $outbox = Join-Path $govanPrivate 'local-development\outbox'
  New-Item -ItemType Directory -Force -Path $outbox | Out-Null
}
$resolvedOutbox = (Resolve-Path -LiteralPath $outbox).Path
$privateRoot = (Resolve-Path -LiteralPath $govanPrivate).Path
if (!$resolvedOutbox.StartsWith($privateRoot, [StringComparison]::OrdinalIgnoreCase)) {
  throw 'Email outbox must stay under the private LocalAppData\GoVan folder.'
}

$existing = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($existing) {
  try {
    $health = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 'http://127.0.0.1:8000/health'
    if ($health.StatusCode -ne 200) { throw 'Health endpoint did not return 200.' }
    Write-Host "Backend: already healthy on port 8000 (PID $($existing.OwningProcess)); reusing it."
  } catch {
    throw "Port 8000 is occupied but GoVan /health did not pass. No process was stopped. Resolve the port conflict, then rerun. $($_.Exception.Message)"
  }
} else {
  Write-Host 'Backend: no listener found; the persistent supervisor will start it.'
}

$arguments = '"{0}" --outbox "{1}"' -f $supervisor, $resolvedOutbox
if ($Serial) {
  if ($Serial -notmatch '^[A-Za-z0-9._:-]+$') { throw 'Invalid Android device identifier.' }
  $arguments += ' --serial "{0}"' -f $Serial
}
$taskName = 'GoVan Local Mobile Demo'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1)
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $taskName -Action $action -Settings $settings -Trigger $trigger -Principal $principal -Force | Out-Null
Start-ScheduledTask -TaskName $taskName
$supervisorPid = 'Task Scheduler'

$checks = @(
  @{Name='Backend API'; Url='http://127.0.0.1:8000/health'},
  @{Name='Admin Web / Fleet Manager'; Url='http://127.0.0.1:5173/'},
  @{Name='Parent PWA'; Url='http://127.0.0.1:5174/'},
  @{Name='Super Admin Portal'; Url='http://127.0.0.1:5175/'},
  @{Name='Public organization enrollment'; Url='http://127.0.0.1:5500/INDEX.HTML'}
)
$deadline = (Get-Date).AddSeconds(50)
$pending = @($checks)
while ($pending.Count -gt 0 -and (Get-Date) -lt $deadline) {
  $pending = @($pending | Where-Object {
    try {
      (Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 $_.Url).StatusCode -ne 200
    } catch { $true }
  })
  if ($pending.Count -gt 0) { Start-Sleep -Seconds 2 }
}
if ($pending.Count -gt 0) {
  $names = ($pending | ForEach-Object Name) -join ', '
  throw "Services did not become healthy: $names. Review $consoleErr and $logs\service-*.log."
}

Write-Host 'GoVan services are healthy:'
foreach ($check in $checks) {
  Write-Host ("  {0}  {1}" -f $check.Name, $check.Url.Replace('127.0.0.1','localhost'))
}
Write-Host "Active local database: $db (SQLite; existing file reused; no migrations run)"
Write-Host "Private service logs: $logs"
Write-Host "Private auth status log: $(Join-Path (Split-Path $resolvedOutbox) 'mobile-auth-status.log')"
$taskState = (Get-ScheduledTask -TaskName $taskName).State
if ($taskState -eq 'Running') {
  Write-Host "Persistent Windows task '$taskName' is running; it starts at user logon and refreshes ADB forwarding."
} else {
  $lastResult = (Get-ScheduledTaskInfo -TaskName $taskName).LastTaskResult
  Write-Warning "Persistent Windows task state is $taskState (last exit $lastResult). Check Task Scheduler history; the local services are responding now."
}
if (Test-Path -LiteralPath $adb) {
  $deviceLines = @(& $adb devices 2>$null | Where-Object { $_ -match '^\S+\s+(device|unauthorized)$' })
  if ($deviceLines.Count -eq 0) {
    Write-Warning 'No authorized Android phone is connected. Connect USB, enable USB debugging, accept the prompt; the supervisor will restore forwarding automatically.'
  } elseif ($deviceLines | Where-Object { $_ -match '\s+unauthorized$' }) {
    Write-Warning 'Android phone is unauthorized. Unlock it and accept the USB debugging prompt; forwarding will resume automatically.'
  } else {
    Write-Host 'USB forwarding for API, web portals and public site is maintained automatically.'
  }
} else {
  Write-Warning "ADB was not found at $adb. Web services can still start; USB forwarding will resume after Android SDK platform-tools are available."
}
