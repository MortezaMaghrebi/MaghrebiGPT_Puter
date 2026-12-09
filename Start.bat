@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [setup] Creating Python virtual environment...
    python -m venv .venv 2>nul || py -3 -m venv .venv
)

if not exist ".venv\Scripts\python.exe" (
    echo Python 3 was not found. Install Python 3.10+ and run this file again.
    pause
    exit /b 1
)

if not exist ".venv\Lib\site-packages\fastapi" (
    echo [setup] Installing backend dependencies...
    ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
)

if not exist "frontend\dist\index.html" (
    echo [setup] Building the frontend...
    pushd frontend
    call npm install
    call npm run build
    popd
)

echo.
echo MaghrebiGPT is starting on http://127.0.0.1:8766
start "" /b cmd /c "timeout /t 3 >nul && start http://127.0.0.1:8766"

pushd backend
"..\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8766
popd

pause
