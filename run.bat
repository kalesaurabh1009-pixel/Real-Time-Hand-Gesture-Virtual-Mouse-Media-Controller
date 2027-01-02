@echo off
title Hand Gesture Virtual Mouse
cd /d "%~dp0"
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found.
    echo Install Python from https://www.python.org/ and tick "Add Python to PATH".
    pause
    exit /b 1
)
python main.py
if errorlevel 1 (
    echo.
    echo The program stopped with an error. If it says "No module named ...", run install.bat first.
    pause
)
