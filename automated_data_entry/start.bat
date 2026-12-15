@echo off
setlocal
cd /d "%~dp0"

REM Check if existing venv works on this machine
set "NEED_SETUP=0"
if not exist "venv\Scripts\python.exe" (
    set "NEED_SETUP=1"
) else (
    .\venv\Scripts\python.exe -c "import fastapi, uvicorn, gspread, gradio_client" >nul 2>&1
    if errorlevel 1 set "NEED_SETUP=1"
)

if "%NEED_SETUP%"=="1" (
    echo Setting up Python environment for this machine...
    where python >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python is not installed or not in PATH.
        echo Please install Python 3.10+ from https://www.python.org/downloads/ and check "Add Python to PATH".
        pause
        exit /b 1
    )
    if exist "venv" rmdir /s /q "venv"
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
    .\venv\Scripts\python.exe -m pip install --upgrade pip
    .\venv\Scripts\python.exe -m pip install -r requirements
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies.
        pause
        exit /b 1
    )
)

echo Starting Automated Data Entry App at http://127.0.0.1:8000 ...
echo Press Ctrl+C to stop.
start "" "http://127.0.0.1:8000"
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
