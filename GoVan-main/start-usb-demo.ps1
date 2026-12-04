# The debug APK uses device loopback; set up both the API and email-link PWA.
$ErrorActionPreference = 'Stop'
$adb = Join-Path $env:LOCALAPPDATA 'Android\sdk\platform-tools\adb.exe'
$apk = Join-Path $PSScriptRoot 'build\app\outputs\flutter-apk\app-debug.apk'
if (!(Test-Path -LiteralPath $apk)) { throw 'Build the debug APK with API_BASE_URL=http://127.0.0.1:8000 first.' }
$devices = @(& $adb devices | Where-Object { $_ -match '^\S+\s+device$' })
if ($devices.Count -ne 1) { throw 'Connect one unlocked Android phone by USB and accept its USB debugging prompt.' }
foreach ($port in 8000, 5174) {
    $path = if ($port -eq 8000) { '/openapi.json' } else { '/' }
    $null = Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri "http://127.0.0.1:$port$path"
    & $adb reverse "tcp:$port" "tcp:$port"
    if ($LASTEXITCODE -ne 0) { throw "USB forwarding for port $port failed." }
}
& $adb install -r $apk
if ($LASTEXITCODE -ne 0) { throw 'Installation failed. Check the phone for an installation prompt.' }
& $adb shell am start -n com.govan.govan_user_app/.MainActivity
if ($LASTEXITCODE -ne 0) { throw 'GoVan did not start.' }
