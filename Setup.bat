@echo off
setlocal
cd /d "%~dp0"

echo [1/3] Virtual environment
if not exist ".venv\Scripts\python.exe" python -m venv .venv 2>nul || py -3 -m venv .venv

echo [2/3] Backend dependencies
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt

echo [3/3] Frontend build
pushd frontend
call npm install
call npm run build
popd

echo.
echo Setup finished. Run Start.bat to launch the app.
pause
