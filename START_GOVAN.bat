@echo off
setlocal
set "GOVAN_LAUNCHER=%~dp0START_GOVAN.ps1"
if not exist "%GOVAN_LAUNCHER%" (
  echo GoVan launcher script was not found: "%GOVAN_LAUNCHER%"
  pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%GOVAN_LAUNCHER%" %*
set "GOVAN_EXIT=%ERRORLEVEL%"
if not "%GOVAN_EXIT%"=="0" (
  echo.
  echo GoVan startup did not complete. Read the actionable status above.
)
echo.
pause
exit /b %GOVAN_EXIT%
