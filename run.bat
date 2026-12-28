@echo off
title Real-Time Hand Gesture Virtual Mouse & Media Controller
echo ==============================================================================
echo   Launching Real-Time Hand Gesture Virtual Mouse & Media Controller
echo ==============================================================================
echo.
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not found in your system PATH.
    echo Please install Python and add it to PATH.
    pause
    exit /b 1
)

echo [*] Starting main application loop...
python main.py

if %errorlevel% neq 0 (
    echo.
    echo [!] Program exited with an error code: %errorlevel%
    echo If missing modules are reported, please run install.bat first.
    pause
)
