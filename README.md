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
`python el_maskesi.py` ile çalışır.
1. Elin yeşil kutuda **değilken** `b` tuşuna bas: kutunun boş hali arka plan olarak kaydedilir.
2. Elini kutuya koy. "Ayarlar" penceresindeki slider'larla (Renk, Doygunluk, Parlaklık min/max) maskede sadece el beyaz kalana kadar oynat. Pencerenin altındaki panel hangi sorunda hangi slider'ın oynatılacağını gösterir.
3. `q` veya `ESC` ile çık. Son ayarlar konsola yazılır.

İşlem sırası: ayna çevirme, ROI kesme, Gaussian bulanıklaştırma, BGR'den HSV'ye dönüşüm, eşikleme (`inRange`), arka plan çıkarma (`absdiff` + eşik, ten maskesiyle `bitwise_and`), morfolojik açma ve kapama.

Neden arka plan çıkarma: kahverengi kapı ya da ahşap dolap gibi eşyalar ten rengiyle aynı renk aralığındadır, sadece renge bakınca el sanılırlar. Bu eşyalar hareket etmediği için kayıtlı boş kutudan farkları sıfıra yakındır ve elenirler. Kamera veya arka plan değişirse `b` ile yeniden kaydedilmelidir.

## 2. gün: Jest tanıma
`python jest.py` ile test modu açılır (önce elin kutuda değilken `b`'ye bas). Ekranda yeşil kontur, mavi convex hull, kırmızı noktalarla parmak araları, parmak sayısı ve jest adı görünür. Maske, `el_maskesi.py`'deki `maske_uret` fonksiyonuyla üretilir.

İşlem sırası:
1. `findContours` ile maskedeki en büyük kontur bulunur. Alanı maskenin %5'inden küçükse "el yok" sayılır.
2. `convexHull` ile elin dışbükey zarfı, `convexityDefects` ile zarf ile kontur arasındaki girintiler (parmak araları) hesaplanır.
3. Açısı 90°'den küçük (kosinüs teoremi) ve derinliği el yüksekliğinin %15'inden büyük olan girintiler sayılır. Parmak sayısı = girinti sayısı + 1.
4. Hiç girinti yoksa doluluk oranına (kontur alanı / hull alanı) bakılır: 0,9'dan büyükse yumruk (0), değilse tek parmak (1).
5. Titremeyi azaltmak için son 7 karede en sık görülen jest kullanılır (`deque` + `Counter`).
