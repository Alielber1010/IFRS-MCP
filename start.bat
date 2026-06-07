@echo off
echo Starting ERP LLM System...
echo.

REM Set PYTHONPATH so Python can locate the app module
set PYTHONPATH=.

REM Check if database exists and initialize ERP data
if not exist erp_data.db (
    echo Database not found. Initializing ERP data...
    .venv\Scripts\python database/init_db.py
    echo.
)

REM Initialize IFRS sample data (idempotent — safe to run every time)
echo Checking IFRS data...
.venv\Scripts\python database/init_ifrs_db.py
echo.

REM Kill anything already on port 8000
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING" 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)

REM Start the application
echo Starting server on http://localhost:8000
echo Press Ctrl+C to stop
echo.
.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
