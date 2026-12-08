"""texture_tool testleri. Kamera veya gerçek fotoğraf gerekmez.

Çalıştırma (texture_tool_project klasöründen):  python test_operations.py      (pytest kuruluysa: python -m pytest test_operations.py)
"""

import sys
import time

import numpy as np

from texture_tool.maps import (ambient_occlusion, height_map, normal_map,
                                  normal_vektorleri)
from texture_tool.operations import (gauss_bulanik, gauss_cekirdek_1d,
                                 gauss_cekirdek_2d, gri_tonlama,
                                 histogram_esitle, konvolusyon, sobel)
from texture_tool.preview import (aydinlat, isik_yonu, karsilastirma,
                                  normal_rgb_coz, onizleme_verisi)

RNG = np.random.default_rng(42)


def referans_konvolusyon(goruntu, cekirdek):
    """Doğrulama için yavaş ama apaçık çift döngülü referans (reflect dolgu).
    Ana kodda KULLANILMAZ; sadece hızlı sürümün doğruluğunu kontrol eder."""
    kh, kw = cekirdek.shape
    dolgulu = np.pad(goruntu, ((kh // 2, kh // 2), (kw // 2, kw // 2)), mode="reflect")
    h, w = goruntu.shape
    sonuc = np.zeros((h, w))
    for y in range(h):
        for x in range(w):
            toplam = 0.0
            for i in range(kh):
                for j in range(kw):
                    toplam += cekirdek[i, j] * dolgulu[y + i, x + j]
            sonuc[y, x] = toplam
    return sonuc


# ---------------------------------------------------------------- gri tonlama

def test_gri_tonlama_saf_renkler():
    rgb = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255]]], dtype=np.uint8)
    gri = gri_tonlama(rgb)
    assert np.allclose(gri[0], [0.299 * 255, 0.587 * 255, 0.114 * 255, 255.0])


# --------------------------------------------------------------- konvolüsyon

def test_birim_cekirdek_gorseli_degistirmez():
    g = RNG.random((20, 17)) * 255
    birim = np.zeros((3, 3))
    birim[1, 1] = 1.0
    assert np.allclose(konvolusyon(g, birim), g)
    assert np.allclose(konvolusyon(g, birim, tile=True), g)


def test_kutu_cekirdegi_ortalama_alir():
    g = RNG.random((10, 10))
    kutu = np.ones((3, 3)) / 9.0
    sonuc = konvolusyon(g, kutu)
    # iç bir pikselde sonuç 3x3 komşuluğun ortalaması olmalı
    assert np.isclose(sonuc[4, 6], g[3:6, 5:8].mean())
    # sabit görselin ortalaması yine kendisidir
    assert np.allclose(konvolusyon(np.full((6, 6), 7.0), kutu), 7.0)


def test_konvolusyon_referansla_ayni():
    g = RNG.random((12, 9))
    for cekirdek in (np.ones((3, 3)) / 9, RNG.random((5, 3)), RNG.random((1, 7))):
        assert np.allclose(konvolusyon(g, cekirdek), referans_konvolusyon(g, cekirdek))


# ----------------------------------------------------------------- Gaussian

def test_gauss_cekirdek_toplami_bir_ve_simetrik():
    for sigma in (0.5, 1.0, 2.5, 6.0):
        k1 = gauss_cekirdek_1d(sigma)
        k2 = gauss_cekirdek_2d(sigma)
        assert np.isclose(k1.sum(), 1.0) and np.isclose(k2.sum(), 1.0)
        assert np.allclose(k1, k1[::-1])
        assert np.allclose(k2, k2.T) and np.allclose(k2, k2[::-1, ::-1])
        assert np.argmax(k1) == len(k1) // 2          # tepe noktası ortada


def test_ayrilabilir_gauss_2d_ile_ayni():
    g = RNG.random((30, 25))
    sigma = 1.5
    assert np.allclose(gauss_bulanik(g, sigma), konvolusyon(g, gauss_cekirdek_2d(sigma)))


# -------------------------------------------------------------------- Sobel

def test_sobel_dikey_kenar():
    g = np.zeros((9, 9))
    g[:, 5:] = 1.0                                    # sol koyu, sağ açık: dikey kenar
    gx, gy = sobel(g)
    assert gx[4, 4] > 3.0 and gx[4, 5] > 3.0          # kenarda yatay gradyan büyük (4)
    assert np.allclose(gx[:, :3], 0) and np.allclose(gx[:, 7:], 0)   # kenardan uzakta 0
    assert np.allclose(gy, 0)                         # dikey gradyan her yerde 0


def test_sobel_yatay_kenar_y_yukari():
    g = np.zeros((9, 9))
    g[:4, :] = 1.0                                    # üst açık, alt koyu
    gx, gy = sobel(g)
    assert np.allclose(gx, 0)
    assert gy[4, 4] > 3.0                             # yukarı doğru artış -> gy pozitif


# --------------------------------------------------------------- normal map

def test_duz_gorselde_normal_map_mavi():
    for y_ters in (False, True):
        n = normal_map(np.full((16, 16), 0.4), siddet=5.0, y_ters=y_ters)
        assert n.dtype == np.uint8
        assert np.all(n == np.array([128, 128, 255], dtype=np.uint8))


def test_egimli_height_map_normal_x():
    rampa = np.tile(np.linspace(0, 1, 32), (32, 1))  # soldan sağa yükselen yüzey
    n = normal_map(rampa, siddet=2.0)
    ic = n[2:-2, 2:-2].astype(int)
    assert np.all(ic[..., 0] < 128)                   # normal sola (-x) eğilir
    assert np.all(ic[..., 1] == 128)                  # y yönünde eğim yok
    # şiddet artınca eğim artar
    n_sert = normal_map(rampa, siddet=8.0)
    assert n_sert[16, 16, 0] < n[16, 16, 0]


def test_y_ters_yesil_kanali_cevirir():
    rampa = np.tile(np.linspace(0, 1, 32)[:, None], (1, 32))   # yukarıdan aşağı artan
    gl = normal_map(rampa)
    dx = normal_map(rampa, y_ters=True)
    assert gl[16, 16, 1] > 128 and dx[16, 16, 1] < 128
    assert abs(int(gl[16, 16, 1]) + int(dx[16, 16, 1]) - 255) <= 1
    assert np.array_equal(gl[..., 0], dx[..., 0]) and np.array_equal(gl[..., 2], dx[..., 2])


def test_normal_vektorleri_birim_uzunlukta():
    n = normal_vektorleri(RNG.random((20, 20)), siddet=3.0)
    assert np.allclose(np.linalg.norm(n, axis=-1), 1.0)


# --------------------------------------------------------------- tile (wrap)

def test_tile_modu_kaydirmaya_esdegerli():
    """wrap dolgusu, görseli halka gibi yorumlar: önce kaydırıp işlemek ile
    işleyip kaydırmak aynı sonucu vermeli. Bu, sol ve sağ kenarın birbirinin
    devamı gibi işlendiği (ek yeri olmadığı) anlamına gelir."""
    g = RNG.random((40, 48)) * 255
    k = 17
    assert np.allclose(gauss_bulanik(np.roll(g, k, axis=1), 3.0, tile=True),
                       np.roll(gauss_bulanik(g, 3.0, tile=True), k, axis=1))
    rgb = np.stack([g] * 3, axis=-1)
    h1 = height_map(np.roll(rgb, k, axis=1), tile=True)
    h2 = np.roll(height_map(rgb, tile=True), k, axis=1)
    assert np.allclose(h1, h2)
    assert np.array_equal(normal_map(np.roll(h2, 5, axis=0), tile=True),
                          np.roll(normal_map(h2, tile=True), 5, axis=0))
    # reflect modunda bu eşitlik bozulur (ek yeri oluşur)
    assert not np.allclose(gauss_bulanik(np.roll(g, k, axis=1), 3.0, tile=False),
                           np.roll(gauss_bulanik(g, 3.0, tile=False), k, axis=1))


def test_tile_kenar_surekliligi():
    """Sol ve sağ kenarı farklı olan bir görselde, tile modunda son sütun ile
    ilk sütun arasındaki fark, görselin iç komşu farkları gibi küçük olmalı."""
    g = np.zeros((20, 40))
    g[:, :20] = 1.0                                   # sol yarı açık, sağ yarı koyu
    b = gauss_bulanik(g, 4.0, tile=True)
    ek_yeri = np.abs(b[:, 0] - b[:, -1]).max()
    ic_en_buyuk = np.abs(np.diff(b, axis=1)).max()
    assert ek_yeri <= ic_en_buyuk + 1e-9
    # wrap ile kenarlar komşu: koyu sağ kenar sol kenarı biraz karartır
    assert b[10, 0] < 0.99


# -------------------------------------------------------- histogram eşitleme

def test_histogram_esitleme_araligi_yayar():
    g = RNG.integers(100, 141, size=(64, 64)).astype(float)   # dar aralık: 100-140
    e = histogram_esitle(g)
    assert e.min() == 0.0 and e.max() == 255.0
    # sıralama korunur (monoton dönüşüm)
    assert np.all(np.diff(e.ravel()[np.argsort(g.ravel(), kind="stable")]) >= 0)


def test_histogram_esitleme_sabit_gorsel_cokmez():
    assert np.allclose(histogram_esitle(np.full((5, 5), 80.0)), 80.0)


# ------------------------------------------------------- height map ve AO

def test_height_map_aralik_ve_ters():
    rgb = (RNG.random((32, 32, 3)) * 255).astype(np.uint8)
    h = height_map(rgb)
    assert h.shape == (32, 32) and np.isclose(h.min(), 0) and np.isclose(h.max(), 1)
    assert np.allclose(height_map(rgb, ters=True), 1 - h)


def test_isik_temizleme_gradyani_siler():
    """Sağa doğru giderek aydınlanan bir fotoğraf: ışık temizlenmezse sağ taraf
    'yüksek' çıkar; temizlenince sol ve sağ ortalama yükseklik yakınlaşır."""
    doku = RNG.random((64, 64)) * 40
    isik = np.tile(np.linspace(0, 200, 64), (64, 1))
    rgb = np.stack([doku + isik] * 3, axis=-1)
    fark_ham = abs(height_map(rgb, isik_temizle=False)[:, :16].mean()
                   - height_map(rgb, isik_temizle=False)[:, -16:].mean())
    temiz = height_map(rgb, isik_temizle=True, isik_sigma=4)
    fark_temiz = abs(temiz[:, 8:24].mean() - temiz[:, -24:-8].mean())
    assert fark_temiz < fark_ham / 3


def test_ao_cukurlar_karanlik():
    h = np.ones((31, 31))
    h[13:18, 13:18] = 0.0                             # ortada bir çukur
    ao = ambient_occlusion(h, sigma=4.0)
    assert ao[15, 15] < 0.2 and np.isclose(ao[0, 0], 1.0)
    assert np.allclose(ambient_occlusion(np.full((8, 8), 0.5)), 1.0)   # düz: gölge yok


# --------------------------------------------------- önizleme hesapları

def test_lambert_aydinlatma():
    duz = np.zeros((4, 4, 3))
    duz[..., 2] = 1.0
    renk = np.ones((4, 4, 3))
    assert np.allclose(aydinlat(renk, duz, np.array([0.0, 0.0, 1.0])), 1.0)   # tepeden ışık
    # ışık yüzeyin altından -> sadece ortam ışığı kalır
    assert np.all(aydinlat(renk, duz, np.array([0.0, 0.0, -1.0])) < 0.2)
    L = isik_yonu(100, 50, 50, 50, 50)                # fare sağda -> ışık +x
    assert L[0] > 0 and np.isclose(L[1], 0) and L[2] > 0 and np.isclose(np.linalg.norm(L), 1)
    assert isik_yonu(50, 0, 50, 50, 50)[1] > 0         # fare yukarıda -> ışık +y
    assert np.allclose(normal_rgb_coz(np.array([[[128, 128, 255]]], dtype=np.uint8)),
                       [0, 0, 1], atol=0.01)


def test_karsilastirma_sade_duz_haritali_kabartmali():
    """Tek renkli bir dokuda ortada bir tümsek: sade görüntü her yerde aynı
    parlaklıkta olmalı (harita yok), haritalı görüntüde tümseğin ışığa bakan
    yüzü karşı yüzünden daha parlak olmalı."""
    y, x = np.mgrid[0:64, 0:64]
    tumsek = np.exp(-((x - 32) ** 2 + (y - 32) ** 2) / (2 * 8.0 ** 2))
    rgb = np.full((64, 64, 3), 150, dtype=np.uint8)
    veri = onizleme_verisi(rgb, tumsek, normal_map(tumsek, siddet=4.0))
    isik = isik_yonu(100, 0, 0, 0, 100)                   # ışık sağdan (+x)
    sade, haritali = karsilastirma(veri, isik)
    assert np.allclose(sade, sade[0, 0])                  # sade: tamamen düz
    h, w = haritali.shape[:2]
    sag = haritali[h // 2, int(w * 0.62), 0]              # tümseğin sağ (ışığa bakan) yüzü
    sol = haritali[h // 2, int(w * 0.38), 0]              # sol (gölgedeki) yüzü
    assert sag > sol + 0.1


# ------------------------------------------------------------------ hız

def test_1024_hiz():
    rgb = (RNG.random((1024, 1024, 3)) * 255).astype(np.uint8)
    t = time.perf_counter()
    h = height_map(rgb, tile=True)
    normal_map(h, tile=True)
    ambient_occlusion(h, tile=True)
    sure = time.perf_counter() - t
    print(f"    1024x1024 tam işlem hattı: {sure:.2f} sn")
    assert sure < 15.0


# ---------------------------------------------------------- basit çalıştırıcı

if __name__ == "__main__":
    testler = [(ad, f) for ad, f in sorted(globals().items()) if ad.startswith("test_") and callable(f)]
    basarisiz = 0
    for ad, f in testler:
        try:
            f()
            print(f"GEÇTİ    {ad}")
        except Exception as hata:                     # noqa: BLE001
            basarisiz += 1
            print(f"KALDI    {ad}: {type(hata).__name__} {hata}")
    print(f"\n{len(testler) - basarisiz}/{len(testler)} test geçti.")
    sys.exit(1 if basarisiz else 0)
