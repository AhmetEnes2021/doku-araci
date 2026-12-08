@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
set "PYTHONUTF8=1"
title Oyun Doku Aracı
rem Bu dosya sekmeli arayüzü açar. Arayüz kapanana kadar bu pencere açık kalır.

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

echo Oyun Doku Aracı açılıyor...
"%PY%" -m texture_tool.gui
if errorlevel 1 (
    echo.
    echo Arayüz bir hata ile kapandı; ayrıntı yukarıda.
    pause
)
