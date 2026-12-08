@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0doku_araci_projesi"
set "PYTHONUTF8=1"
title Oyun Doku Aracı - Testler
rem Bu dosya testleri ve OpenCV karşılaştırmasını çalıştırır.

rem --- Sanal ortam varsa onu, yoksa sistemdeki Python'u kullan
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import numpy, PIL" >nul 2>&1
if errorlevel 1 (
    echo Gerekli paketler bulunamadı. Önce kurulum.bat dosyasını çalıştırın.
    echo.
    pause
    exit /b 1
)

echo ============================================================
echo   Testler: test_islemler.py
echo ============================================================
"%PY%" test_islemler.py
echo.
echo ============================================================
echo   OpenCV ile doğrulama: dogrulama_opencv.py
echo ============================================================
"%PY%" dogrulama_opencv.py
echo.
pause
