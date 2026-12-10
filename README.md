# Oyun Doku Aracı · Game Texture Tool

**[Türkçe](#türkçe) · [English](#english)**

| Girdi / Input | Height map | Normal map | Ambient occlusion |
|---|---|---|---|
| ![Input](texture_tool_project/examples/stone.png) | ![Height](texture_tool_project/examples/output/stone_height.png) | ![Normal](texture_tool_project/examples/output/stone_normal.png) | ![AO](texture_tool_project/examples/output/stone_ao.png) |

---

# Türkçe

Dijital Görüntü Çözümleme dersi final projesi. Taş, tuğla, ahşap gibi bir materyal fotoğrafından **height map**, **normal map** ve isteğe bağlı **ambient occlusion (AO)** haritası üreten bir Python aracıdır. Çıktılar Unity, Godot ve Unreal gibi oyun motorlarında doğrudan kullanılabilir.

Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian bulanıklaştırma ve Sobel gibi görüntü işleme adımlarının tamamı **NumPy ile elle yazılmıştır**; ana kodda OpenCV, SciPy ya da scikit-image kullanılmaz.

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
- **Türkçe / İngilizce arayüz:** arayüz dili pencerenin sağ üstündeki kutudan, program çalışırken değiştirilebilir.
- **Işık önizlemesi:** fareyle ışığı gezdirerek normal map'in doku üzerindeki etkisini gösterir; sade doku ile haritalı halini yan yana karşılaştırır.
- **Komut satırı aracı:** tek komutla harita üretir, betiklerde kullanılabilir.
- **Testler ve OpenCV ile doğrulama:** elle yazılan işlemlerin doğruluğu hem testlerle hem OpenCV karşılaştırmasıyla gösterilir.

## Hızlı başlangıç (Windows)

Komut yazmadan kurmak ve çalıştırmak için depo kökündeki `.bat` dosyalarına çift tıklamak yeterlidir. Önce bilgisayarda [Python 3.9 veya üzeri](https://www.python.org/downloads/) kurulu olmalıdır; Python kurulurken "Add python.exe to PATH" kutusunu işaretleyin.

1. Depoyu indirin: GitHub'da **Code → Download ZIP** ile indirip klasöre çıkarın ya da `git clone https://github.com/AhmetEnes2021/game-texture-tool.git` komutunu kullanın.
2. **`install.bat`** dosyasına çift tıklayın. Bu işlem bir kez yapılır.
3. **`run.bat`** dosyasına çift tıklayın; arayüz açılır.

| Dosya | Ne yapar |
|---|---|
| `install.bat` | Projeye özel bir sanal ortam (`texture_tool_project\.venv`) oluşturur ve `requirements.txt` içindeki paketleri (numpy, pillow, pygame-ce) oraya kurar. Sistemdeki Python paketlerine dokunmaz. İsteğe bağlı olarak OpenCV'yi de kurmayı sorar. İnternet bağlantısı gerekir. Yeniden çalıştırmak zararsızdır. |
| `run.bat` | Sekmeli arayüzü açar. Arayüz kapanana kadar siyah komut penceresi açık kalır; hata olursa mesajı orada görünür. |
| `test.bat` | Testleri ve OpenCV karşılaştırmasını çalıştırıp sonuçları gösterir. OpenCV kurulu değilse o adım atlanır. |
| `uninstall.bat` | `install.bat`'ın kurduklarını geri alır: sanal ortamı ve Python önbellek klasörlerini (`__pycache__`) siler. Silmeden önce onay ister. Proje dosyalarına, örneklere, ürettiğiniz haritalara ve sistemdeki Python'a dokunmaz. |

`.bat` dosyalarının ekrana yazdığı mesajlar İngilizcedir. `install.bat` ve `uninstall.bat` birer evet/hayır sorusu sorar: evet için **Y**, hayır için **N** tuşuna basın.

`run.bat` ve `test.bat` sanal ortam varsa onu kullanır. Sanal ortam yoksa sistemdeki Python'u dener; gerekli paketler orada da yoksa önce `install.bat` dosyasını çalıştırmanızı söyler.

**Neden sanal ortam?** Paketler yalnızca bu proje için, proje klasörünün içine kurulur. Böylece bilgisayardaki başka projelerin paket sürümleri değişmez, klasik `pygame` ile `pygame-ce` çakışmaz, yönetici izni gerekmez ve kurulum `uninstall.bat` ile iz bırakmadan geri alınır.

Projeyi tamamen kaldırmak için `uninstall.bat` çalıştırdıktan sonra proje klasörünü silmeniz yeterlidir.

Linux ve macOS'ta ya da komut satırını tercih ediyorsanız [Elle kurulum](#elle-kurulum) bölümüne bakın.

## Gereksinimler

| Ne | Gerekli mi | Ne için |
|---|---|---|
| **Python 3.9 veya üzeri** | Evet | Projenin dili (3.14 ile denenmiştir) |
| **NumPy** | Evet | Tüm görüntü işleme hesapları |
| **Pillow** | Evet | Görsel dosyalarını okuma ve yazma; arayüzde görselleri gösterme |
| **pygame-ce** | Yalnızca `--preview` için | Komut satırından açılan ışık önizleme penceresi |
| **tkinter** | Yalnızca arayüz için | Sekmeli masaüstü arayüzü. Windows ve macOS'ta Python ile birlikte gelir; Linux'ta `sudo apt install python3-tk` ile kurulur |
| **opencv-python** | Hayır (isteğe bağlı) | Yalnızca `verify_opencv.py` karşılaştırması; kurulu değilse o adım atlanır |

NumPy, Pillow ve pygame-ce `requirements.txt` ile kurulur. Aracı çalıştırmak için kamera, ekran kartı ya da internet bağlantısı gerekmez; internet yalnızca paketleri kurarken kullanılır.

`pygame-ce`, pygame'in topluluk sürümüdür ve kodda yine `import pygame` olarak kullanılır. Klasik `pygame` paketiyle aynı anda kurulmamalıdır; ikisi çakışır.

## Elle kurulum

Windows'ta `install.bat` bu adımları sizin yerinize yapar. Elle kurmak için:

```bash
git clone https://github.com/AhmetEnes2021/game-texture-tool.git
cd game-texture-tool/texture_tool_project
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

> Aşağıdaki tüm komutlar `texture_tool_project/` klasörünün içinden çalıştırılır. `install.bat` ile kurduysanız komutları çalıştırmadan önce o klasörde `.venv\Scripts\activate` yazarak sanal ortamı etkinleştirin.

## Arayüzle kullanım

Windows'ta `run.bat` dosyasına çift tıklayın ya da komut satırından:

```bash
python -m texture_tool.gui
```

Pencere açılınca örnek taş dokusu kendiliğinden yüklenir ve işlenir. Kendi görselinizi kullanmak için "Görsel seç…" düğmesine basın, parametreleri ayarlayıp "Haritaları üret" deyin, sonra "Klasöre kaydet…" ile çıktıları yazdırın.

**Arayüz dili.** Arayüz Türkçe ve İngilizce kullanılabilir. Dil, pencerenin sağ üst köşesindeki **Dil / Language** kutusundan seçilir; değişiklik hemen uygulanır ve yüklü görsel, üretilen haritalar, parametreler, test ve doğrulama sonuçları korunur. Açılışta sistem dili Türkçe ise Türkçe, değilse İngilizce seçilir. Dili komutla belirlemek için:

```bash
python -m texture_tool.gui --lang tr    # ya da: --lang en
```

Arayüz metinlerinin iki dildeki karşılıkları `texture_tool/i18n.py` dosyasında tutulur. Testlerin çıktısı gibi komut satırından gelen metinler her iki dilde de İngilizce görünür.

Aşağıdaki ekran görüntüleri İngilizce arayüzden alınmıştır; tabloda sekmelerin Türkçe adları kullanılır.

![İşlem Adımları sekmesi](docs/gui_pipeline_steps.png)

| Sekme | İçerik |
|---|---|
| 1. Haritalar | Görsel seçme, tüm parametreler, üretme, klasöre kaydetme; orijinal, height, normal ve AO yan yana |
| 2. İşlem Adımları | Her ara adımın görseli ve neden yapıldığı: gri tonlama, aydınlatma temizleme, eşitleme öncesi ve sonrası histogram, ölçekler, Sobel gx/gy, normal, AO |
| 3. Işık Önizleme | Fareyle ışığı gezdirme; 1–4 modları, 4 = sade doku ile haritalı hali yan yana |
| 4. Döşeme Kontrolü | Seçilen haritayı 2x2, 3x3 ya da 4x4 döşeyerek ek yeri kontrolü |
| 5. Testler | `test_operations.py` çalıştırılır, sonuçlar renkli gösterilir |
| 6. OpenCV Doğrulama | Doğruluk ve hız tabloları |
| 7. Unity'de Kullanım | Unity'ye aktarma adımları, normal map yönü, sınırlılıklar |

**Işık Önizleme sekmesi.** Fareyi görselin üstünde gezdirdikçe ışık fare yönünden gelir. Karşılaştırma modunda solda haritasız sade doku, sağda normal map ile aydınlatılmış ve height map'ten türetilen AO eklenmiş hali aynı ışık altında görünür:

![Işık Önizleme sekmesi](docs/gui_light_preview.png)

Arayüzde görüntü işleme yapılmaz; komut satırıyla aynı fonksiyonları çağırır ve sonuçları gösterir. Uzun süren işler arka planda çalıştığı için pencere donmaz. Haritalar üretilirken pencerenin ortasında bir kutu çıkar; yüzdeyi ve o an çalışan adımı (ör. "Aydınlatma temizleniyor") gösterir ve haritalar hazır olunca kaybolur. Yüzde, adımların tahmini maliyetine göre hesaplanır: sürenin büyük kısmı Gaussian bulanıklaştırmalarında geçtiği için her bulanıklaştırma kullanılan yönteme göre (kısa çekirdekte çekirdek boyuyla orantılı, FFT'de sabit) ağırlık alır ve uzun bir bulanıklaştırma sürerken de yüzde artmaya devam eder.

## Komut satırıyla kullanım

```bash
# Hazır örnek dokuyla deneme: output/ klasörüne stone_height.png, stone_normal.png, stone_ao.png yazar
python -m texture_tool examples/stone.png --tile --ao

# Kendi görselinizle (png, jpg ...)
python -m texture_tool path/brick.jpg --output-dir output

# Daha belirgin kabartma
python -m texture_tool input.png --strength 3.0

# Harcı açık renkli tuğla: harç çukur olsun diye yüksekliği ters çevir
python -m texture_tool brick.jpg --invert

# Unreal Engine için (DirectX tarzı normal map)
python -m texture_tool input.png --flip-y

# Haritaları üret, ardından pygame ışık önizleme penceresini aç
python -m texture_tool examples/stone.png --tile --preview

# Tüm seçenekleri listele
python -m texture_tool -h
```

**Çıktılar:** `<ad>_height.png` (gri), `<ad>_normal.png` (RGB) ve `--ao` verildiyse `<ad>_ao.png` (gri). Hepsi 8 bit PNG'dir ve girdiyle aynı boyuttadır. 512x512 bir görsel yaklaşık yarım saniyede, 1024x1024 bir görsel birkaç saniyede işlenir.

### Parametreler

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| `input` | (zorunlu) | Girdi görseli |
| `--output-dir` | `output` | Çıktıların yazılacağı klasör; yoksa oluşturulur |
| `--strength` | `2.0` | Normal map şiddeti; büyüdükçe eğimler dikleşir |
| `--invert` | kapalı | Yüksekliği ters çevirir (açık renk = çukur) |
| `--tile` | kapalı | Döşenebilir mod: filtrelerde kenar dolgusu `wrap` olur (kapalıyken `reflect`) |
| `--ao` | kapalı | Ambient occlusion haritasını da üretir |
| `--ao-sigma` | `8` | AO'da çevre ortalaması için bulanıklık genişliği |
| `--flip-y` | kapalı | Normal map'in yeşil kanalını çevirir (DirectX / Unreal) |
| `--remove-lighting` / `--no-remove-lighting` | açık | Fotoğraftaki geniş ölçekli ışık ve gölge gradyanını temizler |
| `--lighting-sigma` | büyük kenar / 16 | Bundan büyük ölçekli parlaklık değişimleri "ışık" sayılıp silinir |
| `--sigmas` | `1 4 12` | Çok ölçekli detay için bulanıklık sigmaları (ince, orta, geniş) |
| `--weights` | `0.5 0.3 0.2` | Her sigmanın ağırlığı; sigmalarla aynı sayıda olmalıdır |
| `--preview` | kapalı | Haritaları kaydettikten sonra pygame ışık önizleme penceresini açar |

### pygame ışık önizlemesi (`--preview`)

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

`examples/stone.png` telif sorunu olmasın diye kodla üretilmiş sentetik bir dokudur (Voronoi hücreleri ve bulanıklaştırılmış gürültü). Yeniden üretmek için:

```bash
python -m examples.generate_sample_texture
```

## Testler ve doğrulama

Windows'ta `test.bat` aşağıdaki iki adımı art arda çalıştırır.

### Testler

```bash
python test_operations.py
```

Sonunda `24/24 tests passed.` yazmalıdır. pytest kuruluysa `python -m pytest test_operations.py` de çalışır. Testler kamera ya da gerçek fotoğraf gerektirmez. Kontrol ettikleri:

- Gri tonlama ağırlıkları (saf kırmızı, yeşil, mavi)
- Hızlı konvolüsyonun, piksel piksel gezen çift döngülü basit bir referansla aynı sonucu vermesi
- Gaussian çekirdeğinin toplamının 1 ve simetrik olması; ayrılabilir uygulamanın tam 2D çekirdekle aynı sonucu vermesi
- Büyük sigma için kullanılan FFT yolunun, normal ve tile modunda doğrudan konvolüsyonla aynı sonucu vermesi
- Sobel'in dikey ve yatay kenarlarda beklenen gradyanı vermesi
- Düz yüzeyde normal map'in her yerde (128, 128, 255) olması; eğimli yüzeyde doğru yöne eğilmesi; `--flip-y` davranışı
- Tile modunda kenarların sürekli olması
- Histogram eşitlemenin değerleri 0–255'e yayması
- Aydınlatma temizlemenin ışık gradyanını silmesi, AO'nun çukurları karartması
- Önizlemedeki Lambert aydınlatması ve karşılaştırma hesabı
- Arayüzün ilerleme bildirimlerinin sonucu değiştirmemesi ve yüzdenin yalnızca artması
- 1024x1024 bir görselin kabul edilebilir sürede işlenmesi

### OpenCV ile doğrulama

```bash
python verify_opencv.py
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
| 512×512 | Gaussian σ=4 | 12 ms | 3.2 ms | 3.7x |
| 512×512 | Gaussian σ=32 | 14 ms | 27 ms | 0.52x |
| 512×512 | Sobel | 3.9 ms | 1.3 ms | 3.1x |
| 512×512 | Histogram eşitleme | 1.5 ms | 0.1 ms | 13x |
| 1024×1024 | Gaussian σ=4 | 47 ms | 12 ms | 3.9x |
| 1024×1024 | Gaussian σ=64 (aydınlatma temizleme) | 65 ms | 259 ms | 0.25x |
| 1024×1024 | Sobel | 15 ms | 4.7 ms | 3.1x |
| 1024×1024 | Histogram eşitleme | 5.7 ms | 0.7 ms | 8.7x |

Oran = bu projenin süresi / OpenCV süresi; 1'in altı bu projenin daha hızlı olduğu anlamına gelir. Sonuçlar aynıdır. OpenCV C++ ile yazılmış ve SIMD işlemci komutlarıyla optimize edilmiştir; bu proje NumPy kodudur. Büyük sigmada bu proje FFT kullandığı için (maliyeti çekirdek boyuyla büyümez) OpenCV'nin doğrudan toplamından daha hızlıdır. Küçük sigma, Sobel ve histogramda kalan fark NumPy'ın kendi sınırıdır (örneğin yalnızca `np.bincount` 2.5 ms sürer); bunu kapatmak C/SIMD kodu gerektirir. Hızlandırmaların açıklaması için aşağıdaki "Konvolüsyon nasıl hızlı?" bölümüne bakın.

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

**Konvolüsyon nasıl hızlı?** Pikseller tek tek gezilmez. Çekirdeğin her hücresi için görselin kaydırılmış bir kopyası o hücrenin ağırlığıyla çarpılıp toplanır. Böylece döngü yalnızca çekirdek hücreleri üzerinde döner (3×3 için 9 tur) ve her tur tek bir NumPy işlemidir. Gaussian ayrılabilir bir çekirdek olduğu için önce satırlara, sonra sütunlara 1D olarak uygulanır (k² yerine 2k işlem). Bunun üzerine şu hızlandırmalar yapılmıştır (hepsi elle yazılmış NumPy; sonuç değişmez, fark ~1e-13):

- **Simetrik çift toplama:** Gaussian çekirdeği simetriktir; merkeze aynı uzaklıktaki iki hücrenin ağırlığı eşittir. Bu iki kaydırılmış kopya önce toplanır, sonra tek kez çarpılır; çarpma sayısı yarıya iner. Ara sonuçlar için her adımda yeni dizi açılmaz, aynı tampon kullanılır.
- **Uzun çekirdekte FFT:** Çekirdek uzunluğu 31 ve üzerindeyse (yaklaşık σ ≥ 5) 1D konvolüsyon `np.fft` ile yapılır: konvolüsyon teoremine göre görüntüde konvolüsyon, frekans uzayında eleman eleman çarpmadır. Maliyeti çekirdek boyuna neredeyse bağlı değildir; aydınlatma temizlemedeki σ=64 bulanıklaştırma ~2 sn'den ~65 ms'ye iner. FFT dairesel çalıştığı için dolgulu satır en az kendi uzunluğunda bir FFT boyuyla dönüştürülür; böylece sarma etkisi yalnızca atılan kenara düşer ve tutulan kısım normal konvolüsyonla birebir aynıdır (tile modu dahil). FFT boyu, asal çarpanları yalnızca 2, 3 ve 5 olan en küçük uzunluk seçilir, çünkü FFT bu uzunluklarda en hızlıdır.
- **Ayrılabilir Sobel:** `SOBEL_X = [1, 2, 1]ᵀ × [−1, 0, 1]`, `SOBEL_Y = [1, 0, −1]ᵀ × [1, 2, 1]`. Her türev bir yumuşatma ve bir fark olarak, tek bir dolgulu kopyadan hesaplanır.
- **Histogram:** Değerler yalnızca bir kez yuvarlanır; girdi zaten uint8 ise doğrudan kullanılır.

**Konvolüsyon tanımı.** Kodda çekirdek ters çevrilmez; matematikte buna korelasyon denir ve OpenCV `filter2D` de aynı şekilde çalışır. Gaussian ve kutu çekirdekleri simetrik olduğu için sonuç değişmez. Sobel çekirdekleri bu tanıma göre `gx = sağ − sol` ve `gy = üst − alt` verecek şekilde yazılmıştır.

**Tile modu.** Kenar dolgusu `wrap` olduğunda sağdan taşan çekirdek soldaki piksellere bakar. Doku bir halka gibi işlendiği için yan yana dizildiğinde ek yeri oluşmaz. Testler bunu "önce kaydırıp işlemek = işleyip kaydırmak" eşitliğiyle doğrular.

Koddaki her fonksiyonun başında ne yaptığını ve nedenini anlatan kısa bir açıklama (İngilizce) vardır.

## Kullanılanlar ve nedenleri

| Ne | Ne için kullanıldı | Neden |
|---|---|---|
| **Python 3** | Projenin dili | Dersin dili; NumPy ile dizi işlemleri kısa ve okunaklı yazılır |
| **NumPy** | Tüm görüntü işleme ve aydınlatma hesapları | Görsel bir sayı dizisidir; NumPy bu diziler üzerinde piksel döngüsü yazmadan, tek seferde işlem yapmayı sağlar |
| **Pillow** | Görsel dosyalarını okuma ve yazma; arayüzde görselleri pencereye aktarma | PNG/JPG açıp kaydetmek için; görüntü işleme algoritmalarında kullanılmaz |
| **pygame-ce** | `--preview` ile açılan ışık önizleme penceresi | Her karede yeniden hesaplanan görüntüyü hızlıca ekrana çizmek için. Klasik `pygame`'in yeni Python sürümleri için hazır paketi olmadığından topluluk sürümü kullanıldı |
| **tkinter** (Python ile gelir) | Sekmeli masaüstü arayüzü | Ek kurulum gerektirmez; sekme, tablo ve dosya seçme pencereleri hazır gelir |
| **argparse** (Python ile gelir) | Komut satırı parametreleri | Ek kurulum gerektirmez, `-h` yardımını kendisi üretir |
| **threading, queue** (Python ile gelir) | Arayüzde uzun işleri arka planda çalıştırma | Harita üretirken ya da test çalışırken pencere donmasın diye |
| **OpenCV** (isteğe bağlı) | Yalnızca `verify_opencv.py` | Elle yazılan işlemlerin doğruluğunu bağımsız bir kaynakla karşılaştırmak için |
| **Windows .bat dosyaları** | Kurulum, çalıştırma, test ve kaldırma | Komut satırı bilmeyen biri projeyi çift tıklayarak kurup çalıştırabilsin diye |

**Ana kodda bilerek kullanılmayanlar:** OpenCV, SciPy ve scikit-image. Dersin amacı algoritmaların nasıl çalıştığını göstermek olduğu için `cv2.Sobel` ya da `cv2.GaussianBlur` gibi hazır fonksiyonlar yerine hepsi elle yazıldı.

**Tasarım tercihleri:**

- **Küçük ve saf fonksiyonlar:** Her fonksiyon bir dizi alır, yeni bir dizi döndürür; sınıf hiyerarşisi yoktur. Böylece her adım tek başına test edilebilir ve anlatılabilir.
- **Tek hesap kodu:** Komut satırı ve arayüz aynı fonksiyonları çağırır; arayüz yalnızca sonuçları gösterir.
- **Y ekseni yukarı:** Sobel'de gy "üst − alt" olarak hesaplanır, çünkü Unity ve Godot'un beklediği OpenGL tarzı normal map'lerde yeşil kanal yukarıyı gösterir.
- **Kenar dolgusu:** Normalde `reflect`, tile modunda `wrap`.
- **Dil:** Kodun tamamı İngilizcedir: dosya adları, fonksiyon ve değişken adları, açıklamalar, komut satırı seçenekleri ve komut penceresine yazılan tüm mesajlar. Türkçe metin yalnızca arayüzün çeviri verisi olarak `i18n.py` içinde bulunur; arayüz Türkçe ve İngilizce arasında çalışırken değiştirilebilir.

## Proje yapısı

```
game-texture-tool/
├── README.md
├── install.bat                    Windows: sanal ortamı kurar, paketleri yükler
├── run.bat                        Windows: arayüzü açar
├── test.bat                       Windows: testleri ve OpenCV karşılaştırmasını çalıştırır
├── uninstall.bat                  Windows: sanal ortamı ve önbelleği siler
├── docs/                          README'deki arayüz ekran görüntüleri
└── texture_tool_project/
    ├── requirements.txt           numpy, pillow, pygame-ce
    ├── test_operations.py         Testler
    ├── verify_opencv.py           OpenCV ile doğruluk ve hız karşılaştırması
    ├── texture_tool/
    │   ├── operations.py          Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian, yüksek geçiren filtre, Sobel
    │   ├── maps.py                Height map, normal map, ambient occlusion
    │   ├── preview.py             Lambert aydınlatma hesapları ve pygame önizleme penceresi
    │   ├── gui.py                 Sekmeli masaüstü arayüzü (tkinter)
    │   ├── i18n.py                Arayüz metinleri (İngilizce ve Türkçe)
    │   └── __main__.py            Komut satırı arayüzü
    └── examples/
        ├── generate_sample_texture.py   Sentetik taş dokusunu üreten betik
        ├── stone.png                    Örnek girdi
        └── output/                      Örnek çıktılar (height, normal, AO)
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

Unity ve Godot **OpenGL tarzı** (yeşil = yukarı) normal map bekler; varsayılan çıktı doğrudur. **Unreal Engine** DirectX tarzı beklediği için `--flip-y` kullanın (arayüzde "Y ters (DirectX / Unreal)" seçeneği).

## Sınırlılıklar

- **Tek fotoğraftan gerçek derinlik çıkmaz.** Araç parlaklığı yükseklik gibi yorumlar: açık renk yüksek, koyu renk çukur kabul edilir. Bu, dokuların çoğunda işe yarayan bir varsayımdır, ölçüm değildir.
- **Renk ile yükseklik her zaman uyuşmaz.** Açık renk harç, koyu lekeli taş ya da ahşaptaki koyu damarlar yanlış yükseklik verir. `--invert` yalnızca bütün görseli çevirebilir.
- **Gömülü gölgeler** (fotoğraf çekilirken düşen sert gölgeler) çukur gibi algılanır. Aydınlatma temizleme yalnızca geniş ölçekli gradyanları siler, keskin gölgeleri silemez.
- **Siluet düz kalır.** Normal ve parallax yalnızca ışığı değiştirir; geometri değişmediği için kenardan bakınca yüzey yine düzdür.
- AO basit bir yaklaşımdır; ışın tabanlı gerçek ortam gölgesi hesaplamaz.

Önceki proje olan el jesti oyunu bu depodan kaldırılmış, `arsiv/el-jest-oyunu` dalında arşivlenmiştir.

---

# English

Final project for a Digital Image Analysis course. A Python tool that generates a **height map**, a **normal map** and an optional **ambient occlusion (AO)** map from a photo of a material such as stone, brick or wood. The outputs can be used directly in game engines such as Unity, Godot and Unreal.

Every image processing step (grayscale conversion, histogram equalization, convolution, Gaussian blur, Sobel) is **written by hand with NumPy**; the main code does not use OpenCV, SciPy or scikit-image.

## Contents

- [Features](#features)
- [Quick start (Windows)](#quick-start-windows)
- [Requirements](#requirements)
- [Manual installation](#manual-installation)
- [Using the interface](#using-the-interface)
- [Using the command line](#using-the-command-line)
- [Tests and verification](#tests-and-verification)
- [How it works](#how-it-works)
- [What was used and why](#what-was-used-and-why)
- [Project structure](#project-structure)
- [Using the maps in Unity](#using-the-maps-in-unity)
- [Limitations](#limitations)

## Features

- **Height map:** built with grayscale conversion, lighting removal, histogram equalization and multi-scale detail.
- **Normal map:** computed from the height map with Sobel; OpenGL style (Unity, Godot) or DirectX style (Unreal) output.
- **Ambient occlusion:** a simple occlusion map derived from the height map.
- **Tileable mode:** no visible seam when the texture is repeated side by side.
- **Tabbed desktop interface:** map generation, an image for every pipeline step, light preview, tiling check, tests and verification in one window.
- **English / Turkish interface:** the interface language can be changed from the box at the top right of the window while the program is running.
- **Light preview:** move the mouse to move the light and see what the normal map does to the texture; compares the plain texture with the mapped one side by side.
- **Command-line tool:** generates the maps with a single command and can be used in scripts.
- **Tests and OpenCV verification:** the hand-written operations are checked both by tests and by comparison against OpenCV.

## Quick start (Windows)

To install and run without typing commands, double-click the `.bat` files in the repository root. [Python 3.9 or newer](https://www.python.org/downloads/) must be installed first; tick "Add python.exe to PATH" in the Python installer.

1. Download the repository: on GitHub use **Code → Download ZIP** and extract it, or run `git clone https://github.com/AhmetEnes2021/game-texture-tool.git`.
2. Double-click **`install.bat`**. This is done once.
3. Double-click **`run.bat`**; the interface opens.

| File | What it does |
|---|---|
| `install.bat` | Creates a virtual environment for this project (`texture_tool_project\.venv`) and installs the packages in `requirements.txt` (numpy, pillow, pygame-ce) into it. It does not touch the Python packages installed on the system. It asks whether to install OpenCV as well. Needs an internet connection. Safe to run again. |
| `run.bat` | Opens the tabbed interface. The black console window stays open until the interface is closed; if something fails, the message appears there. |
| `test.bat` | Runs the tests and the OpenCV comparison and shows the results. The comparison is skipped if OpenCV is not installed. |
| `uninstall.bat` | Undoes what `install.bat` did: deletes the virtual environment and Python's cache folders (`__pycache__`). Asks for confirmation first. It does not touch the project files, the examples, the maps you generated or the system Python. |

The `.bat` files print their messages in English. `install.bat` and `uninstall.bat` ask one yes/no question each: press **Y** for yes, **N** for no.

`run.bat` and `test.bat` use the virtual environment if it exists. Otherwise they try the system Python; if the required packages are missing there too, they tell you to run `install.bat` first.

**Why a virtual environment?** The packages are installed only for this project, inside the project folder. Package versions used by other projects on the computer are not changed, classic `pygame` and `pygame-ce` cannot clash, no administrator rights are needed, and `uninstall.bat` removes the installation without leaving anything behind.

To remove the project completely, run `uninstall.bat` and then delete the project folder.

On Linux and macOS, or if you prefer the command line, see [Manual installation](#manual-installation).

## Requirements

| What | Required | Used for |
|---|---|---|
| **Python 3.9 or newer** | Yes | The language of the project (tested with 3.14) |
| **NumPy** | Yes | All image processing computations |
| **Pillow** | Yes | Reading and writing image files; showing images in the interface |
| **pygame-ce** | Only for `--preview` | The light preview window opened from the command line |
| **tkinter** | Only for the interface | The tabbed desktop interface. Ships with Python on Windows and macOS; on Linux install it with `sudo apt install python3-tk` |
| **opencv-python** | No (optional) | Only the `verify_opencv.py` comparison; that step is skipped if it is not installed |

NumPy, Pillow and pygame-ce are installed from `requirements.txt`. Running the tool needs no camera, graphics card or internet connection; the internet is used only while installing the packages.

`pygame-ce` is the community edition of pygame and is still imported as `import pygame`. It must not be installed together with the classic `pygame` package; the two clash.

## Manual installation

On Windows, `install.bat` does these steps for you. To install by hand:

```bash
git clone https://github.com/AhmetEnes2021/game-texture-tool.git
cd game-texture-tool/texture_tool_project
pip install -r requirements.txt
```

To install the packages for this project only instead of system-wide, create a virtual environment before running `pip install`:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS
```

To run the OpenCV comparison as well:

```bash
pip install opencv-python
```

> All commands below are run from inside the `texture_tool_project/` folder. If you installed with `install.bat`, activate the virtual environment first by typing `.venv\Scripts\activate` in that folder.

## Using the interface

On Windows double-click `run.bat`, or from the command line:

```bash
python -m texture_tool.gui
```

When the window opens, the sample stone texture is loaded and processed automatically. To use your own image, press "Choose image…", adjust the parameters, press "Generate maps", then write the outputs with "Save to folder…".

**Interface language.** The interface is available in English and Turkish. The language is chosen from the **Language / Dil** box in the top right corner of the window; the change is applied immediately and the loaded image, the generated maps, the parameters and the test and verification results are kept. At startup Turkish is selected if the system language is Turkish, otherwise English. To set the language from the command line:

```bash
python -m texture_tool.gui --lang en    # or: --lang tr
```

The interface texts of both languages are kept in `texture_tool/i18n.py`. Text that comes from the command line, such as the output of the tests, is shown in English in both languages.

![Pipeline steps tab](docs/gui_pipeline_steps.png)

| Tab | Contents |
|---|---|
| 1. Maps | Image selection, all parameters, generate, save to folder; original, height, normal and AO side by side |
| 2. Pipeline Steps | An image for every intermediate step and why it is done: grayscale, lighting removal, histogram before and after equalization, scales, Sobel gx/gy, normal, AO |
| 3. Light Preview | Move the light with the mouse; modes 1–4, 4 = plain texture next to the mapped one |
| 4. Tiling Check | Tiles the selected map 2x2, 3x3 or 4x4 to check for seams |
| 5. Tests | Runs `test_operations.py` and shows the results in color |
| 6. OpenCV Verification | Accuracy and speed tables |
| 7. Using in Unity | Import steps for Unity, normal map direction, limitations |

**Light preview tab.** As you move the mouse over the image, the light comes from the direction of the mouse. In comparison mode the left side shows the plain texture without maps, and the right side shows it lit with the normal map plus the AO derived from the height map, both under the same light:

![Light preview tab](docs/gui_light_preview.png)

The interface does no image processing of its own; it calls the same functions as the command line and displays the results. Long-running work runs in the background, so the window does not freeze. While the maps are generated, a box in the middle of the window shows the percentage and the step that is running (e.g. "Removing lighting"), and disappears when the maps are ready. The percentage is based on the estimated cost of each step: most of the time is spent in Gaussian blurs, so each blur is weighted by the method it uses (in proportion to the kernel size for a short kernel, a fixed amount for the FFT), and the percentage keeps rising while a long blur is running.

## Using the command line

```bash
# Try it with the bundled sample: writes stone_height.png, stone_normal.png, stone_ao.png into output/
python -m texture_tool examples/stone.png --tile --ao

# With your own image (png, jpg ...)
python -m texture_tool path/brick.jpg --output-dir output

# Stronger relief
python -m texture_tool input.png --strength 3.0

# Brick with light-colored mortar: invert the height so the mortar becomes the low part
python -m texture_tool brick.jpg --invert

# For Unreal Engine (DirectX-style normal map)
python -m texture_tool input.png --flip-y

# Generate the maps, then open the pygame light preview window
python -m texture_tool examples/stone.png --tile --preview

# List all options
python -m texture_tool -h
```

**Outputs:** `<name>_height.png` (grayscale), `<name>_normal.png` (RGB) and, with `--ao`, `<name>_ao.png` (grayscale). All are 8-bit PNG files with the same size as the input. A 512x512 image takes about half a second, a 1024x1024 image a few seconds.

### Options

| Option | Default | Description |
|---|---|---|
| `input` | (required) | Input image |
| `--output-dir` | `output` | Folder the outputs are written to; created if missing |
| `--strength` | `2.0` | Normal map strength; larger values make slopes steeper |
| `--invert` | off | Inverts the height (light color = low) |
| `--tile` | off | Tileable mode: filters pad the edges with `wrap` (`reflect` when off) |
| `--ao` | off | Also generates the ambient occlusion map |
| `--ao-sigma` | `8` | Blur width used for the neighborhood average in AO |
| `--flip-y` | off | Flips the green channel of the normal map (DirectX / Unreal) |
| `--remove-lighting` / `--no-remove-lighting` | on | Removes the large-scale light and shadow gradient of the photo |
| `--lighting-sigma` | longer side / 16 | Brightness changes larger than this scale are treated as lighting and removed |
| `--sigmas` | `1 4 12` | Blur sigmas for multi-scale detail (fine, medium, coarse) |
| `--weights` | `0.5 0.3 0.2` | Weight of each sigma; must have as many values as the sigmas |
| `--preview` | off | Opens the pygame light preview window after saving the maps |

### pygame light preview (`--preview`)

The same view as the Light preview tab of the interface, in a separate window.

| Key | View |
|---|---|
| `1` | Texture × lighting |
| `2` | Normal map only |
| `3` | Height map only |
| `4` | Comparison: plain texture on the left, mapped texture on the right (the window widens) |
| `ESC` | Quit |

The light direction is computed from the mouse position: with the mouse at the center of the main area the light comes from straight above, and it tilts toward horizontal as the mouse moves to the edge. If no window can be opened because there is no display, the program does not crash; it prints a message and exits, and the maps are still saved.

### Regenerating the sample texture

`examples/stone.png` is a synthetic texture generated by code (Voronoi cells and blurred noise) so that there are no copyright concerns. To regenerate it:

```bash
python -m examples.generate_sample_texture
```

## Tests and verification

On Windows, `test.bat` runs the two steps below one after the other.

### Tests

```bash
python test_operations.py
```

The last line should read `24/24 tests passed.` If pytest is installed, `python -m pytest test_operations.py` works too. The tests need no camera and no real photo. They check:

- The grayscale weights (pure red, green, blue)
- That the fast convolution gives the same result as a simple double-loop reference that visits every pixel
- That the Gaussian kernel sums to 1 and is symmetric; that the separable implementation matches the full 2D kernel
- That the FFT path used for a large sigma gives the same result as the direct convolution, in normal and tile mode
- That Sobel gives the expected gradient on vertical and horizontal edges
- That the normal map is (128, 128, 255) everywhere on a flat surface; that it tilts the right way on a slope; the `--flip-y` behavior
- That edges are continuous in tile mode
- That histogram equalization spreads the values over 0–255
- That lighting removal removes a light gradient and that AO darkens pits
- The Lambert lighting and the comparison computation of the preview
- That the progress reports used by the interface do not change the result and only grow
- That a 1024x1024 image is processed in acceptable time

### Verification against OpenCV

```bash
python verify_opencv.py
```

To answer "does this work correctly?" with an independent source, the hand-written operations are compared against OpenCV's built-in functions on the same input. OpenCV is used only in this file; it is not in the main code or in `requirements.txt`. If `opencv-python` is not installed, the script does not fail; it skips the comparison.

Results with OpenCV 5.1.0 (256x256 random image):

| Operation | OpenCV counterpart | Largest difference |
|---|---|---|
| Grayscale | `cvtColor(RGB2GRAY)` | 2.4e-05 (OpenCV computes in float32 precision) |
| Convolution (reflect) | `filter2D` | 0 |
| Convolution (wrap) | `copyMakeBorder(WRAP)` + `filter2D` | 0 |
| Gaussian (σ = 1, 4, 12) | `GaussianBlur` | 2e-13 |
| Sobel | `Sobel(ksize=3)` | 2e-13 |
| Histogram equalization | `equalizeHist` | 0 |

Differences around 1e-13 are floating-point rounding caused by the order of additions. Notes on two of the comparisons:

- **Sobel:** In OpenCV the y axis is positive downward. This project takes up as positive for OpenGL-style normal maps, so our gy is exactly the negative of OpenCV's.
- **Wrap convolution:** `filter2D` does not support `BORDER_WRAP` padding. The image is therefore wrap-padded with `copyMakeBorder` first and filtered afterwards.

Speed comparison (same machine, best of 3 runs; times will differ on another computer):

| Size | Operation | This project | OpenCV | Ratio |
|---|---|---|---|---|
| 512×512 | Gaussian σ=4 | 12 ms | 3.2 ms | 3.7x |
| 512×512 | Gaussian σ=32 | 14 ms | 27 ms | 0.52x |
| 512×512 | Sobel | 3.9 ms | 1.3 ms | 3.1x |
| 512×512 | Histogram equalization | 1.5 ms | 0.1 ms | 13x |
| 1024×1024 | Gaussian σ=4 | 47 ms | 12 ms | 3.9x |
| 1024×1024 | Gaussian σ=64 (lighting removal) | 65 ms | 259 ms | 0.25x |
| 1024×1024 | Sobel | 15 ms | 4.7 ms | 3.1x |
| 1024×1024 | Histogram equalization | 5.7 ms | 0.7 ms | 8.7x |

Ratio = this project's time / OpenCV's time; below 1 means this project is faster. The results are the same. OpenCV is written in C++ and optimized with SIMD processor instructions; this project is NumPy code. For a large sigma this project uses the FFT, whose cost does not grow with the kernel size, so there it is faster than OpenCV's direct sum. The gap that remains for a small sigma, Sobel and the histogram is NumPy's own limit (`np.bincount` alone takes 2.5 ms, for example); closing it would need C/SIMD code. See "How is the convolution fast?" below for an explanation of the speed-ups.

## How it works

The tool assumes that "light is high, dark is low", turns the brightness of the photo into height, and then computes surface slopes from that height.

1. **Grayscale** (`0.299R + 0.587G + 0.114B`): Height is a single number, so color is reduced to one brightness channel. The weights come from the eye being more sensitive to green.
2. **Lighting removal** (image − wide Gaussian blur of the image + mean): The slowly varying part is subtracted so that the large-scale light gradient of the photo is not mistaken for height; only the texture remains. This is a high-pass filter.
3. **Histogram equalization**: Brightness values squeezed into a narrow range are spread over 0–255 using the cumulative histogram (CDF), which makes height differences stand out.
4. **Multi-scale detail**: Versions blurred with different sigmas are added with weights. A small sigma carries the fine roughness, a large sigma the overall shape of the stone. The result is scaled to 0–1; this is the height map.
5. **Sobel** (gx, gy): The slope at every pixel of the height map is computed. The Sobel kernel combines a difference (derivative) with 1-2-1 smoothing in the perpendicular direction, so it is more robust to noise than a plain difference.
6. **Normal computation**: `n = normalize(−gx·strength, −gy·strength, 1)`. If the surface rises to the right, the normal tilts to the left, hence the minus sign. For the color, `(n·0.5 + 0.5)·255` is applied; a flat surface becomes the (128, 128, 255) blue.
7. **Ambient occlusion** (optional): The positive part of `blurred − height` is normalized. Pixels lower than the average of their surroundings are in a pit and receive less ambient light.

**How is the light preview computed?** Lambert lighting is applied to every pixel: `brightness = max(0, n · L)`, where `n` is the surface normal read from the normal map and `L` is the light direction computed from the mouse position. The computation is done for all pixels with a single NumPy operation.

**How is the convolution fast?** Pixels are not visited one by one. For each cell of the kernel, a shifted copy of the image is multiplied by that cell's weight and added up. The loop therefore runs over the kernel cells only (9 iterations for 3×3), and each iteration is a single NumPy operation. Because the Gaussian kernel is separable, it is applied in 1D to the rows first and then to the columns (2k operations instead of k²). On top of this, the following speed-ups are used (all hand-written NumPy; the result does not change, the difference is ~1e-13):

- **Symmetric pair sum:** The Gaussian kernel is symmetric; two cells at the same distance from the center have the same weight. Their two shifted copies are added first and multiplied only once, which halves the number of multiplications. Intermediate results reuse the same buffer instead of allocating a new array at every step.
- **FFT for a long kernel:** When the kernel is 31 or more long (about σ ≥ 5), the 1D convolution is done with `np.fft`: by the convolution theorem, convolution in the image is element-wise multiplication in the frequency domain. Its cost hardly depends on the kernel size; the σ=64 blur of lighting removal drops from ~2 s to ~65 ms. Because the FFT is circular, each padded row is transformed with an FFT length at least as long as the row, so the wrap-around only touches the discarded border and the kept part is exactly the ordinary convolution (tile mode included). The FFT length is the smallest length whose only prime factors are 2, 3 and 5, because the FFT is fastest for such lengths.
- **Separable Sobel:** `SOBEL_X = [1, 2, 1]ᵀ × [−1, 0, 1]`, `SOBEL_Y = [1, 0, −1]ᵀ × [1, 2, 1]`. Each derivative is computed as one smoothing and one difference, from a single padded copy.
- **Histogram:** Values are rounded only once; uint8 input is used as it is.

**Definition of convolution.** The kernel is not flipped in the code; mathematically this is called correlation, and OpenCV's `filter2D` works the same way. The result is unchanged for the Gaussian and box kernels because they are symmetric. The Sobel kernels are written for this definition so that `gx = right − left` and `gy = top − bottom`.

**Tile mode.** With `wrap` padding, a kernel that runs past the right edge looks at the pixels on the left. The texture is processed as a ring, so no seam appears when it is repeated. The tests verify this with the equality "shift then process = process then shift".

Every function in the code starts with a short comment that says what it does and why.

## What was used and why

| What | Used for | Why |
|---|---|---|
| **Python 3** | The language of the project | The language of the course; array operations are short and readable with NumPy |
| **NumPy** | All image processing and lighting computations | An image is an array of numbers; NumPy operates on whole arrays at once without writing pixel loops |
| **Pillow** | Reading and writing image files; passing images to the interface window | To open and save PNG/JPG; not used in the image processing algorithms |
| **pygame-ce** | The light preview window opened with `--preview` | To draw an image that is recomputed every frame quickly. The community edition was used because classic `pygame` has no ready-made package for recent Python versions |
| **tkinter** (ships with Python) | The tabbed desktop interface | Needs no extra installation; tabs, tables and file dialogs are built in |
| **argparse** (ships with Python) | Command-line options | Needs no extra installation and generates the `-h` help itself |
| **threading, queue** (ship with Python) | Running long work in the background in the interface | So the window does not freeze while maps are generated or tests run |
| **OpenCV** (optional) | Only `verify_opencv.py` | To compare the hand-written operations against an independent source |
| **Windows .bat files** | Install, run, test and uninstall | So that someone who does not use the command line can install and run the project by double-clicking |

**Deliberately not used in the main code:** OpenCV, SciPy and scikit-image. The aim of the course is to show how the algorithms work, so everything is written by hand instead of calling ready-made functions such as `cv2.Sobel` or `cv2.GaussianBlur`.

**Design choices:**

- **Small, pure functions:** Each function takes an array and returns a new array; there is no class hierarchy. Each step can be tested and explained on its own.
- **One implementation of the computations:** The command line and the interface call the same functions; the interface only displays results.
- **Y axis up:** In Sobel, gy is computed as "top − bottom", because in the OpenGL-style normal maps expected by Unity and Godot the green channel points up.
- **Edge padding:** `reflect` normally, `wrap` in tile mode.
- **Language:** All of the code is in English: file names, function and variable names, comments, command-line options and every message printed to the console. Turkish text exists only in `i18n.py`, as translation data for the interface, which can be switched between English and Turkish while it is running.

## Project structure

```
game-texture-tool/
├── README.md
├── install.bat                    Windows: creates the virtual environment, installs the packages
├── run.bat                        Windows: opens the interface
├── test.bat                       Windows: runs the tests and the OpenCV comparison
├── uninstall.bat                  Windows: deletes the virtual environment and the cache
├── docs/                          Interface screenshots used in this README
└── texture_tool_project/
    ├── requirements.txt           numpy, pillow, pygame-ce
    ├── test_operations.py         Tests
    ├── verify_opencv.py           Accuracy and speed comparison against OpenCV
    ├── texture_tool/
    │   ├── operations.py          Grayscale, histogram equalization, convolution, Gaussian, high-pass filter, Sobel
    │   ├── maps.py                Height map, normal map, ambient occlusion
    │   ├── preview.py             Lambert lighting computations and the pygame preview window
    │   ├── gui.py                 Tabbed desktop interface (tkinter)
    │   ├── i18n.py                Interface texts (English and Turkish)
    │   └── __main__.py            Command-line interface
    └── examples/
        ├── generate_sample_texture.py   Script that generates the synthetic stone texture
        ├── stone.png                    Sample input
        └── output/                      Sample outputs (height, normal, AO)
```

## Using the maps in Unity

1. **Normal map**: Select `<name>_normal.png`, set **Texture Type = Normal map** in the Inspector and press Apply.
2. **Height map**: For `<name>_height.png`, **untick sRGB (Color Texture)**; it is data, not a color.
3. **AO** (if generated): sRGB must be off here as well.
4. In the material (Built-in **Standard** or URP/HDRP **Lit** shader):
   - Albedo / Base Map → the original texture
   - **Normal Map** → `_normal.png`
   - **Height Map** → `_height.png`; start with a parallax value of about **0.02**, larger values cause distortion.
   - Occlusion → `_ao.png`
5. If the texture will repeat, run the tool in tile mode and increase Tiling in the material.

Unity and Godot expect **OpenGL-style** (green = up) normal maps; the default output is correct. **Unreal Engine** expects DirectX style, so use `--flip-y` (the "Flip Y (DirectX / Unreal)" option in the interface).

## Limitations

- **A single photo does not give real depth.** The tool interprets brightness as height: light is taken as high, dark as low. This is an assumption that works for most textures, not a measurement.
- **Color and height do not always agree.** Light-colored mortar, a stone with dark stains or the dark grain of wood give the wrong height. `--invert` can only invert the whole image.
- **Baked-in shadows** (hard shadows that fell when the photo was taken) are read as pits. Lighting removal only removes large-scale gradients, not sharp shadows.
- **The silhouette stays flat.** Normal and parallax mapping only change the lighting; the geometry does not change, so the surface is still flat when viewed from the side.
- AO is a simple approximation; it does not compute real ray-based ambient occlusion.

The previous project, a hand-gesture game, has been removed from this repository and archived in the `arsiv/el-jest-oyunu` branch.
