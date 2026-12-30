@echo off
setlocal
cd /d "%~dp0"
echo CampusCalc - Step 1. Start the local app
echo.
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 goto usepy
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if not errorlevel 1 goto usepython
echo Python 3.9 or later was not found. Install Python 3.12 from python.org
echo and run Start_Windows.bat again. If needed, share this message for help.
pause
exit /b 1

:usepy
py -3 start_local.py
goto finish

:usepython
python start_local.py

:finish
if errorlevel 1 (
  echo.
  echo Setup stopped. Take a screenshot of the error above for help.
  pause
  exit /b 1
)
endlocal
