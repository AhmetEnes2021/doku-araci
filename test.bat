@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
set "PYTHONUTF8=1"
title Oyun Doku Aracı - Testler
rem Bu dosya testleri ve OpenCV karşılaştırmasını çalıştırır.

rem --- Sanal ortam varsa onu, yoksa sistemdeki Python'u kullan
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import numpy, PIL" >nul 2>&1
if errorlevel 1 (
    echo Gerekli paketler bulunamadı. Önce install.bat dosyasını çalıştırın.
    echo.
    pause
    exit /b 1
)

echo ============================================================
echo   Testler: test_operations.py
echo ============================================================
"%PY%" test_operations.py
echo.
echo ============================================================
echo   OpenCV ile doğrulama: verify_opencv.py
echo ============================================================
"%PY%" verify_opencv.py
echo.
pause
