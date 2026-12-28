@echo off
setlocal
set "TRACE_ROOT=%~dp0.."
if exist "%TRACE_ROOT%\backend\.venv\Scripts\python.exe" (
  "%TRACE_ROOT%\backend\.venv\Scripts\python.exe" "%~dp0environment.py" %*
  exit /b
)
set "TRACE_PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%TRACE_PYTHON%" goto run
py -3.12 --version >nul 2>&1
if not errorlevel 1 (
  py -3.12 "%~dp0environment.py" %*
  exit /b
)
if /i not "%~1"=="setup" (
  echo Python 3.12 is missing. Run setup.bat first.
  exit /b 1
)
winget install --id Python.Python.3.12 --exact --source winget --scope user --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
if errorlevel 1 exit /b 1
if not exist "%TRACE_PYTHON%" (
  echo Python installation is not discoverable. Open a new terminal and rerun setup.bat.
  exit /b 1
)
:run
"%TRACE_PYTHON%" "%~dp0environment.py" %*
exit /b
