@echo off
setlocal
set "GOVAN_DEMO_LAUNCHER=%~dp0START_GOVAN_DEMO.ps1"
if not exist "%GOVAN_DEMO_LAUNCHER%" (
  echo GoVan demo launcher was not found: "%GOVAN_DEMO_LAUNCHER%"
  pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%GOVAN_DEMO_LAUNCHER%" %*
set "GOVAN_EXIT=%ERRORLEVEL%"
if not "%GOVAN_EXIT%"=="0" (
  echo.
  echo GoVan demo startup did not complete. Read the actionable status above.
)
echo.
pause
exit /b %GOVAN_EXIT%
