@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0texture_tool_project"
title Oyun Doku Aracı - Kaldırma
rem Bu dosya install.bat'ın kurduklarını geri alır: projeye özel sanal ortamı
rem (texture_tool_project\.venv) ve Python'un önbellek klasörlerini (__pycache__) siler.
rem Proje dosyalarına, örneklere, ürettiğiniz çıktılara ve sistemdeki Python'a dokunmaz.

echo ============================================================
echo   Oyun Doku Aracı - Kaldırma
echo ============================================================
echo.
echo Silinecekler:
echo   - texture_tool_project\.venv   : install.bat ile kurulan paketler
echo   - __pycache__ klasörleri       : Python önbelleği
echo.
echo Dokunulmayacaklar: proje dosyaları, örnekler, ürettiğiniz haritalar,
echo sistemde kurulu Python ve onun paketleri.
echo.

if not exist ".venv" echo Not: Sanal ortam bulunamadı; yalnızca önbellek temizlenecek.
if not exist ".venv" echo.

choice /C EH /N /M "Devam edilsin mi? [E/H] "
if errorlevel 2 (
    echo İptal edildi; hiçbir şey silinmedi.
    echo.
    pause
    exit /b 0
)
echo.

if exist ".venv" rmdir /s /q ".venv"
if exist ".venv" (
    echo [HATA] Sanal ortam silinemedi. Araç açıksa kapatıp yeniden deneyin.
    echo.
    pause
    exit /b 1
)
for /d /r %%d in (__pycache__) do if exist "%%d" rmdir /s /q "%%d"

echo Kaldırma tamamlandı.
echo Yeniden kurmak için install.bat dosyasını çalıştırın.
echo Projeyi tamamen silmek için bu klasörü silmeniz yeterlidir.
echo.
pause
