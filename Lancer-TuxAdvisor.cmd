@echo off
setlocal
title TuxAdvisor 0.2.0
pushd "%~dp0" || exit /b 1
if not exist "tuxadvisor\__main__.py" goto zip
echo Inventaire en cours...
py -3 -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto direct
echo Python 3.10+ requis - https://www.python.org/downloads/windows/
goto fail
:zip
echo Extraire tout le ZIP avant de lancer TuxAdvisor.
goto fail
:launcher
py -3 -B -m tuxadvisor %*
goto result
:direct
python -B -m tuxadvisor %*
:result
if errorlevel 1 goto fail
pause
popd
exit /b 0
:fail
pause
popd
exit /b 1
