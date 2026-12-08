@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
set "PYTHONUTF8=1"
title Game Texture Tool
rem This file opens the tabbed interface. This window stays open until the
rem interface is closed.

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

echo Opening the Game Texture Tool...
"%PY%" -m texture_tool.gui
if errorlevel 1 (
    echo.
    echo The interface closed with an error; the details are above.
    pause
)
