@echo off
title Installing Real-Time Hand Gesture Controller Dependencies
echo ==============================================================================
echo   Installing Dependencies for Hand Gesture Virtual Mouse & Media Controller
echo ==============================================================================
echo.
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not found in your system PATH.
    echo Please install Python 3.9+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [*] Upgrading pip...
python -m pip install --upgrade pip

echo [*] Installing required packages (opencv-python, mediapipe, pyautogui, numpy)...
pip install -r requirements.txt

echo.
if %errorlevel% equ 0 (
    echo ==============================================================================
    echo [SUCCESS] All dependencies installed successfully!
    echo You can now launch the application by running run.bat or "python main.py"
    echo ==============================================================================
) else (
    echo [!] Some packages failed to install. Please check your internet connection and Python version.
)
pause
