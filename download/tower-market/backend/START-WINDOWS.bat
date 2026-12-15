@echo off
rem ============================================================
rem Tower Market - Portable Server - Windows x64 - no Python needed
rem v1.17.0 launcher: goto flow, no parenthesized blocks
rem ============================================================
chcp 65001 >nul
title Tower Market - Portable Server
set "ROOT=%~dp0"
cd /d "%ROOT%"
if errorlevel 1 goto :cdbad
set AUTO_SEED_DEMO=true
set DATABASE_URL=sqlite:///./data/tower.db
set UPLOAD_DIR=data/uploads
if not exist "%ROOT%data" mkdir "%ROOT%data"
if "%PORT%"=="" set PORT=8074
echo ==================================================
echo   Tower Market - Portable Server  -  v1.17.0
echo   Folder: %ROOT%
echo   This server:  http://localhost:%PORT%
echo   Clients URL:  http://188.212.96.235:%PORT%   (server IP + port)
echo   Docs: http://localhost:%PORT%/api/docs
echo   Stop: close this window or press Ctrl+C
echo ==================================================
netstat -ano | findstr /C:":%PORT% " | findstr /I "LISTENING" >nul
if not errorlevel 1 goto :portbusy
goto :portok
:portbusy
echo [!] WARNING: port %PORT% looks busy. An older Tower Market server may still be running.
echo     Close that other window first, or run with another port, for example:
echo       set PORT=8077
echo     Trying to start anyway...
:portok
set "PYEXE=%ROOT%python\python.exe"
set "RUNNER=%ROOT%portable_server.py"
if exist "%PYEXE%" goto :embedded
goto :missing
:embedded
if not exist "%RUNNER%" goto :broken
echo [OK] Using embedded Python: %PYEXE%
start "" http://localhost:%PORT%/
"%PYEXE%" "%RUNNER%"
echo [i] Server exited with code %errorlevel%
if %errorlevel%==0 goto :end
echo [!] Read the message above. Common fixes:
echo     - close other Tower Market windows and run again
echo     - re-extract the whole zip to a simple path like C:\TowerMarket
goto :end
:missing
echo [!] Embedded Python was NOT found: python\python.exe
echo     Most common reasons:
echo      1 - the bat was run INSIDE the zip archive. Extract the WHOLE zip first,
echo          open the extracted folder, then run START-WINDOWS.bat from there.
echo      2 - antivirus quarantined python.exe. Restore it and re-extract.
echo      3 - extraction incomplete. Re-extract all files.
echo     Trying system Python as a fallback...
where py >nul 2>nul
if not errorlevel 1 goto :syspy
where python >nul 2>nul
if not errorlevel 1 goto :syspy2
echo [x] No Python found on PATH either. Re-extract the zip fully and try again.
goto :end
:broken
echo [!] portable_server.py is missing next to the bat - extraction incomplete.
echo     Re-extract the whole zip and run START-WINDOWS.bat from the extracted folder.
goto :end
:syspy
echo [OK] Found system Python launcher - py
start "" http://localhost:%PORT%/
py -3 "%RUNNER%"
goto :end
:syspy2
echo [OK] Found system Python - python
start "" http://localhost:%PORT%/
python "%RUNNER%"
goto :end
:cdbad
echo [ERROR] Cannot enter the bat folder: %ROOT%
echo Move the extracted folder to a simple path like C:\TowerMarket and run again.
pause
exit /b 1
:end
pause
