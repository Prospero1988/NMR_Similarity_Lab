@echo off
setlocal
pushd "%~dp0"
if errorlevel 1 exit /b 1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File ".\tools\bootstrap.ps1" -InstallLocalPython %*
if errorlevel 1 (
  echo.
  echo Nie mozna uruchomic NMR Similarity Lab. Szczegoly powyzej.
  pause
  popd
  exit /b 1
)
popd
endlocal
