[CmdletBinding()]
param([string]$Serial, [switch]$StopOnly)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$supervisor = Join-Path $root 'backend\scripts\mobile_dev_server.py'
$site = Join-Path $root 'GOVAN-WEBSITE'
$ports = @(8000, 5173, 5174, 5175, 5500)

function Get-CommandLine([int]$ProcessId) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue
  if ($p) { return [string]$p.CommandLine }
  return ''
}

$supervisors = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object {
  $_.CommandLine -and $_.CommandLine.Contains($supervisor) -and
  $_.CommandLine -notmatch ' --backend(?:\s|$)'
})
$listenerIds = @()
foreach ($port in $ports) {
  $owners = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique)
  foreach ($owner in $owners) {
    $command = Get-CommandLine ([int]$owner)
    $recognized = switch ($port) {
      8000 { $command.Contains($supervisor) -and $command -match ' --backend(?:\s|$)' }
      5173 { $command.Contains('node_modules/vite/bin/vite.js') -and $command -match '(?:^|\s)--port\s+5173(?:\s|$)' }
      5174 { $command.Contains('node_modules/vite/bin/vite.js') -and $command -match '(?:^|\s)--port\s+5174(?:\s|$)' }
      5175 { $command.Contains('node_modules/vite/bin/vite.js') -and $command -match '(?:^|\s)--port\s+5175(?:\s|$)' }
      5500 { $command -match ' -m http\.server 5500(?:\s|$)' -and $command.Contains($site) }
    }
    if (!$recognized) {
      throw "Port $port is owned by an unrecognized process (PID $owner). Nothing was stopped. Close or identify that application, then retry."
    }
    $listenerIds += [int]$owner
  }
}

$demoDb = Join-Path $env:LOCALAPPDATA 'GoVan\demo-database\govan-demo.sqlite'
if (!$StopOnly -and $supervisors.Count -gt 0 -and
    @($supervisors | Where-Object { $_.CommandLine.Contains($demoDb) }).Count -eq $supervisors.Count) {
  $starter = Join-Path $root 'START_GOVAN.ps1'
  if ($Serial) { & $starter -Demo -Serial $Serial } else { & $starter -Demo }
  return
}
$stopIds = @($supervisors | Select-Object -ExpandProperty ProcessId) + $listenerIds
$stopIds = @($stopIds | Sort-Object -Unique)
foreach ($id in @($supervisors | Select-Object -ExpandProperty ProcessId)) {
  Stop-Process -Id ([int]$id) -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 2
foreach ($id in $listenerIds) {
  if (Get-Process -Id $id -ErrorAction SilentlyContinue) {
    Stop-Process -Id $id -Force -ErrorAction Stop
  }
}
$deadline = (Get-Date).AddSeconds(12)
do {
  $busy = @($ports | Where-Object { Get-NetTCPConnection -LocalPort $_ -State Listen -ErrorAction SilentlyContinue })
  if ($busy.Count -eq 0) { break }
  Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $deadline)
if ($busy.Count -gt 0) { throw 'A GoVan port is still listening after stop; inspect it before starting a different database.' }
if ($StopOnly) {
  Write-Host 'Recognized GoVan services stopped. No database was changed.'
  return
}

$starter = Join-Path $root 'START_GOVAN.ps1'
if ($Serial) { & $starter -Demo -Serial $Serial } else { & $starter -Demo }
