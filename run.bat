@echo off
title AI Volume Control
color 0A

echo ============================================================
echo   AI Hand Gesture Volume Control v2.0
echo ============================================================
echo.
echo   Controls:
echo     Pinch thumb + index finger  =  Adjust volume
echo     M key                       =  Mute / Unmute
echo     L key                       =  Lock gesture
echo     ESC or Q                    =  Quit
echo.
echo ============================================================
echo.

:: Activate virtual environment if present
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate
) else (
    echo [INFO] No virtual environment found - using system Python.
)

:: Run
python volume_control.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] App exited with error. Check output above.
    echo         If you see ModuleNotFoundError, run setup.bat first.
    pause
)
