@echo off
title Sorting Algorithm Game Lab
color 0B
echo.
echo  ============================================================
echo    Sorting Algorithm Game Lab - Starting Server...
echo  ============================================================
echo.
echo  [1/2] Starting FastAPI backend on http://localhost:8000
echo  [2/2] Open frontend at: http://localhost:8000
echo.
echo  Press CTRL+C to stop the server.
echo.

cd /d "%~dp0backend"
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

pause
