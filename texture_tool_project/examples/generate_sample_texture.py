"""Telif sorunu olmayan sentetik bir taş dokusu üretir (examples/stone.png).

Çalıştırma (texture_tool_project klasöründen):  python -m examples.generate_sample_texture

Yöntem: Rastgele merkez noktalarıyla Voronoi hücreleri = taşlar. Bir pikselin
en yakın iki merkeze uzaklık farkı küçükse iki taşın sınırındadır -> koyu harç.
Üstüne bulanıklaştırılmış gürültü eklenir (taş yüzeyi pürüzü). Uzaklıklar ve
bulanıklık "wrap" ile hesaplandığı için doku döşenebilirdir.
"""

import os

import numpy as np
from PIL import Image

from texture_tool.operations import gauss_bulanik, normalize_0_1

BOYUT = 512
TAS_SAYISI = 36


def tas_dokusu(boyut=BOYUT, tas_sayisi=TAS_SAYISI, tohum=7):
    rng = np.random.default_rng(tohum)
    merkezler = rng.random((tas_sayisi, 2)) * boyut
    y, x = np.mgrid[0:boyut, 0:boyut].astype(np.float64)

    # Her pikselin her merkeze (döşenebilir, yani kenardan sarmalı) uzaklığı: (H, W, N)
    dy = np.abs(y[..., None] - merkezler[:, 0])
    dx = np.abs(x[..., None] - merkezler[:, 1])
    dy = np.minimum(dy, boyut - dy)
    dx = np.minimum(dx, boyut - dx)
    uzaklik = np.sqrt(dx ** 2 + dy ** 2)

    sirali = np.sort(uzaklik, axis=-1)
    sinir = sirali[..., 1] - sirali[..., 0]          # 0 = tam iki taşın sınırı
    hangi_tas = np.argmin(uzaklik, axis=-1)

    # Taş profili: sınırda 0, içeride yumuşakça 1'e çıkan kubbe
    kubbe = np.clip(sinir / 14.0, 0, 1) ** 0.6

    # Yüzey pürüzü: iki ölçekte bulanık gürültü
    ince = normalize_0_1(gauss_bulanik(rng.random((boyut, boyut)), 1.2, tile=True))
    kaba = normalize_0_1(gauss_bulanik(rng.random((boyut, boyut)), 6.0, tile=True))
    puruz = 0.6 * ince + 0.4 * kaba

    # Her taşa biraz farklı ton ver
    tas_tonu = 0.75 + 0.25 * rng.random(tas_sayisi)
    parlaklik = kubbe * tas_tonu[hangi_tas] * (0.7 + 0.3 * puruz)
    parlaklik = gauss_bulanik(parlaklik, 0.8, tile=True)

    # Gri-kahve renklendirme (harç koyu, taş açık)
    renk = np.array([0.62, 0.58, 0.52])
    harc = np.array([0.16, 0.14, 0.12])
    p = parlaklik[..., None]
    rgb = harc * (1 - p) + renk * p * (0.85 + 0.3 * puruz[..., None])
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


if __name__ == "__main__":
    klasor = os.path.dirname(os.path.abspath(__file__))
    yol = os.path.join(klasor, "stone.png")
    Image.fromarray(tas_dokusu()).save(yol)
    print(f"Örnek doku kaydedildi: {yol}")
