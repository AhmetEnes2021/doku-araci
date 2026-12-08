@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0doku_araci_projesi"
set "PYTHONUTF8=1"
title Oyun Doku Aracı - Kurulum
rem Bu dosya projeye özel bir sanal ortam (doku_araci_projesi\.venv) kurar ve
rem gerekli paketleri yükler. Sistemdeki Python paketlerine dokunmaz.

echo ============================================================
echo   Oyun Doku Aracı - Kurulum
echo ============================================================
echo.

rem --- Python'u bul: önce "python", yoksa Windows'un "py" başlatıcısı
set "PY="
python --version >nul 2>&1 && set "PY=python"
if not defined PY py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (
    echo [HATA] Python bulunamadı.
    echo        https://www.python.org/downloads/ adresinden Python 3.9 veya üzerini kurun.
    echo        Kurulum penceresinde "Add python.exe to PATH" kutusunu işaretleyin,
    echo        sonra bu dosyayı yeniden çalıştırın.
    echo.
    pause
    exit /b 1
)
for /f "delims=" %%v in ('%PY% --version') do echo Bulunan: %%v
echo.

echo [1/3] Sanal ortam hazırlanıyor: doku_araci_projesi\.venv
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
if not exist ".venv\Scripts\python.exe" (
    echo [HATA] Sanal ortam oluşturulamadı.
    echo.
    pause
    exit /b 1
)
echo.

echo [2/3] Paketler kuruluyor: numpy, pillow, pygame-ce
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo [HATA] Paketler kurulamadı. İnternet bağlantınızı kontrol edip yeniden deneyin.
    echo.
    pause
    exit /b 1
)
echo.

echo [3/3] İsteğe bağlı: OpenCV
echo       Yalnızca "OpenCV Doğrulama" karşılaştırması için gerekir; araç onsuz da çalışır.
choice /C EH /N /M "      opencv-python da kurulsun mu? [E/H] "
if errorlevel 2 (
    echo       Atlandı.
) else (
    ".venv\Scripts\python.exe" -m pip install opencv-python
)
echo.

".venv\Scripts\python.exe" -c "import numpy, PIL, pygame, tkinter" >nul 2>&1
if errorlevel 1 (
    echo [UYARI] Kurulum bitti ama bazı modüller içe aktarılamadı.
    echo         testler.bat ile ayrıntıyı görebilirsiniz.
) else (
    echo Kurulum tamamlandı. Aracı açmak için calistir.bat dosyasına çift tıklayın.
)
echo.
pause
