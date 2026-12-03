@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [LedgerLens] Creating virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto :error
)

".venv\Scripts\python.exe" -c "import flask, pdfplumber, dateutil, pydantic" >nul 2>&1
if errorlevel 1 (
    echo [LedgerLens] Installing required packages...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :error
)

echo [LedgerLens] Starting local server at http://127.0.0.1:5000
".venv\Scripts\python.exe" app.py
goto :eof

:error
echo.
echo [LedgerLens] Setup failed. Check that Python 3.11+ is installed and internet is available for first-time package installation.
pause
exit /b 1
