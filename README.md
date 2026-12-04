# El Jestleriyle Oyun Kontrolü

Dijital Görüntü Çözümleme dersi final projesi. Kameradan el jestleri tanınır ve bilgisayara karşı **taş-kağıt-makas** oynanır: yumruk taş, açık avuç kağıt, iki parmak makastır. İlk 3 puanı alan maçı kazanır.

İlk sürümdeki küp kaçış oyunu (`oyun_kupkacis.py`) hâlâ duruyor. Yanlış jest algılamaları sürekli hareket isteyen o oyunu fazla zorlaştırdığı için ana oyun, tek bir jestin kilitlendiği taş-kağıt-makasa çevrildi.

Kullanılanlar: Python, OpenCV (kamera ve görüntü işleme), NumPy, pygame-ce (oyun).

## Kurulum
```
pip install -r requirements.txt
```
Not: Orijinal `pygame` paketinin Python 3.14 için hazır sürümü olmadığından, aynı API'yi sunan topluluk sürümü `pygame-ce` kullanılır. Kodda yine `import pygame` yazılır.

## Nasıl çalıştırılır
| Komut | Ne açılır |
|---|---|
| `python oyun.py` | Taş-kağıt-makas oyunu (jest veya klavye ile) |
| `python oyun_kupkacis.py` | Eski küp kaçış oyunu |
| `python -m unittest test_oyun -v` | Oyun testleri (kamera gerekmez) |
| `python jest.py` | Jest tanıma test modu: kontur, hull, parmak sayısı ve jest çizilir |
| `python el_maskesi.py` | El maskesi ayar aracı: HSV slider'ları ve açıklama paneli |

Oyunda:
1. Program açılınca maç hemen başlamaz.
2. Elin kameradaki yeşil kutuda **değilken** `B` tuşuna bas. Kutunun boş hali arka plan olarak kaydedilir.
3. Elini kutuya koyup jestleri dene. Sağ alttaki kamera önizlemesinin üstünde algılanan hamle yazar.
4. `ENTER` ile maçı başlat.
5. Her turda ekranda "TAŞ... KAĞIT... MAKAS... AT!" geri sayımı olur (her kelime 0,7 sn). Geri sayım boyunca "Algılanan: ..." yazısı canlı güncellenir; yanlışsa elini düzelt.
6. "AT!" anında hamlen kilitlenir ve bilgisayarın hamlesi açılır. Sonuç 2 saniye görünür (Kazandın / Kaybettin / Berabere), skor üstte güncellenir.
7. Hamle tanınmadıysa tur sayılmaz, "Tekrar dene" yazar ve geri sayım yeniden başlar.
8. İlk 3 puanı alan maçı kazanır, beraberlik puan vermez. Maç bitince `R` ile yeniden başlanır, `ESC` ile çıkılır.

Klavye yedeği: geri sayım sırasında `R` = taş, `P` = kağıt, `S` = makas. Basılan tuş o turda kameranın yerine geçer. Kamera açılamazsa oyun hata vermeden açılır, ekranda "Kamera yok, klavye modu" yazar.

İpuçları: yüzünü kutunun dışında tut (yüz de ten rengindedir ve hareket eder). Arka plan düz ve açık renkli olursa en iyi sonuç alınır. Maske iyi değilse önce `python el_maskesi.py` ile ayarlara bak.

## Jest tablosu
| El hareketi | Parmak sayısı | Hamle |
|---|---|---|
| Yumruk | 0 | TAŞ |
| Açık avuç | 5 | KAĞIT |
| İki parmak (V) | 2 | MAKAS |
| El yok, 1, 3 veya 4 parmak | - | TANINMADI (tur sayılmaz) |

Bilekle birlikte görünen yumruk bazen 1-2 parmak sayılır. Bu durumda `parmak_yonu` parmağın gerçekten uzanıp uzanmadığına bakar (avuç yarıçapının 1,7 katı kuralı); uzanmamışsa yumruktur ve TAŞ sayılır.

Eski küp oyunundaki hareket jestleri (`jest.py` içindeki `jest_bul`) da duruyor: yumruk DUR, tek parmak sola/sağa SOL/SAG, açık el ZIPLA. Sağ/sol, kullanıcının kendi sağı/soludur (kamera görüntüsü aynalanır).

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
- [x] 3. gün: pygame oyunu ve jestle kontrol (şimdi `oyun_kupkacis.py`)
- [x] Oyun taş-kağıt-makasa çevrildi, klavye yedeği, maç sistemi ve testler eklendi (`oyun.py`, `test_oyun.py`)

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

### `oyun.py`: Taş-kağıt-makas
Kamera ve oyun aynı döngüde çalışır. Her karede sırasıyla:
1. Kameradan kare alınır ve 320x240'a küçültülür; görüntü işleme hızlı olsun, oyun takılmasın diye. Kare alınamazsa oyun çökmez, o kare TANINMADI sayılır.
2. `el_maskesi.py` ile maske, `jest.py` ile parmak sayısı bulunur. `hamle_bul` parmak sayısını hamleye çevirir (0 → TAŞ, 5 → KAĞIT, 2 → MAKAS).
3. Hamle son 8 karelik bir kuyruğa (`deque`) eklenir. Ekranda yazan "Algılanan" hamle bu 8 karenin çoğunluk oyudur (`Counter`). Tek karelik yanlış algılama sonucu değiştirmez.
4. Geri sayım bittiği karede ("AT!") bu çoğunluk hamlesi kilitlenir.
5. Bilgisayarın hamlesi turun **başında** `random.choice` ile seçilir. Oyuncunun hamlesine hiç bakılmaz, yalnızca "AT!" anında gösterilir; yani bilgisayar hile yapamaz.
6. `kazanani_bul` sonucu bulur (taş makası, makas kağıdı, kağıt taşı yener), skor güncellenir.

Oyun aşamaları: BASLANGIC → GERI_SAYIM → SONUC (2 sn) → yeni tur, ya da TEKRAR (hamle tanınmadıysa) → yeni tur. Biri 3 puana ulaşınca MAC_BITTI. Süreler ve maç puanı dosyanın başındaki sabitlerle değiştirilebilir.

### `test_oyun.py`: Testler
`python -m unittest test_oyun -v` ile çalışır, kamera gerekmez. Neleri kontrol eder:
- 9 hamle çiftinin hepsi için kazanan
- parmak sayısından hamle eşlemesi
- son 8 karenin çoğunluk oyu ve klavyenin kameranın yerine geçmesi
- tur akışı: "AT!"tan önce kilitlenmeme, beraberliğin puan vermemesi, TANINMADI turunun sayılmaması
- bilgisayar hamlesinin turun başında seçilip değişmemesi
- maçın 3 puanda bitmesi
- çizilmiş (sentetik) el maskelerinden yumruk, açık avuç ve iki parmağın doğru hamleye çevrilmesi

### `oyun_kupkacis.py`: Eski küp kaçış oyunu (3. gün)
Sağdan gelen ve yukarıdan düşen engellerden jestlerle (SOL/SAG/ZIPLA/DUR) kaçılır. `python oyun_kupkacis.py` ile hâlâ çalışır.
