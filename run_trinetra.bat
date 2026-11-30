@echo off
echo =========================================================================
echo   TRINETRA -- AI-Powered Criminal Network Intelligence Platform
echo   Karnataka Police FIR Compliant Decision-Support System
echo =========================================================================
echo.

set PYTHON_CMD=py -3.14
%PYTHON_CMD% --version >nul 2>nul
if %errorlevel% neq 0 (
    set PYTHON_CMD=python
)

cd /d "%~dp0backend"
echo [1/2] Seeding database and knowledge graph...
%PYTHON_CMD% -c "from app.main import startup_event; startup_event(); print('Database & Graph seeded successfully!')"

echo.
echo [2/2] Launching TRINETRA FastAPI Server on http://localhost:8000 ...
echo Press Ctrl+C to stop the platform.
echo.

%PYTHON_CMD% -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
pause
