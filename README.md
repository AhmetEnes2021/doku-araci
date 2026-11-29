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
| El hareketi | Jest | Oyundaki karşılığı |
|---|---|---|
| Yumruk (0 parmak) | DUR | Sabit kal |
| Tek parmak (başparmak veya işaret) **sola** doğru | SOL | Sola git |
| Tek parmak (başparmak veya işaret) **sağa** doğru | SAG | Sağa git |
| Açık el (5 parmak) | ZIPLA | Zıpla |
| El yok, yukarı bakan parmak(lar), 3 veya 4 parmak | YOK | Komut yok |

Sağ/sol, kullanıcının kendi sağı/soludur (kamera görüntüsü aynalanır).

## 1. gün: El maskesi
`python el_maskesi.py` ile çalışır.
1. Elin yeşil kutuda **değilken** `b` tuşuna bas: kutunun boş hali arka plan olarak kaydedilir.
2. Elini kutuya koy. "Ayarlar" penceresindeki slider'larla (Renk, Doygunluk, Parlaklık min/max) maskede sadece el beyaz kalana kadar oynat. Pencerenin altındaki panel hangi sorunda hangi slider'ın oynatılacağını gösterir.
3. `q` veya `ESC` ile çık. Son ayarlar konsola yazılır.

İşlem sırası: ayna çevirme, ROI kesme, Gaussian bulanıklaştırma, BGR'den HSV'ye dönüşüm, eşikleme (`inRange`), arka plan çıkarma (`absdiff` + eşik, ten maskesiyle `bitwise_and`), morfolojik açma ve kapama.

Neden arka plan çıkarma: kahverengi kapı ya da ahşap dolap gibi eşyalar ten rengiyle aynı renk aralığındadır, sadece renge bakınca el sanılırlar. Bu eşyalar hareket etmediği için kayıtlı boş kutudan farkları sıfıra yakındır ve elenirler. Kamera veya arka plan değişirse `b` ile yeniden kaydedilmelidir.

## 2. gün: Jest tanıma
`python jest.py` ile test modu açılır (önce elin kutuda değilken `b`'ye bas). Ekranda yeşil kontur, mavi convex hull, kırmızı noktalarla parmak araları, sarı okla parmağın yönü, parmak sayısı ve jest adı görünür. Maske, `el_maskesi.py`'deki `maske_uret` fonksiyonuyla üretilir.

İşlem sırası:
1. `findContours` ile maskedeki en büyük kontur bulunur. Alanı maskenin %5'inden küçükse "el yok" sayılır.
2. `convexHull` ile elin dışbükey zarfı, `convexityDefects` ile zarf ile kontur arasındaki girintiler (parmak araları) hesaplanır.
3. Açısı 90°'den küçük (kosinüs teoremi) ve derinliği el yüksekliğinin %15'inden büyük olan girintiler sayılır. Parmak sayısı = girinti sayısı + 1.
4. Hiç girinti yoksa doluluk oranına (kontur alanı / hull alanı) bakılır: 0,9'dan büyükse yumruk (0), değilse tek parmak (1).
5. 1 veya 2 parmak varsa yön bulunur. Elin ağırlık merkezi görüntü momentleriyle (`cv2.moments`) hesaplanır. Merkezin üstündeki en uzak kontur noktası parmak ucu kabul edilir. Merkezden uca giden ok dikeyden 30°'den fazla yatmışsa, uç hangi taraftaysa o yön (SOL/SAG) seçilir. 2 parmak da dahil, çünkü yumruktan yana açılan başparmak ile yumruk arasındaki dar açı bazen parmak arası sayılır.
6. Titremeyi azaltmak için son 7 karede en sık görülen jest kullanılır (`deque` + `Counter`).
