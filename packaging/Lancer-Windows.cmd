@echo off
setlocal
set "TUXADVISOR_PORTABLE_ROOT=%~dp0"
if not exist "%~dp0Windows-x64\TuxAdvisor.exe" (
  echo Executable absent / Missing executable.
  pause
  exit /b 1
)
"%~dp0Windows-x64\TuxAdvisor.exe" %*
if errorlevel 1 (
  echo Echec de lancement / Launch failed. Voir / See README-Portable.md.
  pause
  exit /b 1
)
