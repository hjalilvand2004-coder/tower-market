@echo off
rem Tower Market - Portable Server (Windows x64, no Python installation needed)
chcp 65001 >nul
title Tower Market - Portable Server
cd /d "%~dp0"
set AUTO_SEED_DEMO=true
set DATABASE_URL=sqlite:///./data/tower.db
set UPLOAD_DIR=data/uploads
if not exist data mkdir data
if "%PORT%"=="" set PORT=8076
echo ==================================================
echo   Tower Market - Portable Server
echo   URL:  http://localhost:%PORT%
echo   Docs: http://localhost:%PORT%/api/docs
echo   Stop: close this window or press Ctrl+C
echo ==================================================
start "" http://localhost:%PORT%/
python\python.exe portable_server.py
pause
