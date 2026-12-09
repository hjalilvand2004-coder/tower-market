@echo off
rem ============================================================
rem Tower Market - Portable Server (Windows x64, no Python needed)
rem v1.12.1 - robust launcher: absolute paths + pre-flight checks
rem ============================================================
chcp 65001 >nul
title Tower Market - Portable Server
set "ROOT=%~dp0"
cd /d "%ROOT%"
if errorlevel 1 (
  echo [ERROR] Cannot enter folder: %ROOT%
  echo Move the extracted folder to a simple path like C:\TowerMarket and run again.
  pause
  exit /b 1
)
set AUTO_SEED_DEMO=true
set DATABASE_URL=sqlite:///./data/tower.db
set UPLOAD_DIR=data/uploads
if not exist "%ROOT%data" mkdir "%ROOT%data"
if "%PORT%"=="" set PORT=8076
echo ==================================================
echo   Tower Market - Portable Server  (v1.12)
echo   Folder: %ROOT%
echo   URL:  http://localhost:%PORT%
echo   Docs: http://localhost:%PORT%/api/docs
echo   Stop: close this window or press Ctrl+C
echo ==================================================

set "PYEXE=%ROOT%python\python.exe"
set "RUNNER=%ROOT%portable_server.py"
if exist "%PYEXE%" goto :embedded
goto :missing

:embedded
if not exist "%RUNNER%" goto :broken
echo [OK] Using embedded Python: %PYEXE%
start "" http://localhost:%PORT%/
"%PYEXE%" "%RUNNER%"
goto :end

:missing
echo [!] Embedded Python was NOT found: python\python.exe
echo     Most common reasons:
echo      1) The .bat was run INSIDE the zip archive - Windows cannot run it from there.
echo         Fix: Extract the WHOLE zip first, open the extracted folder, then run START-WINDOWS.bat.
echo      2) Antivirus quarantined python.exe - restore it and re-extract.
echo      3) Extraction was incomplete - re-extract all files.
echo     Trying system Python as a fallback...
where py >nul 2>nul
if %errorlevel%==0 goto :syspy
where python >nul 2>nul
if %errorlevel%==0 goto :syspy2
echo [x] No Python found on PATH either. Please re-extract the zip fully and try again.
goto :end

:broken
echo [!] portable_server.py is missing next to the .bat - extraction incomplete.
echo     Re-extract the whole zip and run START-WINDOWS.bat from the extracted folder.
goto :end

:syspy
echo [OK] Found system Python launcher (py)
py -3 "%RUNNER%"
goto :end

:syspy2
echo [OK] Found system Python (python)
python "%RUNNER%"
goto :end

:end
pause
