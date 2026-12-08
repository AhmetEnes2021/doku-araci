"""Doğrulama: elle yazdığımız işlemleri OpenCV ile karşılaştırır.

OpenCV ana kodda KULLANILMAZ; sadece burada, "bizim sonuç doğru mu?" sorusuna
bağımsız bir kaynakla cevap vermek için kullanılır. cv2 kurulu değilse dosya
hata vermez, "atlandı" der.

Çalıştırma (texture_tool_project klasöründen):  python verify_opencv.py
Çıktı: 1) doğruluk tablosu (en büyük fark), 2) hız tablosu (bizim kod vs cv2).

Kenar dolgusu notu: NumPy'nin 'reflect' modu = OpenCV'nin BORDER_REFLECT_101
(kenar pikseli tekrarlanmadan yansıtılır), 'wrap' modu = BORDER_WRAP.
"""

import sys
import time

import numpy as np

from texture_tool.operations import (gauss_bulanik, gauss_cekirdek_1d, gri_tonlama,
                                 histogram_esitle, konvolusyon, sobel)

try:
    import cv2
except ImportError:
    cv2 = None

RNG = np.random.default_rng(0)


def _gorsel(boyut=256):
    return RNG.random((boyut, boyut)) * 255.0


# --------------------------------------------------------------------------
# Karşılaştırmalar: her biri (ad, en_buyuk_fark, tolerans, not) döndürür
# --------------------------------------------------------------------------

def karsilastir_gri_tonlama():
    rgb = (RNG.random((256, 256, 3)) * 255).astype(np.float32)
    bizim = gri_tonlama(rgb)
    # float girdide OpenCV de 0.299R + 0.587G + 0.114B kullanır (float32 hassasiyetinde)
    ocv = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float64)
    return "Gri tonlama", np.abs(bizim - ocv).max(), 1e-3, "cvtColor RGB2GRAY (float32)"


def karsilastir_konvolusyon():
    g = _gorsel()
    en_buyuk = 0.0
    for cekirdek in (np.ones((3, 3)) / 9, RNG.random((5, 3)), RNG.random((7, 7))):
        bizim = konvolusyon(g, cekirdek)
        ocv = cv2.filter2D(g, cv2.CV_64F, cekirdek, borderType=cv2.BORDER_REFLECT_101)
        en_buyuk = max(en_buyuk, np.abs(bizim - ocv).max())
    return "Konvolüsyon (reflect)", en_buyuk, 1e-9, "filter2D, 3 farklı çekirdek"


def karsilastir_konvolusyon_wrap():
    g = _gorsel()
    cekirdek = RNG.random((5, 5))
    bizim = konvolusyon(g, cekirdek, tile=True)
    # filter2D BORDER_WRAP'ı desteklemediği için OpenCV ile önce sarmalı dolgu
    # yapıp sonra dolgusuz filtreliyoruz (dolgu bölgesi atılır).
    dolgulu = cv2.copyMakeBorder(g, 2, 2, 2, 2, cv2.BORDER_WRAP)
    ocv = cv2.filter2D(dolgulu, cv2.CV_64F, cekirdek)[2:-2, 2:-2]
    return "Konvolüsyon (wrap/tile)", np.abs(bizim - ocv).max(), 1e-9, "copyMakeBorder WRAP + filter2D"


def karsilastir_gauss():
    g = _gorsel()
    en_buyuk = 0.0
    for sigma in (1.0, 4.0, 12.0):
        bizim = gauss_bulanik(g, sigma)
        k = len(gauss_cekirdek_1d(sigma))           # aynı çekirdek boyutu: 2*ceil(3 sigma)+1
        ocv = cv2.GaussianBlur(g, (k, k), sigmaX=sigma, sigmaY=sigma,
                               borderType=cv2.BORDER_REFLECT_101)
        en_buyuk = max(en_buyuk, np.abs(bizim - ocv).max())
    return "Gaussian bulanıklık", en_buyuk, 1e-9, "GaussianBlur, sigma 1 / 4 / 12"


def karsilastir_sobel():
    g = _gorsel()
    gx, gy = sobel(g)
    ocv_x = cv2.Sobel(g, cv2.CV_64F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    ocv_y = cv2.Sobel(g, cv2.CV_64F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT_101)
    # OpenCV'de y aşağı doğru pozitif; bizde (OpenGL normal map için) yukarı
    # doğru pozitif. Bu yüzden bizim gy = -OpenCV gy olmalı.
    fark = max(np.abs(gx - ocv_x).max(), np.abs(gy - (-ocv_y)).max())
    return "Sobel (gx, gy)", fark, 1e-9, "Sobel ksize=3; bizim gy = -cv2 gy"


def karsilastir_histogram():
    # Dar aralıklı (düşük kontrastlı) bir görsel: eşitlemenin işe yaradığı durum
    g = RNG.normal(120, 15, size=(256, 256)).clip(0, 255).astype(np.uint8)
    bizim = np.round(histogram_esitle(g))
    ocv = cv2.equalizeHist(g).astype(np.float64)
    # Aynı formül; OpenCV ölçek katsayısını float32 ile tutup yuvarladığı için
    # en fazla 1 gri seviye fark olabilir.
    return "Histogram eşitleme", np.abs(bizim - ocv).max(), 1.0, "equalizeHist (uint8, yuvarlama farkı ≤ 1)"


KARSILASTIRMALAR = [karsilastir_gri_tonlama, karsilastir_konvolusyon, karsilastir_konvolusyon_wrap,
                    karsilastir_gauss, karsilastir_sobel, karsilastir_histogram]


# --------------------------------------------------------------------------
# Hız ölçümü
# --------------------------------------------------------------------------

def sure_olc(fonksiyon, tekrar=3):
    """Fonksiyonu birkaç kez çalıştırıp en kısa süreyi döndürür (ms).
    En kısa süre, arka plandaki başka işlerin etkisini en aza indirir."""
    en_iyi = float("inf")
    for _ in range(tekrar):
        t = time.perf_counter()
        fonksiyon()
        en_iyi = min(en_iyi, time.perf_counter() - t)
    return en_iyi * 1000.0


def hiz_tablosu(boyutlar=(512, 1024)):
    satirlar = []
    for boyut in boyutlar:
        g = RNG.random((boyut, boyut)) * 255.0
        g8 = g.astype(np.uint8)
        isik_sigma = boyut / 16                       # aydınlatma temizlemede kullanılan sigma
        k4 = len(gauss_cekirdek_1d(4.0))
        kb = len(gauss_cekirdek_1d(isik_sigma))
        islemler = [
            ("Gaussian sigma=4",
             lambda: gauss_bulanik(g, 4.0),
             lambda: cv2.GaussianBlur(g, (k4, k4), 4.0, borderType=cv2.BORDER_REFLECT_101)),
            (f"Gaussian sigma={isik_sigma:g}",
             lambda: gauss_bulanik(g, isik_sigma),
             lambda: cv2.GaussianBlur(g, (kb, kb), isik_sigma, borderType=cv2.BORDER_REFLECT_101)),
            ("Sobel (gx + gy)",
             lambda: sobel(g),
             lambda: (cv2.Sobel(g, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_64F, 0, 1, ksize=3))),
            ("Histogram eşitleme",
             lambda: histogram_esitle(g8),
             lambda: cv2.equalizeHist(g8)),
        ]
        for ad, bizim, ocv in islemler:
            t_bizim, t_ocv = sure_olc(bizim), sure_olc(ocv)
            satirlar.append((f"{boyut}x{boyut}", ad, t_bizim, t_ocv, t_bizim / max(t_ocv, 1e-6)))
    return satirlar


# --------------------------------------------------------------------------
# Testler (python test_operations.py gibi, pytest ile de çalışır)
# --------------------------------------------------------------------------

def _test_uret(karsilastirma):
    def test():
        if cv2 is None:
            print("    (cv2 kurulu değil, atlandı)")
            return
        ad, fark, tolerans, _ = karsilastirma()
        assert fark <= tolerans, f"{ad}: fark {fark} > {tolerans}"
    return test


for _k in KARSILASTIRMALAR:
    globals()["test_opencv_" + _k.__name__.replace("karsilastir_", "")] = _test_uret(_k)


# --------------------------------------------------------------------------

def main():
    if cv2 is None:
        print("OpenCV (cv2) kurulu değil; doğrulama atlandı. Kurmak için: pip install opencv-python")
        return 0

    print(f"OpenCV {cv2.__version__} ile doğrulama (256x256 rastgele görseller)\n")
    print(f"{'İşlem':<26}{'En büyük fark':>15}{'Tolerans':>11}   Sonuç   Not")
    print("-" * 100)
    basarisiz = 0
    for karsilastirma in KARSILASTIRMALAR:
        ad, fark, tolerans, notu = karsilastirma()
        tamam = fark <= tolerans
        basarisiz += not tamam
        print(f"{ad:<26}{fark:>15.2e}{tolerans:>11.0e}   {'GEÇTİ' if tamam else 'KALDI':<7} {notu}")

    print("\nHız karşılaştırması (en iyi 3 ölçüm, milisaniye)\n")
    print(f"{'Boyut':<11}{'İşlem':<22}{'Bizim kod':>11}{'OpenCV':>10}{'Oran':>9}")
    print("-" * 63)
    for boyut, ad, t_bizim, t_ocv, oran in hiz_tablosu():
        print(f"{boyut:<11}{ad:<22}{t_bizim:>9.1f} ms{t_ocv:>7.1f} ms{oran:>8.0f}x")
    print("\nOran = bizim süre / OpenCV süresi. OpenCV C++ ile yazılmış ve SIMD ile")
    print("optimize edilmiştir; bizim kod okunaklı NumPy'dir. Sonuçlar aynı, hız farklı.")
    return 1 if basarisiz else 0


if __name__ == "__main__":
    sys.exit(main())
