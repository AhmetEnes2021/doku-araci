# El Jestleriyle Oyun Kontrolü

Dijital Görüntü Çözümleme dersi final projesi. Kameradan el jestlerini tanıyıp basit bir oyundaki karakteri kontrol eder.

## Kurulum
```
pip install -r requirements.txt
```

## Durum
- [x] 1. gün: Kamera ve ten rengi segmentasyonu (`el_maskesi.py`)
- [ ] 2. gün: Kontur ve parmak sayma, jest tanıma
- [ ] 3. gün: pygame oyunu ve jestle kontrol

## 1. gün: El maskesi
`python el_maskesi.py` ile çalışır. Yeşil kutuya elini koy, "Ayarlar" penceresindeki HSV slider'larıyla maskede sadece el beyaz kalana kadar oynat.

İşlem sırası: ayna çevirme, ROI kesme, Gaussian bulanıklaştırma, BGR'den HSV'ye dönüşüm, eşikleme (`inRange`), morfolojik açma ve kapama.
