@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
set "PYTHONUTF8=1"
title Game Texture Tool - Install
rem This file creates a virtual environment for this project only
rem (texture_tool_project\.venv) and installs the required packages into it.
rem It does not touch the Python packages of the system.

echo ============================================================
echo   Game Texture Tool - Install
echo ============================================================
echo.

rem --- Find Python: first "python", otherwise the Windows "py" launcher
set "PY="
python --version >nul 2>&1 && set "PY=python"
if not defined PY py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    echo [ERROR] Python was not found.
    echo         Install Python 3.9 or newer from https://www.python.org/downloads/
    echo         In the installer, tick the "Add python.exe to PATH" box,
    echo         then run this file again.
    echo.
    pause
    exit /b 1
)
for /f "delims=" %%v in ('%PY% --version') do echo Found: %%v
echo.

echo [1/3] Preparing the virtual environment: texture_tool_project\.venv
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] The virtual environment could not be created.
    echo.
    pause
    exit /b 1
)
echo.

echo [2/3] Installing packages: numpy, pillow, pygame-ce
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] The packages could not be installed. Check your internet connection and try again.
    echo.
    pause
    exit /b 1
)
echo.

echo [3/3] Optional: OpenCV
echo       Needed only for the "OpenCV Verification" comparison; the tool works without it.
choice /C YN /N /M "      Install opencv-python too? [Y/N] "
if errorlevel 2 (
    echo       Skipped.
) else (
    ".venv\Scripts\python.exe" -m pip install opencv-python
)
echo.

".venv\Scripts\python.exe" -c "import numpy, PIL, pygame, tkinter" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] The installation finished but some modules could not be imported.
    echo           Run test.bat to see the details.
) else (
    echo Installation complete. Double-click run.bat to open the tool.
)
echo.
pause
