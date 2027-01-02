@echo off
title Install - Hand Gesture Virtual Mouse
cd /d "%~dp0"
echo Installing the packages for the Hand Gesture Virtual Mouse...
echo.
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found.
    echo Install Python from https://www.python.org/ and tick "Add Python to PATH".
    pause
    exit /b 1
)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Some packages could not be installed. Check your internet connection and try again.
    pause
    exit /b 1
)
echo.
echo Done. Now start the program with run.bat
pause
