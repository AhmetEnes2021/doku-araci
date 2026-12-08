# Oyun Doku Aracı: kod klasörü

Bu klasör aracın kodunu, testlerini ve örnek dokuyu içerir. Projenin ne yaptığı, kurulum, tüm parametreler, işlem hattı ve Unity'de kullanım [kök README](../README.md) dosyasında anlatılır.

Windows'ta en kolay yol, depo kökündeki `kurulum.bat` (bir kez) ve `calistir.bat` dosyalarına çift tıklamaktır. Komut satırından kullanmak için komutlar bu klasörün içinden çalıştırılır:

```bash
pip install -r requirements.txt

python -m doku_araci.arayuz                           # sekmeli arayüz
python -m doku_araci ornekler/tas.png --tile --ao     # komut satırından harita üretme
python -m doku_araci ornekler/tas.png --onizle        # pygame ışık önizlemesi
python test_islemler.py                               # testler
python dogrulama_opencv.py                            # OpenCV ile karşılaştırma (opencv-python gerekir)
```

| Yol | İçerik |
|---|---|
| `doku_araci/islemler.py` | Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian, yüksek geçiren filtre, Sobel |
| `doku_araci/haritalar.py` | Height map, normal map, ambient occlusion |
| `doku_araci/onizleme.py` | Lambert aydınlatma hesapları ve pygame önizleme penceresi |
| `doku_araci/arayuz.py` | Sekmeli masaüstü arayüzü (tkinter) |
| `doku_araci/__main__.py` | Komut satırı arayüzü |
| `test_islemler.py` | Testler |
| `dogrulama_opencv.py` | OpenCV ile doğruluk ve hız karşılaştırması |
| `ornekler/` | Sentetik taş dokusu, üretici betik ve örnek çıktılar |
