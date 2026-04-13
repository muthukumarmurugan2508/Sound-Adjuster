@echo off
title AI Volume Control - Setup
color 0A

echo ============================================================
echo   AI Hand Gesture Volume Control v2.0 - Auto Setup
echo ============================================================
echo.

:: Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found!
    echo         Download Python 3.8+ from https://python.org
    echo         Make sure to check "Add Python to PATH" during install.
    pause
    exit /b 1
)

echo [OK] Python found:
python --version
echo.

:: Create virtual environment
echo [1/5] Creating virtual environment...
if exist venv (
    echo       Removing old venv first...
    rmdir /s /q venv
)
python -m venv venv
if %errorlevel% neq 0 (
    echo [ERROR] Failed to create virtual environment.
    pause
    exit /b 1
)
echo [OK] Virtual environment created.
echo.

:: Activate
echo [2/5] Activating virtual environment...
call venv\Scripts\activate
echo [OK] Activated.
echo.

:: Upgrade pip
echo [3/5] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo [OK] pip upgraded.
echo.

:: Install dependencies
echo [4/5] Installing dependencies (this may take 2-3 minutes)...
echo       Note: mediapipe is pinned to 0.10.9 for stability.
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Dependency installation failed.
    echo         Check your internet connection and try again.
    pause
    exit /b 1
)
echo [OK] All packages installed.
echo.

:: Force correct mediapipe version (important!)
echo [5/5] Ensuring correct mediapipe version (0.10.9)...
pip install "mediapipe==0.10.9" --quiet
echo [OK] mediapipe 0.10.9 confirmed.
echo.

echo ============================================================
echo   Setup COMPLETE!  Run the app by double-clicking run.bat
echo ============================================================
echo.
pause
