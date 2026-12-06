# Oyun Doku Aracı

Dijital Görüntü Çözümleme dersi final projesi. Taş, tuğla, ahşap gibi bir materyal fotoğrafından **height map**, **normal map** ve isteğe bağlı **ambient occlusion (AO)** haritası üreten bir Python komut satırı aracıdır. Çıktılar Unity, Godot ve Unreal gibi oyun motorlarında doğrudan kullanılabilir.

Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian bulanıklaştırma ve Sobel gibi görüntü işleme adımlarının tamamı **NumPy ile elle yazılmıştır**; OpenCV, SciPy ya da scikit-image kullanılmaz.

| Girdi | Height map | Normal map | Ambient occlusion |
|---|---|---|---|
| ![Girdi](doku_araci_projesi/ornekler/tas.png) | ![Height](doku_araci_projesi/ornekler/cikti/tas_height.png) | ![Normal](doku_araci_projesi/ornekler/cikti/tas_normal.png) | ![AO](doku_araci_projesi/ornekler/cikti/tas_ao.png) |

> **Bu dal hakkında:** `doku-araci` dalı projenin ilk aşamasını içerir: görüntü işleme çekirdeği ve komut satırı aracı. Işık önizlemesi gibi sonraki eklemeler bu dalda yoktur; projenin güncel hali `main` dalındadır. Bu README yalnızca bu dalda bulunanları anlatır.

## Bu dalda neler var

| Yol | İçerik |
|---|---|
| `doku_araci_projesi/doku_araci/islemler.py` | Elle yazılmış temel işlemler: gri tonlama, histogram ve histogram eşitleme, 2D konvolüsyon, Gaussian çekirdek ve bulanıklaştırma, yüksek geçiren filtre, Sobel |
| `doku_araci_projesi/doku_araci/haritalar.py` | Height map, normal map ve ambient occlusion üretimi |
| `doku_araci_projesi/doku_araci/__main__.py` | Komut satırı arayüzü (`python -m doku_araci`) |
| `doku_araci_projesi/test_islemler.py` | 20 test; kamera ya da gerçek fotoğraf gerektirmez |
| `doku_araci_projesi/ornekler/` | Sentetik taş dokusu (`tas.png`), onu üreten betik ve örnek çıktılar (`cikti/`) |
| `doku_araci_projesi/requirements.txt` | Doku aracının bağımlılıkları |
| `doku_araci_projesi/README.md` | İşlem hattının ve Unity kullanımının ayrıntılı anlatımı |
| `el_maskesi.py`, `jest.py`, `oyun.py`, `oyun_kupkacis.py`, `test_oyun.py`, `requirements.txt` | Önceki proje olan el jesti oyununun dosyaları ([aşağıya bakın](#bu-daldaki-eski-el-jesti-oyunu-dosyaları)) |

## Gereksinimler

- **Python 3.9 veya üzeri** (3.14 ile denenmiştir)
- **NumPy** ve **Pillow** (`requirements.txt` ile kurulur)

Başka bir şey gerekmez: kamera, ekran kartı ya da internet bağlantısı kullanılmaz.

## Kurulum

```bash
git clone https://github.com/AhmetEnes2021/doku-araci.git
cd doku-araci
git switch doku-araci

cd doku_araci_projesi
pip install -r requirements.txt
```

Paketleri sisteme değil de projeye özel kurmak isterseniz `pip install` komutundan önce bir sanal ortam açın:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux / macOS
```

## Çalıştırma

Tüm komutlar `doku_araci_projesi/` klasörünün içinden çalıştırılır.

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

### Örnek dokuyu yeniden üretme

`ornekler/tas.png` telif sorunu olmasın diye kodla üretilmiş sentetik bir dokudur (Voronoi hücreleri ve bulanıklaştırılmış gürültü). Yeniden üretmek için:

```bash
python -m ornekler.ornek_doku_uret
```

### Testler

```bash
python test_islemler.py
```

Sonunda `20/20 test geçti.` yazmalıdır. pytest kuruluysa `python -m pytest test_islemler.py` de çalışır. Testlerin kontrol ettikleri:

- Gri tonlama ağırlıkları (saf kırmızı, yeşil, mavi)
- Hızlı konvolüsyonun, piksel piksel gezen çift döngülü basit bir referansla aynı sonucu vermesi
- Gaussian çekirdeğinin toplamının 1 ve simetrik olması; ayrılabilir uygulamanın tam 2D çekirdekle aynı sonucu vermesi
- Sobel'in dikey ve yatay kenarlarda beklenen gradyanı vermesi
- Düz yüzeyde normal map'in her yerde (128, 128, 255) olması; eğimli yüzeyde doğru yöne eğilmesi; `--y-ters` davranışı
- Tile modunda kenarların sürekli olması
- Histogram eşitlemenin değerleri 0–255'e yayması
- Aydınlatma temizlemenin ışık gradyanını silmesi, AO'nun çukurları karartması
- 1024x1024 bir görselin kabul edilebilir sürede işlenmesi

## Nasıl çalışır

Araç, "açık renk yüksek, koyu renk çukurdur" varsayımıyla fotoğrafın parlaklığını yüksekliğe çevirir, sonra bu yükseklikten yüzey eğimlerini hesaplar.

1. **Gri tonlama** (`0.299R + 0.587G + 0.114B`): Yükseklik tek bir sayı olduğu için renk tek kanala indirilir.
2. **Aydınlatma temizleme** (görsel − geniş Gaussian bulanık hali + ortalama): Fotoğraftaki yavaş değişen ışık gradyanı yükseklik sanılmasın diye çıkarılır.
3. **Histogram eşitleme**: Dar bir aralığa sıkışmış parlaklıklar birikimli histogramla 0–255'e yayılır; yükseklik farkları belirginleşir.
4. **Çok ölçekli detay**: Farklı sigmalarla bulanıklaştırılmış sürümler ağırlıklı toplanır. Küçük sigma ince pürüzü, büyük sigma genel şekli taşır. Sonuç height map'tir.
5. **Sobel**: Height map'in her pikselindeki yatay (gx) ve dikey (gy) eğim hesaplanır.
6. **Normal hesabı**: `n = normalize(−gx·şiddet, −gy·şiddet, 1)`, renk için `(n·0.5 + 0.5)·255`. Düz yüzey (128, 128, 255) mavisi olur.
7. **Ambient occlusion** (isteğe bağlı): Çevresinin ortalamasından alçak kalan pikseller çukur sayılır ve koyulaştırılır.

Her adımın ayrıntısı, konvolüsyonun nasıl hızlandırıldığı ve tile modunun açıklaması [doku_araci_projesi/README.md](doku_araci_projesi/README.md) dosyasındadır. Koddaki her fonksiyonun başında da ne yaptığını ve nedenini anlatan kısa bir açıklama vardır.

## Kullanılanlar ve nedenleri

| Ne | Ne için kullanıldı | Neden |
|---|---|---|
| **Python 3** | Projenin dili | Dersin dili; NumPy ile dizi işlemleri kısa ve okunaklı yazılır |
| **NumPy** | Tüm görüntü işleme hesapları | Görsel bir sayı dizisidir; NumPy bu diziler üzerinde piksel döngüsü yazmadan, tek seferde işlem yapmayı sağlar |
| **Pillow** | Yalnızca görsel dosyalarını okuma ve yazma | PNG/JPG açıp kaydetmek için; görüntü işleme için kullanılmaz |
| **argparse** (Python ile gelir) | Komut satırı parametreleri | Ek kurulum gerektirmez, `-h` yardımını kendisi üretir |

**Bilerek kullanılmayanlar:** OpenCV, SciPy ve scikit-image. Dersin amacı algoritmaların nasıl çalıştığını göstermek olduğu için `cv2.Sobel` ya da `cv2.GaussianBlur` gibi hazır fonksiyonlar yerine hepsi elle yazıldı.

**Elle yazılan algoritmalar ve tercih edilen yöntemler:**

- **Konvolüsyon, piksel döngüsü olmadan:** Çekirdeğin her hücresi için görselin kaydırılmış bir kopyası o hücrenin ağırlığıyla çarpılıp toplanır. Döngü pikseller üzerinde değil, çekirdek hücreleri üzerinde döner (3×3 için 9 tur); bu yüzden hızlıdır.
- **Ayrılabilir Gaussian:** 2D Gaussian yerine önce satırlara, sonra sütunlara 1D çekirdek uygulanır. Sonuç aynıdır, işlem sayısı k² yerine 2k olur.
- **Konvolüsyon tanımı:** Çekirdek ters çevrilmez (matematikte korelasyon). Gaussian simetrik olduğu için sonuç değişmez; Sobel çekirdekleri bu tanıma göre yazılmıştır.
- **Y ekseni yukarı:** Sobel'de gy "üst − alt" olarak hesaplanır, çünkü Unity ve Godot'un beklediği OpenGL tarzı normal map'lerde yeşil kanal yukarıyı gösterir.
- **Kenar dolgusu:** Normalde `reflect`, `--tile` açıkken `wrap`. Wrap ile doku yan yana dizildiğinde ek yeri oluşmaz.

## Unity'de kullanım

1. `<ad>_normal.png`: Inspector'da **Texture Type = Normal map**.
2. `<ad>_height.png` ve `<ad>_ao.png`: **sRGB (Color Texture) kapalı**; bunlar renk değil, veridir.
3. Materyalde (Standard ya da URP/HDRP Lit): Normal Map, Height Map (parallax değeri yaklaşık 0.02) ve Occlusion alanlarına atayın.
4. Doku tekrarlanacaksa aracı `--tile` ile çalıştırın.

Unity ve Godot OpenGL tarzı normal map bekler; varsayılan çıktı doğrudur. Unreal Engine için `--y-ters` kullanın.

## Sınırlılıklar

- **Tek fotoğraftan gerçek derinlik çıkmaz.** Parlaklık yükseklik gibi yorumlanır; bu bir varsayımdır, ölçüm değildir.
- **Renk ile yükseklik her zaman uyuşmaz.** Açık renk harç ya da koyu lekeler yanlış yükseklik verir; `--ters` yalnızca bütün görseli çevirir.
- **Fotoğraftaki sert gölgeler çukur sanılır.** Aydınlatma temizleme yalnızca geniş ölçekli gradyanları siler.
- **Siluet düz kalır.** Normal ve parallax yalnızca ışığı değiştirir, geometriyi değil.
- AO basit bir yaklaşımdır; ışın tabanlı gerçek ortam gölgesi hesaplamaz.

## Bu daldaki eski el jesti oyunu dosyaları

Bu dal, önceki proje olan el jesti oyununun bulunduğu `main`'den açıldığı için o projenin dosyaları kök klasörde durmaktadır. Doku aracıyla bir bağlantıları yoktur ve doku aracı bunlar olmadan çalışır.

| Dosya | İçerik |
|---|---|
| `oyun.py` | Kameradan el jestleriyle oynanan taş-kağıt-makas oyunu |
| `oyun_kupkacis.py` | İlk sürümdeki küp kaçış oyunu |
| `jest.py` | Jest tanıma (kontur, parmak sayısı) |
| `el_maskesi.py` | Ten rengi maskesi ve ayar aracı |
| `test_oyun.py` | Oyun testleri |
| `requirements.txt` (kökte) | Oyunun bağımlılıkları: `opencv-python`, `numpy`, `pygame-ce` |

Çalıştırmak için kök klasörde `pip install -r requirements.txt` ve ardından `python oyun.py`; testler için `python -m unittest test_oyun -v`. Oyun için kamera gerekir; kamera yoksa klavye moduyla açılır.

Oyunun kendi belgeleri ve tam geçmişi `arsiv/el-jest-oyunu` dalındadır; `main` dalından bu dosyalar kaldırılmıştır.
