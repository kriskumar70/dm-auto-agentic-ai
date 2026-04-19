@echo off
setlocal
cd /d "%~dp0"

echo.
echo ========================================================================
echo  Operations Agentic AI - Windows launcher
echo ========================================================================
echo.

where python >/dev/null 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python was not found on PATH.
    echo Install Python 3.9+ from https://www.python.org/downloads/ and re-run.
    pause
    exit /b 1
)

echo [1/2] Running demo (main.py)...
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] main.py exited with an error.
    pause
    exit /b 1
)

echo.
echo [2/2] Opening dashboard and diagrams in your default browser...
start "" "dashboard.html"
start "" "diagrams.html"

echo.
echo Done. Close this window when finished.
pause
endlocal
