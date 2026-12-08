@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
set "PYTHONUTF8=1"
title Game Texture Tool - Tests
rem This file runs the tests and the OpenCV comparison.

rem --- Use the virtual environment if it exists, otherwise the system Python
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import numpy, PIL" >nul 2>&1
if errorlevel 1 (
    echo The required packages were not found. Run install.bat first.
    echo.
    pause
    exit /b 1
)

echo ============================================================
echo   Tests: test_operations.py
echo ============================================================
"%PY%" test_operations.py
echo.
echo ============================================================
echo   Verification against OpenCV: verify_opencv.py
echo ============================================================
"%PY%" verify_opencv.py
echo.
pause
