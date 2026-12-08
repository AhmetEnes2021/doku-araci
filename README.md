# Oyun Doku Aracı

Dijital Görüntü Çözümleme dersi final projesi. Taş, tuğla, ahşap gibi bir materyal fotoğrafından **height map**, **normal map** ve isteğe bağlı **ambient occlusion (AO)** haritası üreten bir Python aracıdır. Çıktılar Unity, Godot ve Unreal gibi oyun motorlarında doğrudan kullanılabilir.

Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian bulanıklaştırma ve Sobel gibi görüntü işleme adımlarının tamamı **NumPy ile elle yazılmıştır**; ana kodda OpenCV, SciPy ya da scikit-image kullanılmaz.

| Girdi | Height map | Normal map | Ambient occlusion |
|---|---|---|---|
| ![Girdi](doku_araci_projesi/ornekler/tas.png) | ![Height](doku_araci_projesi/ornekler/cikti/tas_height.png) | ![Normal](doku_araci_projesi/ornekler/cikti/tas_normal.png) | ![AO](doku_araci_projesi/ornekler/cikti/tas_ao.png) |

## İçindekiler

- [Özellikler](#özellikler)
- [Hızlı başlangıç (Windows)](#hızlı-başlangıç-windows)
- [Gereksinimler](#gereksinimler)
- [Elle kurulum](#elle-kurulum)
- [Arayüzle kullanım](#arayüzle-kullanım)
- [Komut satırıyla kullanım](#komut-satırıyla-kullanım)
- [Testler ve doğrulama](#testler-ve-doğrulama)
- [Nasıl çalışır](#nasıl-çalışır)
- [Kullanılanlar ve nedenleri](#kullanılanlar-ve-nedenleri)
- [Proje yapısı](#proje-yapısı)
- [Unity'de kullanım](#unityde-kullanım)
- [Sınırlılıklar](#sınırlılıklar)

## Özellikler

- **Height map:** gri tonlama, aydınlatma temizleme, histogram eşitleme ve çok ölçekli detay ile üretilir.
- **Normal map:** height map üzerinde Sobel ile hesaplanır; OpenGL tarzı (Unity, Godot) ya da DirectX tarzı (Unreal) çıktı verir.
- **Ambient occlusion:** height map'ten türetilen basit bir ortam gölgesi haritası.
- **Döşenebilir (tile) mod:** doku yan yana dizildiğinde ek yeri oluşmaz.
- **Sekmeli masaüstü arayüzü:** harita üretme, her işlem adımının görseli, ışık önizlemesi, döşeme kontrolü, testler ve doğrulama tek pencerede.
- **Işık önizlemesi:** fareyle ışığı gezdirerek normal map'in doku üzerindeki etkisini gösterir; sade doku ile haritalı halini yan yana karşılaştırır.
- **Komut satırı aracı:** tek komutla harita üretir, betiklerde kullanılabilir.
- **Testler ve OpenCV ile doğrulama:** elle yazılan işlemlerin doğruluğu hem testlerle hem OpenCV karşılaştırmasıyla gösterilir.

## Hızlı başlangıç (Windows)

Komut yazmadan kurmak ve çalıştırmak için depo kökündeki `.bat` dosyalarına çift tıklamak yeterlidir. Önce bilgisayarda [Python 3.9 veya üzeri](https://www.python.org/downloads/) kurulu olmalıdır; Python kurulurken "Add python.exe to PATH" kutusunu işaretleyin.

1. Depoyu indirin: GitHub'da **Code → Download ZIP** ile indirip klasöre çıkarın ya da `git clone https://github.com/AhmetEnes2021/doku-araci.git` komutunu kullanın.
2. **`kurulum.bat`** dosyasına çift tıklayın. Bu işlem bir kez yapılır.
3. **`calistir.bat`** dosyasına çift tıklayın; arayüz açılır.

| Dosya | Ne yapar |
|---|---|
| `kurulum.bat` | Projeye özel bir sanal ortam (`doku_araci_projesi\.venv`) oluşturur ve `requirements.txt` içindeki paketleri (numpy, pillow, pygame-ce) oraya kurar. Sistemdeki Python paketlerine dokunmaz. İsteğe bağlı olarak OpenCV'yi de kurmayı sorar. İnternet bağlantısı gerekir. Yeniden çalıştırmak zararsızdır. |
| `calistir.bat` | Sekmeli arayüzü açar. Arayüz kapanana kadar siyah komut penceresi açık kalır; hata olursa mesajı orada görünür. |
| `testler.bat` | Testleri ve OpenCV karşılaştırmasını çalıştırıp sonuçları gösterir. OpenCV kurulu değilse o adım atlanır. |

`calistir.bat` ve `testler.bat` sanal ortam varsa onu kullanır. Sanal ortam yoksa sistemdeki Python'u dener; gerekli paketler orada da yoksa önce `kurulum.bat` dosyasını çalıştırmanızı söyler.

Kurulumu sıfırlamak için `doku_araci_projesi\.venv` klasörünü silip `kurulum.bat` dosyasını yeniden çalıştırın.

Linux ve macOS'ta ya da komut satırını tercih ediyorsanız [Elle kurulum](#elle-kurulum) bölümüne bakın.

## Gereksinimler

| Ne | Gerekli mi | Ne için |
|---|---|---|
| **Python 3.9 veya üzeri** | Evet | Projenin dili (3.14 ile denenmiştir) |
| **NumPy** | Evet | Tüm görüntü işleme hesapları |
| **Pillow** | Evet | Görsel dosyalarını okuma ve yazma; arayüzde görselleri gösterme |
| **pygame-ce** | Yalnızca `--onizle` için | Komut satırından açılan ışık önizleme penceresi |
| **tkinter** | Yalnızca arayüz için | Sekmeli masaüstü arayüzü. Windows ve macOS'ta Python ile birlikte gelir; Linux'ta `sudo apt install python3-tk` ile kurulur |
| **opencv-python** | Hayır (isteğe bağlı) | Yalnızca `dogrulama_opencv.py` karşılaştırması; kurulu değilse o adım atlanır |

NumPy, Pillow ve pygame-ce `requirements.txt` ile kurulur. Aracı çalıştırmak için kamera, ekran kartı ya da internet bağlantısı gerekmez; internet yalnızca paketleri kurarken kullanılır.

`pygame-ce`, pygame'in topluluk sürümüdür ve kodda yine `import pygame` olarak kullanılır. Klasik `pygame` paketiyle aynı anda kurulmamalıdır; ikisi çakışır.

## Elle kurulum

Windows'ta `kurulum.bat` bu adımları sizin yerinize yapar. Elle kurmak için:

```bash
git clone https://github.com/AhmetEnes2021/doku-araci.git
cd doku-araci/doku_araci_projesi
pip install -r requirements.txt
```

Paketleri sisteme değil de projeye özel kurmak isterseniz `pip install` komutundan önce bir sanal ortam açın:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS
```

OpenCV karşılaştırmasını da çalıştırmak isterseniz ayrıca:

```bash
pip install opencv-python
```

> Aşağıdaki tüm komutlar `doku_araci_projesi/` klasörünün içinden çalıştırılır. `kurulum.bat` ile kurduysanız komutları çalıştırmadan önce o klasörde `.venv\Scriptsctivate` yazarak sanal ortamı etkinleştirin.

## Arayüzle kullanım

Windows'ta `calistir.bat` dosyasına çift tıklayın ya da komut satırından:

```bash
python -m doku_araci.arayuz
```

Pencere açılınca örnek taş dokusu kendiliğinden yüklenir ve işlenir. Kendi görselinizi kullanmak için "Görsel seç…" düğmesine basın, parametreleri ayarlayıp "Haritaları üret" deyin, sonra "Klasöre kaydet…" ile çıktıları yazdırın.

![İşlem Adımları sekmesi](belgeler/arayuz_islem_adimlari.png)

| Sekme | İçerik |
|---|---|
| 1. Haritalar | Görsel seçme, tüm parametreler, üretme, klasöre kaydetme; orijinal, height, normal ve AO yan yana |
| 2. İşlem Adımları | Her ara adımın görseli ve neden yapıldığı: gri tonlama, aydınlatma temizleme, eşitleme öncesi ve sonrası histogram, ölçekler, Sobel gx/gy, normal, AO |
| 3. Işık Önizleme | Fareyle ışığı gezdirme; 1–4 modları, 4 = sade doku ile haritalı hali yan yana |
| 4. Döşeme Kontrolü | Seçilen haritayı 2x2, 3x3 ya da 4x4 döşeyerek ek yeri kontrolü |
| 5. Testler | `test_islemler.py` çalıştırılır, sonuçlar renkli gösterilir |
| 6. OpenCV Doğrulama | Doğruluk ve hız tabloları |
| 7. Unity'de Kullanım | Unity'ye aktarma adımları, normal map yönü, sınırlılıklar |

**Işık Önizleme sekmesi.** Fareyi görselin üstünde gezdirdikçe ışık fare yönünden gelir. Karşılaştırma modunda solda haritasız sade doku, sağda normal map ile aydınlatılmış ve height map'ten türetilen AO eklenmiş hali aynı ışık altında görünür:

![Işık Önizleme sekmesi](belgeler/arayuz_isik_onizleme.png)

Arayüzde görüntü işleme yapılmaz; komut satırıyla aynı fonksiyonları çağırır ve sonuçları gösterir. Uzun süren işler arka planda çalıştığı için pencere donmaz.

## Komut satırıyla kullanım

```bash
# Hazır örnek dokuyla deneme: cikti/ klasörüne tas_height.png, tas_normal.png, tas_ao.png yazar
python -m doku_araci ornekler/tas.png --tile --ao

# Kendi görselinizle (png, jpg ...)
python -m doku_araci yol/tugla.jpg --cikti-klasoru cikti

# Daha belirgin kabartma
python -m doku_araci girdi.png --siddet 3.0

# Harcı açık renkli tuğla: harç çukur olsun diye yüksekliği ters çevir
python -m doku_araci tugla.jpg --ters

# Unreal Engine için (DirectX tarzı normal map)
python -m doku_araci girdi.png --y-ters

# Haritaları üret, ardından pygame ışık önizleme penceresini aç
python -m doku_araci ornekler/tas.png --tile --onizle

# Tüm seçenekleri listele
python -m doku_araci -h
```

**Çıktılar:** `<ad>_height.png` (gri), `<ad>_normal.png` (RGB) ve `--ao` verildiyse `<ad>_ao.png` (gri). Hepsi 8 bit PNG'dir ve girdiyle aynı boyuttadır. 512x512 bir görsel yaklaşık yarım saniyede, 1024x1024 bir görsel birkaç saniyede işlenir.

### Parametreler

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| `girdi` | (zorunlu) | Girdi görseli |
| `--cikti-klasoru` | `cikti` | Çıktıların yazılacağı klasör; yoksa oluşturulur |
| `--siddet` | `2.0` | Normal map şiddeti; büyüdükçe eğimler dikleşir |
| `--ters` | kapalı | Yüksekliği ters çevirir (açık renk = çukur) |
| `--tile` | kapalı | Döşenebilir mod: filtrelerde kenar dolgusu `wrap` olur (kapalıyken `reflect`) |
| `--ao` | kapalı | Ambient occlusion haritasını da üretir |
| `--ao-sigma` | `8` | AO'da çevre ortalaması için bulanıklık genişliği |
| `--y-ters` | kapalı | Normal map'in yeşil kanalını çevirir (DirectX / Unreal) |
| `--isik-temizle` / `--no-isik-temizle` | açık | Fotoğraftaki geniş ölçekli ışık ve gölge gradyanını temizler |
| `--isik-sigma` | büyük kenar / 16 | Bundan büyük ölçekli parlaklık değişimleri "ışık" sayılıp silinir |
| `--sigmalar` | `1 4 12` | Çok ölçekli detay için bulanıklık sigmaları (ince, orta, geniş) |
| `--agirliklar` | `0.5 0.3 0.2` | Her sigmanın ağırlığı; sigmalarla aynı sayıda olmalıdır |
| `--onizle` | kapalı | Haritaları kaydettikten sonra pygame ışık önizleme penceresini açar |

### pygame ışık önizlemesi (`--onizle`)

Arayüzdeki Işık Önizleme sekmesinin ayrı pencerede açılan halidir.

| Tuş | Görünüm |
|---|---|
| `1` | Doku × aydınlatma |
| `2` | Sadece normal map |
| `3` | Sadece height map |
| `4` | Karşılaştırma: solda sade doku, sağda haritalı hali (pencere genişler) |
| `ESC` | Çıkış |

Işık yönü fare konumundan hesaplanır: fare ana alanın ortasındayken ışık tepeden gelir, kenara gittikçe yatay yöne yatar. Ekran olmayan bir ortamda pencere açılamazsa program çökmez, bir mesaj yazıp çıkar; haritalar o durumda da kaydedilmiş olur.

### Örnek dokuyu yeniden üretme

`ornekler/tas.png` telif sorunu olmasın diye kodla üretilmiş sentetik bir dokudur (Voronoi hücreleri ve bulanıklaştırılmış gürültü). Yeniden üretmek için:

```bash
python -m ornekler.ornek_doku_uret
```

## Testler ve doğrulama

Windows'ta `testler.bat` aşağıdaki iki adımı art arda çalıştırır.

### Testler

```bash
python test_islemler.py
```

Sonunda `22/22 test geçti.` yazmalıdır. pytest kuruluysa `python -m pytest test_islemler.py` de çalışır. Testler kamera ya da gerçek fotoğraf gerektirmez. Kontrol ettikleri:

- Gri tonlama ağırlıkları (saf kırmızı, yeşil, mavi)
- Hızlı konvolüsyonun, piksel piksel gezen çift döngülü basit bir referansla aynı sonucu vermesi
- Gaussian çekirdeğinin toplamının 1 ve simetrik olması; ayrılabilir uygulamanın tam 2D çekirdekle aynı sonucu vermesi
- Sobel'in dikey ve yatay kenarlarda beklenen gradyanı vermesi
- Düz yüzeyde normal map'in her yerde (128, 128, 255) olması; eğimli yüzeyde doğru yöne eğilmesi; `--y-ters` davranışı
- Tile modunda kenarların sürekli olması
- Histogram eşitlemenin değerleri 0–255'e yayması
- Aydınlatma temizlemenin ışık gradyanını silmesi, AO'nun çukurları karartması
- Önizlemedeki Lambert aydınlatması ve karşılaştırma hesabı
- 1024x1024 bir görselin kabul edilebilir sürede işlenmesi

### OpenCV ile doğrulama

```bash
python dogrulama_opencv.py
```

"Bu doğru çalışıyor mu?" sorusunu bağımsız bir kaynakla cevaplamak için elle yazılan işlemler, OpenCV'nin hazır fonksiyonlarıyla aynı girdide karşılaştırılır. OpenCV yalnızca bu dosyada kullanılır; ana kodda ve `requirements.txt` içinde yoktur. `opencv-python` kurulu değilse betik hata vermez, karşılaştırmayı atlar.

OpenCV 5.1.0 ile alınan sonuçlar (256x256 rastgele görsel):

| İşlem | OpenCV karşılığı | En büyük fark |
|---|---|---|
| Gri tonlama | `cvtColor(RGB2GRAY)` | 2.4e-05 (OpenCV float32 hassasiyetinde hesaplar) |
| Konvolüsyon (reflect) | `filter2D` | 0 |
| Konvolüsyon (wrap) | `copyMakeBorder(WRAP)` + `filter2D` | 0 |
| Gaussian (σ = 1, 4, 12) | `GaussianBlur` | 2e-13 |
| Sobel | `Sobel(ksize=3)` | 2e-13 |
| Histogram eşitleme | `equalizeHist` | 0 |

1e-13 düzeyindeki farklar, toplama sırasından gelen kayan nokta yuvarlamasıdır. İki karşılaştırmanın açıklaması:

- **Sobel:** OpenCV'de y ekseni aşağı doğru pozitiftir. Bu projede OpenGL tarzı normal map'ler için yukarı pozitif alındığından, bizim gy değerimiz OpenCV'ninkinin tam eksisidir.
- **Wrap konvolüsyon:** `filter2D`, `BORDER_WRAP` dolgusunu desteklemez. Bu yüzden önce `copyMakeBorder` ile sarmalı dolgu yapılır, sonra filtrelenir.

Hız karşılaştırması (aynı makine, en iyi 3 ölçüm; başka bir bilgisayarda süreler farklı çıkar):

| Boyut | İşlem | Bu proje | OpenCV | Oran |
|---|---|---|---|---|
| 512×512 | Gaussian σ=4 | 39 ms | 3.5 ms | 11x |
| 512×512 | Sobel | 11 ms | 1.3 ms | 8x |
| 1024×1024 | Gaussian σ=4 | 161 ms | 13 ms | 12x |
| 1024×1024 | Gaussian σ=64 (aydınlatma temizleme) | 3.9 sn | 0.49 sn | 8x |
| 1024×1024 | Sobel | 80 ms | 12 ms | 7x |
| 1024×1024 | Histogram eşitleme | 17 ms | 0.7 ms | 24x |

Sonuçlar aynı, hız farklıdır. OpenCV C++ ile yazılmış ve SIMD işlemci komutlarıyla optimize edilmiştir; bu proje okunaklı NumPy kodudur.

## Nasıl çalışır

Araç, "açık renk yüksek, koyu renk çukurdur" varsayımıyla fotoğrafın parlaklığını yüksekliğe çevirir, sonra bu yükseklikten yüzey eğimlerini hesaplar.

1. **Gri tonlama** (`0.299R + 0.587G + 0.114B`): Yükseklik tek bir sayı olduğu için renk tek bir parlaklık kanalına indirilir. Ağırlıklar gözün yeşile daha duyarlı olmasından gelir.
2. **Aydınlatma temizleme** (görsel − geniş Gaussian bulanık hali + ortalama): Fotoğraftaki geniş ölçekli ışık gradyanı yükseklik sanılmasın diye yavaş değişen kısım çıkarılır; geriye yalnızca doku kalır. Bu bir yüksek geçiren filtredir.
3. **Histogram eşitleme**: Dar bir aralığa sıkışmış parlaklıklar birikimli histogram (CDF) ile 0–255'e yayılır; böylece yükseklik farkları belirginleşir.
4. **Çok ölçekli detay**: Farklı sigmalarla bulanıklaştırılmış sürümler ağırlıklı toplanır. Küçük sigma ince pürüzü, büyük sigma taşın genel şeklini taşır. Sonuç 0–1 aralığına ölçeklenir; bu height map'tir.
5. **Sobel** (gx, gy): Height map'in her pikselindeki eğim hesaplanır. Sobel çekirdeği farkı (türevi) çapraz yönde 1-2-1 yumuşatmayla birleştirdiği için gürültüye karşı basit farktan daha dayanıklıdır.
6. **Normal hesabı**: `n = normalize(−gx·şiddet, −gy·şiddet, 1)`. Yüzey sağa doğru yükseliyorsa normal sola eğilir, bu yüzden işaret eksidir. Renk için `(n·0.5 + 0.5)·255` uygulanır; düz yüzey (128, 128, 255) mavisi olur.
7. **Ambient occlusion** (isteğe bağlı): `bulanık − height` farkının pozitif kısmı normalize edilir. Çevresinin ortalamasından alçak olan pikseller çukurdadır ve ortam ışığını daha az alır.

**Işık önizlemesi nasıl hesaplanır?** Her piksel için Lambert aydınlatması uygulanır: `parlaklık = max(0, n · L)`. Burada `n` normal map'ten okunan yüzey normali, `L` fare konumundan hesaplanan ışık yönüdür. Hesap tüm pikseller için tek bir NumPy işlemiyle yapılır.

**Konvolüsyon nasıl hızlı?** Pikseller tek tek gezilmez. Çekirdeğin her hücresi için görselin kaydırılmış bir kopyası o hücrenin ağırlığıyla çarpılıp toplanır. Böylece döngü yalnızca çekirdek hücreleri üzerinde döner (3×3 için 9 tur) ve her tur tek bir NumPy işlemidir. Gaussian ayrılabilir bir çekirdek olduğu için önce satırlara, sonra sütunlara 1D olarak uygulanır (k² yerine 2k işlem).

**Konvolüsyon tanımı.** Kodda çekirdek ters çevrilmez; matematikte buna korelasyon denir ve OpenCV `filter2D` de aynı şekilde çalışır. Gaussian ve kutu çekirdekleri simetrik olduğu için sonuç değişmez. Sobel çekirdekleri bu tanıma göre `gx = sağ − sol` ve `gy = üst − alt` verecek şekilde yazılmıştır.

**Tile modu.** Kenar dolgusu `wrap` olduğunda sağdan taşan çekirdek soldaki piksellere bakar. Doku bir halka gibi işlendiği için yan yana dizildiğinde ek yeri oluşmaz. Testler bunu "önce kaydırıp işlemek = işleyip kaydırmak" eşitliğiyle doğrular.

Koddaki her fonksiyonun başında ne yaptığını ve nedenini anlatan kısa bir açıklama vardır.

## Kullanılanlar ve nedenleri

| Ne | Ne için kullanıldı | Neden |
|---|---|---|
| **Python 3** | Projenin dili | Dersin dili; NumPy ile dizi işlemleri kısa ve okunaklı yazılır |
| **NumPy** | Tüm görüntü işleme ve aydınlatma hesapları | Görsel bir sayı dizisidir; NumPy bu diziler üzerinde piksel döngüsü yazmadan, tek seferde işlem yapmayı sağlar |
| **Pillow** | Görsel dosyalarını okuma ve yazma; arayüzde görselleri pencereye aktarma | PNG/JPG açıp kaydetmek için; görüntü işleme algoritmalarında kullanılmaz |
| **pygame-ce** | `--onizle` ile açılan ışık önizleme penceresi | Her karede yeniden hesaplanan görüntüyü hızlıca ekrana çizmek için. Klasik `pygame`'in yeni Python sürümleri için hazır paketi olmadığından topluluk sürümü kullanıldı |
| **tkinter** (Python ile gelir) | Sekmeli masaüstü arayüzü | Ek kurulum gerektirmez; sekme, tablo ve dosya seçme pencereleri hazır gelir |
| **argparse** (Python ile gelir) | Komut satırı parametreleri | Ek kurulum gerektirmez, `-h` yardımını kendisi üretir |
| **threading, queue** (Python ile gelir) | Arayüzde uzun işleri arka planda çalıştırma | Harita üretirken ya da test çalışırken pencere donmasın diye |
| **OpenCV** (isteğe bağlı) | Yalnızca `dogrulama_opencv.py` | Elle yazılan işlemlerin doğruluğunu bağımsız bir kaynakla karşılaştırmak için |

**Ana kodda bilerek kullanılmayanlar:** OpenCV, SciPy ve scikit-image. Dersin amacı algoritmaların nasıl çalıştığını göstermek olduğu için `cv2.Sobel` ya da `cv2.GaussianBlur` gibi hazır fonksiyonlar yerine hepsi elle yazıldı.

**Tasarım tercihleri:**

- **Küçük ve saf fonksiyonlar:** Her fonksiyon bir dizi alır, yeni bir dizi döndürür; sınıf hiyerarşisi yoktur. Böylece her adım tek başına test edilebilir ve anlatılabilir.
- **Tek hesap kodu:** Komut satırı ve arayüz aynı fonksiyonları çağırır; arayüz yalnızca sonuçları gösterir.
- **Y ekseni yukarı:** Sobel'de gy "üst − alt" olarak hesaplanır, çünkü Unity ve Godot'un beklediği OpenGL tarzı normal map'lerde yeşil kanal yukarıyı gösterir.
- **Kenar dolgusu:** Normalde `reflect`, tile modunda `wrap`.

## Proje yapısı

```
doku-araci/
├── README.md
├── kurulum.bat                    Windows: sanal ortamı kurar, paketleri yükler
├── calistir.bat                   Windows: arayüzü açar
├── testler.bat                    Windows: testleri ve OpenCV karşılaştırmasını çalıştırır
├── belgeler/                      README'deki arayüz ekran görüntüleri
└── doku_araci_projesi/
    ├── requirements.txt           numpy, pillow, pygame-ce
    ├── test_islemler.py           Testler
    ├── dogrulama_opencv.py        OpenCV ile doğruluk ve hız karşılaştırması
    ├── doku_araci/
    │   ├── islemler.py            Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian, yüksek geçiren filtre, Sobel
    │   ├── haritalar.py           Height map, normal map, ambient occlusion
    │   ├── onizleme.py            Lambert aydınlatma hesapları ve pygame önizleme penceresi
    │   ├── arayuz.py              Sekmeli masaüstü arayüzü (tkinter)
    │   └── __main__.py            Komut satırı arayüzü
    └── ornekler/
        ├── ornek_doku_uret.py     Sentetik taş dokusunu üreten betik
        ├── tas.png                Örnek girdi
        └── cikti/                 Örnek çıktılar (height, normal, AO)
```

## Unity'de kullanım

1. **Normal map**: `<ad>_normal.png` dosyasını seçin, Inspector'da **Texture Type = Normal map** yapıp Apply'a basın.
2. **Height map**: `<ad>_height.png` için **sRGB (Color Texture) kutusunu kapatın**; bu bir renk değil, veridir.
3. **AO** (varsa): Bunda da sRGB kapalı olmalıdır.
4. Materyalde (Built-in **Standard** veya URP/HDRP **Lit** shader):
   - Albedo / Base Map → orijinal doku
   - **Normal Map** → `_normal.png`
   - **Height Map** → `_height.png`; parallax değeri için yaklaşık **0.02** ile başlayın, fazlası bozulma yapar.
   - Occlusion → `_ao.png`
5. Doku tekrarlanacaksa aracı tile moduyla çalıştırın ve materyalde Tiling değerini artırın.

Unity ve Godot **OpenGL tarzı** (yeşil = yukarı) normal map bekler; varsayılan çıktı doğrudur. **Unreal Engine** DirectX tarzı beklediği için `--y-ters` kullanın (arayüzde "Y ters" seçeneği).

## Sınırlılıklar

- **Tek fotoğraftan gerçek derinlik çıkmaz.** Araç parlaklığı yükseklik gibi yorumlar: açık renk yüksek, koyu renk çukur kabul edilir. Bu, dokuların çoğunda işe yarayan bir varsayımdır, ölçüm değildir.
- **Renk ile yükseklik her zaman uyuşmaz.** Açık renk harç, koyu lekeli taş ya da ahşaptaki koyu damarlar yanlış yükseklik verir. `--ters` yalnızca bütün görseli çevirebilir.
- **Gömülü gölgeler** (fotoğraf çekilirken düşen sert gölgeler) çukur gibi algılanır. Aydınlatma temizleme yalnızca geniş ölçekli gradyanları siler, keskin gölgeleri silemez.
- **Siluet düz kalır.** Normal ve parallax yalnızca ışığı değiştirir; geometri değişmediği için kenardan bakınca yüzey yine düzdür.
- AO basit bir yaklaşımdır; ışın tabanlı gerçek ortam gölgesi hesaplamaz.

---

Önceki proje olan el jesti oyunu bu depodan kaldırılmış, `arsiv/el-jest-oyunu` dalında arşivlenmiştir.
