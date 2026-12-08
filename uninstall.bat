@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
title Game Texture Tool - Uninstall
rem This file undoes what install.bat did: it deletes the virtual environment
rem of this project (texture_tool_project\.venv) and the Python cache folders
rem (__pycache__). It does not touch the project files, the examples, the
rem outputs you generated or the Python installed on the system.

echo ============================================================
echo   Game Texture Tool - Uninstall
echo ============================================================
echo.
echo Will be deleted:
echo   - texture_tool_project\.venv   : packages installed by install.bat
echo   - __pycache__ folders          : Python cache
echo.
echo Will not be touched: project files, examples, the maps you generated,
echo the Python installed on the system and its packages.
echo.

if not exist ".venv" echo Note: no virtual environment was found; only the cache will be cleaned.
if not exist ".venv" echo.

choice /C YN /N /M "Continue? [Y/N] "
if errorlevel 2 (
    echo Cancelled; nothing was deleted.
    echo.
    pause
    exit /b 0
)
echo.

if exist ".venv" rmdir /s /q ".venv"
if exist ".venv" (
    echo [ERROR] The virtual environment could not be deleted. If the tool is open, close it and try again.
    echo.
    pause
    exit /b 1
)
for /d /r %%d in (__pycache__) do if exist "%%d" rmdir /s /q "%%d"

echo Uninstall complete.
echo To install again, run install.bat.
echo To remove the project completely, just delete this folder.
echo.
pause
