# El Jestleriyle Oyun Kontrolü

Dijital Görüntü Çözümleme dersi final projesi. Kameradan el jestleri tanınır ve basit bir pygame oyunundaki karakter bu jestlerle kontrol edilir. Oyunda sağdan gelen ve yukarıdan düşen engellerden kaçılır; skor, hayatta kalınan süredir.

Kullanılanlar: Python, OpenCV (kamera ve görüntü işleme), NumPy, pygame-ce (oyun).

## Kurulum
```
pip install -r requirements.txt
```
Not: Orijinal `pygame` paketinin Python 3.14 için hazır sürümü olmadığından, aynı API'yi sunan topluluk sürümü `pygame-ce` kullanılır. Kodda yine `import pygame` yazılır.

## Nasıl çalıştırılır
| Komut | Ne açılır |
|---|---|
| `python oyun.py` | Oyun (jest veya klavye ile) |
| `python jest.py` | Jest tanıma test modu: kontur, hull, parmak sayısı ve jest çizilir |
| `python el_maskesi.py` | El maskesi ayar aracı: HSV slider'ları ve açıklama paneli |

Oyunda:
1. Program açılınca oyun hemen başlamaz, adımları gösteren bir başlangıç ekranı gelir.
2. Elin kameradaki yeşil kutuda **değilken** `B` tuşuna bas. Kutunun boş hali arka plan olarak kaydedilir.
3. Elini kutuya koyup jestleri dene. Sağ üst köşede kamera önizlemesi ve algılanan jest görünür.
4. Hazır olunca `ENTER`'a bas, oyun başlar.
5. Çarpınca oyun biter. `R` ile yeniden başlanır, `ESC` ile çıkılır.
4. Klavye yedeği: sol/sağ ok ile hareket, boşluk veya yukarı ok ile zıplama. Kamera yoksa oyun yine açılır, klavyeyle oynanır.

İpuçları: yüzünü kutunun dışında tut (yüz de ten rengindedir ve hareket eder). Arka plan düz ve açık renkli olursa en iyi sonuç alınır. Maske iyi değilse önce `python el_maskesi.py` ile ayarlara bak.

## Jest tablosu
| El hareketi | Jest | Oyundaki karşılığı |
|---|---|---|
| Yumruk (0 parmak) | DUR | Sabit kal |
| Tek parmak (başparmak veya işaret) **sola** doğru | SOL | Sola git |
| Tek parmak (başparmak veya işaret) **sağa** doğru | SAG | Sağa git |
| Açık el (5 parmak) | ZIPLA | Zıpla |
| El yok, yukarı bakan parmak(lar), 3 veya 4 parmak | YOK | Komut yok |

Sağ/sol, kullanıcının kendi sağı/soludur (kamera görüntüsü aynalanır).

## Kullanılan görüntü işleme adımları
1. **Ayna çevirme ve ROI:** kare yatay çevrilir, sadece elin konduğu kutu işlenir.
2. **Gaussian bulanıklaştırma:** gürültü ve küçük parlamalar azaltılır.
3. **BGR → HSV dönüşümü:** renk (H) parlaklıktan (V) ayrıldığı için ışık değişimine daha dayanıklıdır.
4. **Eşikleme (`inRange`):** ten rengi aralığındaki pikseller beyaz yapılır.
5. **Arka plan çıkarma (`absdiff` + eşik + `bitwise_and`):** ten rengindeki sabit eşyalar (kapı, dolap) elenir. Kamera parlaklığı kendiliğinden değiştirdiği için önce **pozlama dengeleme** yapılır: ten rengi olmayan piksellerde şimdiki kare ile arka plan arasındaki farkın ortancası (median) bulunur ve arka plana eklenir. Böylece kararıp aydınlanan duvar el sanılmaz. Işık doğrudan vuran deri neredeyse beyaz görünüp ten eşiğine girmediği için, parlak ve renksiz olup arka plandan farklı olan pikseller de el sayılır ("parlama" kuralı, `bitwise_or`).
6. **Morfolojik açma ve kapama:** küçük lekeler silinir, el içindeki delikler doldurulur. Çekirdek boyutu görüntüyle orantılıdır (büyük kutuda 5x5, oyunda 3x3).
7. **Kontur bulma (`findContours`):** en büyük beyaz bölge el kabul edilir.
8. **Convex hull ve convexity defects:** parmak araları bulunur. Açısı 90°'den küçük (kosinüs teoremi) ve yeterince derin girintiler sayılır.
9. **Doluluk oranı (kontur alanı / hull alanı):** hiç parmak arası yoksa yumruk ile tek parmak ayrılır.
10. **Mesafe dönüşümü (`distanceTransform`):** avucun merkezi ve yarıçapı bulunur (avuca sığan en büyük daire). Parmak ucu merkezden yarıçapın 1,7 katından yakınsa uzanmış parmak yoktur, yumruk sayılır. Uzanmışsa merkezden uca giden okun açısıyla yön (SOL/SAG) belirlenir.
11. **Zamansal yumuşatma:** son 7 karede en sık görülen jest kullanılır (`deque` + `Counter`), titreme azalır.

## Ekran görüntüsü
<!-- Oyunun ekran görüntüsünü buraya ekle: ![Oyun](ekran_goruntusu.png) -->
*(Ekran görüntüsü eklenecek)*

## Durum
- [x] 1. gün: Kamera ve ten rengi segmentasyonu (`el_maskesi.py`)
- [x] 2. gün: Kontur ve parmak sayma, jest tanıma (`jest.py`)
- [x] 3. gün: pygame oyunu ve jestle kontrol (`oyun.py`)

## Dosyalar ve ayrıntılar

### `el_maskesi.py`: El maskesi (1. gün)
`python el_maskesi.py` ile çalışır.
1. Elin yeşil kutuda **değilken** `b` tuşuna bas: kutunun boş hali arka plan olarak kaydedilir.
2. Elini kutuya koy. "Ayarlar" penceresindeki slider'larla (Renk, Doygunluk, Parlaklık min/max) maskede sadece el beyaz kalana kadar oynat. Pencerenin altındaki panel hangi sorunda hangi slider'ın oynatılacağını gösterir.
3. `q` veya `ESC` ile çık. Son ayarlar konsola yazılır.

Neden arka plan çıkarma: kahverengi kapı ya da ahşap dolap gibi eşyalar ten rengiyle aynı renk aralığındadır, sadece renge bakınca el sanılırlar. Bu eşyalar hareket etmediği için kayıtlı boş kutudan farkları sıfıra yakındır ve elenirler. Kamera veya arka plan değişirse `b` ile yeniden kaydedilmelidir.

### `jest.py`: Jest tanıma (2. gün)
`python jest.py` ile test modu açılır (önce elin kutuda değilken `b`'ye bas). Ekranda yeşil kontur, mavi convex hull, kırmızı noktalarla parmak araları, sarı okla parmağın yönü, parmak sayısı ve jest adı görünür. Maske, `el_maskesi.py`'deki `maske_uret` fonksiyonuyla üretilir.

İşlem sırası:
1. `findContours` ile maskedeki en büyük kontur bulunur. Alanı maskenin %5'inden küçükse "el yok" sayılır.
2. `convexHull` ile elin dışbükey zarfı, `convexityDefects` ile zarf ile kontur arasındaki girintiler (parmak araları) hesaplanır.
3. Açısı 90°'den küçük (kosinüs teoremi) ve derinliği el yüksekliğinin %15'inden büyük olan girintiler sayılır. Parmak sayısı = girinti sayısı + 1.
4. Hiç girinti yoksa doluluk oranına (kontur alanı / hull alanı) bakılır: 0,9'dan büyükse yumruk (0), değilse tek parmak (1).
5. 1 veya 2 parmak varsa yön bulunur:
   - Avucun merkezi ve yarıçapı mesafe dönüşümüyle (`cv2.distanceTransform`) bulunur. En büyük değer avucun ortasıdır, o değer de avuca sığan en büyük dairenin yarıçapıdır. Ağırlık merkezi yerine bu kullanılır, çünkü kutuya giren bilek ve kol ağırlık merkezini aşağı çeker.
   - Merkezin üstündeki en uzak kontur noktası parmak ucu kabul edilir.
   - Uç, merkezden yarıçapın 1,7 katından yakınsa dışarı taşan bir parmak yoktur: bu bir yumruktur (DUR). Bilekli yumruk doluluk testini geçemeyip 1 parmak sayıldığında bu kontrol düzeltir.
   - Uzanmışsa, merkezden uca giden ok dikeyden 30°'den fazla yatmışsa, uç hangi taraftaysa o yön (SOL/SAG) seçilir.
   - 2 parmak da dahil, çünkü yumruktan yana açılan başparmak ile yumruk arasındaki dar açı bazen parmak arası sayılır.
6. Titremeyi azaltmak için son 7 karede en sık görülen jest kullanılır (`deque` + `Counter`).

### `oyun.py`: Oyun (3. gün)
Kamera ve oyun aynı döngüde çalışır. Her karede sırasıyla:
1. Kameradan kare alınır ve 320x240'a küçültülür; görüntü işleme hızlı olsun, oyun takılmasın diye.
2. `el_maskesi.py` ve `jest.py` fonksiyonlarıyla jest bulunur.
3. Jest komuta çevrilir: SOL/SAG yatay hareket, ZIPLA zıplama, DUR/YOK sabit kalma. Basılı bir ok tuşu ya da boşluk varsa jestin yerine geçer.
4. Oyuncu hareket ettirilir (yerçekimi, zıplama), engeller ilerletilir, çarpışma kontrol edilir (`colliderect`).
5. Sahne, skor, kamera önizlemesi ve jest yazısı çizilir.

Zorluk ayarları (`oyun.py` başındaki sabitler):
- İlk engel oyun başladıktan 2,5 saniye sonra gelir.
- İki zemin engeli arasında en az 2 saniye olur. Zıplama ~1,1 saniye, jestin algılanması ~0,5 saniye sürdüğü için art arda gelen iki kutu artık her zaman aşılabilir. Bu sürede yeni engel gerekirse yukarıdan düşen blok gelir.
- Engeller zamanla hızlanır ve sıklaşır, ama yavaşça (60 saniyede bir kat) ve en fazla 1,8 katına kadar.
- Engel konumları ondalıklı tutulur (`pygame.FRect`), böylece farklı hızdaki iki kutu yuvarlama yüzünden birbirine yetişmez.

Kamera karanlıkta 30 FPS veremezse oyunun yavaşlamaması için hareketler geçen süreyle ölçeklenir.
