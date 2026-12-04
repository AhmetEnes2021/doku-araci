# Oyun Doku Aracı

Taş, tuğla, ahşap gibi bir materyal fotoğrafından **height map**, **normal map** ve isteğe bağlı **ambient occlusion** haritası üreten bir Python aracı. Çıktılar Unity, Godot ve Unreal gibi oyun motorlarında doğrudan kullanılabilir. Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian ve Sobel gibi çekirdek görüntü işleme adımlarının tamamı NumPy ile elle yazıldı; cv2, scipy ya da skimage kullanılmadı.

## Kurulum

```bash
cd doku_araci_projesi
pip install -r requirements.txt
```

Pillow yalnızca görsel okuma/yazma için kullanılır; tüm görüntü işleme NumPy ile yapılır.

## Kullanım

Komutlar `doku_araci_projesi/` klasörünün içinden çalıştırılır:

```bash
# Temel kullanım: cikti/ klasörüne <ad>_height.png ve <ad>_normal.png yazar
python -m doku_araci girdi.png

# Döşenebilir doku + AO + daha belirgin normal
python -m doku_araci girdi.png --cikti-klasoru cikti/ --siddet 3.0 --tile --ao

# Açık renk harçlı tuğla (harç çukur olsun diye ters), Unreal için yeşil kanal ters
python -m doku_araci tugla.jpg --ters --y-ters

# Örnek: sentetik taş dokusunu üret ve işle
python -m ornekler.ornek_doku_uret
python -m doku_araci ornekler/tas.png --cikti-klasoru ornekler/cikti --tile --ao

# Testler
python test_islemler.py
```

Tüm çıktılar 8 bit PNG'dir ve girdiyle aynı boyuttadır.

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| `girdi` | (zorunlu) | Girdi görseli (png, jpg …) |
| `--cikti-klasoru` | `cikti` | Çıktı klasörü |
| `--siddet` | `2.0` | Normal map şiddeti; büyüdükçe eğimler dikleşir |
| `--ters` | kapalı | Yüksekliği ters çevirir (açık renk = çukur) |
| `--tile` | kapalı | Döşenebilir mod: kenar dolgusu `wrap` (kapalıyken `reflect`) |
| `--ao` | kapalı | `<ad>_ao.png` ambient occlusion haritası da üretir |
| `--ao-sigma` | `8` | AO'da çevre ortalaması için bulanıklık genişliği |
| `--y-ters` | kapalı | Yeşil kanalı ters çevirir: DirectX/Unreal tarzı |
| `--isik-temizle` / `--no-isik-temizle` | açık | Yüksek geçiren filtreyle aydınlatma gradyanını temizler |
| `--isik-sigma` | büyük kenar / 16 | Bundan büyük ölçekli değişimler "ışık" sayılıp silinir |
| `--sigmalar` | `1 4 12` | Çok ölçekli detay için bulanıklık sigmaları (ince, orta, geniş) |
| `--agirliklar` | `0.5 0.3 0.2` | Her sigmanın ağırlığı (sigmalarla aynı sayıda olmalı) |

## Dosyalar

| Dosya | İçerik |
|---|---|
| `doku_araci/islemler.py` | Gri tonlama, histogram eşitleme, konvolüsyon, Gaussian, yüksek geçiren filtre, Sobel |
| `doku_araci/haritalar.py` | Height map, normal map, ambient occlusion |
| `doku_araci/__main__.py` | Komut satırı arayüzü (argparse) |
| `test_islemler.py` | Testler (kamera ya da fotoğraf gerektirmez) |
| `ornekler/` | Sentetik taş dokusu (`tas.png`), üretici betik ve çıktıları |

## İşlem hattı

1. **Gri tonlama** (`0.299R + 0.587G + 0.114B`): Yükseklik tek bir sayı olduğu için renk tek bir parlaklık kanalına indirilir. Ağırlıklar gözün yeşile daha duyarlı olmasından gelir.
2. **Aydınlatma temizleme** (görsel − geniş Gaussian bulanık hali + ortalama): Fotoğraftaki geniş ölçekli ışık gradyanı yükseklik sanılmasın diye yavaş değişen kısım çıkarılır; geriye yalnızca doku kalır.
3. **Histogram eşitleme**: Dar bir aralığa sıkışmış parlaklıklar birikimli histogram (CDF) ile 0–255'e yayılır; böylece yükseklik farkları belirginleşir.
4. **Çok ölçekli detay**: Farklı sigmalarla bulanıklaştırılmış sürümler ağırlıklı toplanır. Küçük sigma ince pürüzü, büyük sigma taşın genel kubbe şeklini taşır; toplamları hem detaylı hem yumuşak bir yüzey verir. Sonuç 0–1 aralığına ölçeklenir.
5. **Sobel** (gx, gy): Height map'in her pikseldeki eğimi hesaplanır. Sobel çekirdeği farkı (türevi) çapraz yönde 1-2-1 yumuşatmayla birleştirdiği için gürültüye karşı basit farktan daha dayanıklıdır.
6. **Normal hesabı**: `n = normalize(−gx·şiddet, −gy·şiddet, 1)`. Yüzey sağa doğru yükseliyorsa normal sola eğilir, bu yüzden işaret eksidir. Renk için `(n·0.5 + 0.5)·255` uygulanır; düz yüzey (128, 128, 255) mavisi olur.
7. **Ambient occlusion** (isteğe bağlı): `bulanık − height` farkının pozitif kısmı normalize edilir. Çevresinden alçak olan pikseller çukurdadır ve ortam ışığını daha az alır.

**Konvolüsyon nasıl hızlı?** Pikseller tek tek gezilmez. Çekirdeğin her hücresi için görselin kaydırılmış bir kopyası o hücrenin ağırlığıyla çarpılıp toplanır. Böylece döngü yalnızca çekirdek hücreleri üzerinde döner (3×3 için 9 tur) ve her tur tek bir NumPy işlemidir. Gaussian ayrılabilir bir çekirdek olduğu için önce satırlara, sonra sütunlara 1D olarak uygulanır (k² yerine 2k işlem). 1024×1024 bir görselde tüm hat bu makinede yaklaşık 5 saniye sürdü.

**Not (konvolüsyon tanımı):** Kodda çekirdek ters çevrilmez; matematikte buna korelasyon denir ve OpenCV `filter2D` de aynı şekilde çalışır. Gaussian ve kutu çekirdekleri simetrik olduğu için sonuç değişmez. Sobel çekirdekleri de bu tanıma göre `gx = sağ − sol` ve `gy = üst − alt` verecek şekilde yazıldı. Y ekseni yukarıyı gösterir, çünkü OpenGL tarzı normal map'ler bunu bekler.

**Tile modu:** Kenar dolgusu `wrap` olduğunda sağdan taşan çekirdek soldaki piksellere bakar. Doku bir halka gibi işlendiği için yan yana dizildiğinde ek yeri oluşmaz. Testler bunu "önce kaydırıp işlemek = işleyip kaydırmak" eşitliğiyle doğrular.

## Unity'de kullanım

1. **Normal map**: `<ad>_normal.png` dosyasını seçin, Inspector'da **Texture Type = Normal map** yapıp Apply'a basın.
2. **Height map**: `<ad>_height.png` için **sRGB (Color Texture) kutusunu kapatın**; bu bir renk değil, veridir.
3. **AO** (varsa): Bunda da sRGB kapalı olmalıdır.
4. Materyalde (Built-in **Standard** veya URP/HDRP **Lit** shader):
   - Albedo / Base Map → orijinal doku
   - **Normal Map** → `_normal.png`
   - **Height Map** → `_height.png`; parallax değeri yaklaşık **0.02** ile başlayın, fazlası bozulma yapar.
   - Occlusion → `_ao.png`
5. Doku döşenecekse aracı `--tile` ile çalıştırın ve materyalde Tiling değerini artırın.

Unity (ve Godot) **OpenGL tarzı** (yeşil = yukarı) normal map bekler; varsayılan çıktı doğrudur. **Unreal Engine** DirectX tarzı beklediği için `--y-ters` kullanın.

## Sınırlılıklar

- **Tek fotoğraftan gerçek derinlik çıkmaz.** Araç parlaklığı yükseklik gibi yorumlar: açık renk yüksek, koyu renk çukur kabul edilir. Bu, dokuların çoğunda işe yarayan bir varsayımdır, ölçüm değildir.
- **Renk ile yükseklik her zaman uyuşmaz.** Açık renk harç, koyu lekeli taş ya da ahşaptaki koyu damarlar yanlış yükseklik verir. `--ters` sadece bütün görsel için tersine çevirebilir.
- **Gömülü gölgeler** (fotoğraf çekilirken düşen sert gölgeler) çukur gibi algılanır. Aydınlatma temizleme yalnızca geniş ölçekli gradyanları siler, keskin gölgeleri silemez.
- **Siluet düz kalır.** Normal ve parallax yalnızca ışığı değiştirir; geometri değişmediği için kenardan bakınca yüzey yine düzdür (gerçek kabartma için tessellation/displacement gerekir).
- AO basit bir yaklaşımdır; gerçek ışın tabanlı ortam gölgesi hesaplamaz.
