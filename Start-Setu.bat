@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Setu - Sanskrit Input Assistant
echo ==================================================
echo   Setu - Sanskrit Input Assistant
echo   Minimise this window to keep it running;
echo   closing this window quits the program.
echo ==================================================
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] "python" was not found on PATH.
    echo Install Python and tick "Add Python to PATH".
    pause
    exit /b 1
)
python main.py
echo.
echo The program has exited.
echo Docs: README.md (bilingual)
pause
