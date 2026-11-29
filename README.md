# El Jestleriyle Oyun Kontrolü

Dijital Görüntü Çözümleme dersi final projesi. Kameradan el jestlerini tanıyıp basit bir oyundaki karakteri kontrol eder.

## Kurulum
```
pip install -r requirements.txt
```

## Durum
- [x] 1. gün: Kamera ve ten rengi segmentasyonu (`el_maskesi.py`)
- [x] 2. gün: Kontur ve parmak sayma, jest tanıma (`jest.py`)
- [ ] 3. gün: pygame oyunu ve jestle kontrol

## Jest tablosu
| Parmak sayısı | Jest | Oyundaki karşılığı |
|---|---|---|
| 0 (yumruk) | DUR | Sabit kal |
| 1 | SOL | Sola git |
| 2 | SAG | Sağa git |
| 5 (açık el) | ZIPLA | Zıpla |
| El yok / 3 / 4 | YOK | Komut yok |

## 1. gün: El maskesi
`python el_maskesi.py` ile çalışır. Yeşil kutuya elini koy, "Ayarlar" penceresindeki HSV slider'larıyla maskede sadece el beyaz kalana kadar oynat.

İşlem sırası: ayna çevirme, ROI kesme, Gaussian bulanıklaştırma, BGR'den HSV'ye dönüşüm, eşikleme (`inRange`), morfolojik açma ve kapama.

## 2. gün: Jest tanıma
`python jest.py` ile test modu açılır. Ekranda yeşil kontur, mavi convex hull, kırmızı noktalarla parmak araları, parmak sayısı ve jest adı görünür. Maske, `el_maskesi.py`'deki `maske_uret` fonksiyonuyla üretilir.

İşlem sırası:
1. `findContours` ile maskedeki en büyük kontur bulunur. Alanı maskenin %5'inden küçükse "el yok" sayılır.
2. `convexHull` ile elin dışbükey zarfı, `convexityDefects` ile zarf ile kontur arasındaki girintiler (parmak araları) hesaplanır.
3. Açısı 90°'den küçük (kosinüs teoremi) ve derinliği el yüksekliğinin %15'inden büyük olan girintiler sayılır. Parmak sayısı = girinti sayısı + 1.
4. Hiç girinti yoksa doluluk oranına (kontur alanı / hull alanı) bakılır: 0,9'dan büyükse yumruk (0), değilse tek parmak (1).
5. Titremeyi azaltmak için son 7 karede en sık görülen jest kullanılır (`deque` + `Counter`).
