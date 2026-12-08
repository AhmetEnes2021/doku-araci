"""Height map, normal map ve ambient occlusion üretimi.

Hepsi operations.py'deki elle yazılmış adımları sırayla birleştirir.
"""

import numpy as np

from .operations import (gauss_bulanik, gri_tonlama, histogram_esitle,
                       normalize_0_1, sobel, yuksek_geciren)

VARSAYILAN_SIGMALAR = (1.0, 4.0, 12.0)    # ince, orta, geniş detay
VARSAYILAN_AGIRLIKLAR = (0.5, 0.3, 0.2)


def varsayilan_isik_sigma(sekil):
    """Bu fonksiyon aydınlatma temizleme için sigma seçer: görselin büyük
    kenarının 1/16'sı. Bundan büyük yapılar "ışık", küçükler "doku" sayılır."""
    return max(sekil[0], sekil[1]) / 16.0


def height_map(rgb, isik_temizle=True, isik_sigma=None,
               sigmalar=VARSAYILAN_SIGMALAR, agirliklar=VARSAYILAN_AGIRLIKLAR,
               ters=False, tile=False):
    """Bu fonksiyon renkli görselden 0-1 aralığında bir yükseklik haritası üretir.
    Adımların ayrıntısı için height_map_adimlari'na bakın."""
    return height_map_adimlari(rgb, isik_temizle, isik_sigma, sigmalar, agirliklar,
                               ters, tile)["height"]


def height_map_adimlari(rgb, isik_temizle=True, isik_sigma=None,
                        sigmalar=VARSAYILAN_SIGMALAR, agirliklar=VARSAYILAN_AGIRLIKLAR,
                        ters=False, tile=False):
    """Bu fonksiyon height map'i üretirken her ara adımı da bir sözlükte döndürür,
    çünkü arayüzde (ve sunumda) her adımın görsele ne yaptığını göstermek istiyoruz.

    Varsayım: açık renk = yüksek, koyu renk = çukur (taş yüzü açık, aralar
    koyu). Adımlar:
      1. Gri tonlama            : renk yerine tek bir "parlaklık = yükseklik" kanalı.
      2. Aydınlatma temizleme   : yüksek geçiren filtre, fotoğraftaki ışık gradyanını siler.
      3. Histogram eşitleme     : kontrastı 0-255'e yayar.
      4. Çok ölçekli detay      : farklı sigmalardaki bulanık halleri ağırlıklı toplar.
      5. (isteğe bağlı) ters    : açık renk harç gibi durumlarda yüksekliği çevirir.

    Döndürülen sözlük: "gri", "isik_temiz" (temizleme kapalıysa None),
    "esitlenmis", "olcekler" [(sigma, agirlik, bulanik), ...], "height".
    Gri tonlu adımlar 0-255, diğerleri 0-1 aralığındadır.
    """
    if len(sigmalar) != len(agirliklar):
        raise ValueError("sigmalar ve agirliklar aynı sayıda olmalı.")

    adimlar = {"gri": gri_tonlama(rgb), "isik_temiz": None}
    gri = adimlar["gri"]

    if isik_temizle:
        if isik_sigma is None:
            isik_sigma = varsayilan_isik_sigma(gri.shape)
        gri = yuksek_geciren(gri, isik_sigma, tile)
        gri = normalize_0_1(gri) * 255.0          # eşitlemeden önce 0-255'e geri getir
        adimlar["isik_temiz"] = gri

    esit = histogram_esitle(gri) / 255.0
    adimlar["esitlenmis"] = esit

    toplam = np.zeros_like(esit)
    adimlar["olcekler"] = []
    for sigma, agirlik in zip(sigmalar, agirliklar):
        bulanik = gauss_bulanik(esit, sigma, tile)
        adimlar["olcekler"].append((sigma, agirlik, bulanik))
        toplam += agirlik * bulanik
    yukseklik = normalize_0_1(toplam)

    if ters:
        yukseklik = 1.0 - yukseklik
    adimlar["height"] = yukseklik
    return adimlar


def normal_vektorleri(yukseklik, siddet=2.0, tile=False):
    """Bu fonksiyon her piksel için birim yüzey normali (nx, ny, nz) hesaplar.

    Yüzey sağa doğru yükseliyorsa (gx > 0) normal sola eğilir, bu yüzden eksi
    işaret: n = normalize(-gx * siddet, -gy * siddet, 1). Düz yüzeyde (0, 0, 1).
    Siddet büyüdükçe eğimler daha dik görünür. Y ekseni yukarı (OpenGL tarzı).
    """
    gx, gy = sobel(yukseklik, tile)
    n = np.stack([-gx * siddet, -gy * siddet, np.ones_like(gx)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def normal_map(yukseklik, siddet=2.0, y_ters=False, tile=False):
    """Bu fonksiyon normal vektörlerini 8 bit RGB görsele çevirir.

    Vektörün bileşenleri [-1, 1] aralığındadır; renk ise [0, 255]:
        renk = (n * 0.5 + 0.5) * 255
    Düz yüzey (0, 0, 1) -> (128, 128, 255): normal map'lerin tanıdık mavisi.
    y_ters=True yeşil kanalı çevirir (DirectX / Unreal tarzı).
    """
    n = normal_vektorleri(yukseklik, siddet, tile)
    if y_ters:
        n[..., 1] = -n[..., 1]
    renk = (n * 0.5 + 0.5) * 255.0
    # 0 bileşeni tam 127.5'e düşer; -2e-16 gibi kayan nokta hataları onu 127'ye
    # itmesin diye önce 6 haneye yuvarlayıp sonra en yakın tam sayıya yuvarlıyoruz.
    renk = np.floor(np.round(renk, 6) + 0.5)
    return np.clip(renk, 0, 255).astype(np.uint8)


def ambient_occlusion(yukseklik, sigma=8.0, tile=False):
    """Bu fonksiyon basit bir ambient occlusion (ortam gölgesi) haritası üretir.

    Fikir: Bir piksel çevresinin ortalamasından (geniş bulanık hal) daha
    alçaksa bir çukurdadır ve ortam ışığının bir kısmını alamaz.
        fark = bulanik - yukseklik   (pozitif = çukur)
    Negatif kısımlar (tepeler) 0'a kırpılır, en derin çukur 1 olacak şekilde
    ölçeklenir. Çıktı: 1 = tamamen açık (beyaz), 0 = en kapalı (siyah).
    """
    fark = np.clip(gauss_bulanik(yukseklik, sigma, tile) - yukseklik, 0, None)
    en_buyuk = fark.max()
    if en_buyuk < 1e-12:                    # hiç çukur yok (ör. düz yüzey)
        return np.ones_like(fark)
    return 1.0 - fark / en_buyuk


def gri_8bit(dizi_0_1):
    """Bu fonksiyon 0-1 aralığındaki haritayı kaydedilebilir 8 bit griye çevirir."""
    return np.clip(np.floor(dizi_0_1 * 255.0 + 0.5), 0, 255).astype(np.uint8)
