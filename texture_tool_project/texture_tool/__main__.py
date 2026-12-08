"""Komut satırı arayüzü.

Örnek:
    python -m texture_tool girdi.png --cikti-klasoru output/ --siddet 2.0 --tile --ao
"""

import argparse
import os
import sys
import time

import numpy as np
from PIL import Image

from .maps import (VARSAYILAN_AGIRLIKLAR, VARSAYILAN_SIGMALAR,
                        ambient_occlusion, gri_8bit, height_map, normal_map)


def arguman_ayristirici():
    p = argparse.ArgumentParser(
        prog="python -m texture_tool",
        description="Materyal görselinden height map, normal map ve AO üretir.")
    p.add_argument("girdi", help="Girdi görseli (png, jpg ...)")
    p.add_argument("--cikti-klasoru", default="output", help="Çıktıların yazılacağı klasör (varsayılan: output)")
    p.add_argument("--siddet", type=float, default=2.0, help="Normal map şiddeti (varsayılan: 2.0)")
    p.add_argument("--ters", action="store_true", help="Yüksekliği tersine çevir (açık renk harç vb.)")
    p.add_argument("--tile", action="store_true", help="Döşenebilir mod: kenarlarda wrap dolgusu")
    p.add_argument("--ao", action="store_true", help="Ambient occlusion haritası da üret")
    p.add_argument("--y-ters", action="store_true", help="Normal map yeşil kanalını çevir (DirectX / Unreal)")
    p.add_argument("--isik-temizle", action=argparse.BooleanOptionalAction, default=True,
                   help="Yüksek geçiren filtreyle aydınlatmayı temizle (varsayılan açık; kapatmak için --no-isik-temizle)")
    p.add_argument("--isik-sigma", type=float, default=None,
                   help="Aydınlatma temizleme sigması (varsayılan: büyük kenar / 16)")
    p.add_argument("--sigmalar", type=float, nargs="+", default=list(VARSAYILAN_SIGMALAR),
                   help="Çok ölçekli detay sigmaları (varsayılan: 1 4 12)")
    p.add_argument("--agirliklar", type=float, nargs="+", default=list(VARSAYILAN_AGIRLIKLAR),
                   help="Sigmalara karşılık gelen ağırlıklar (varsayılan: 0.5 0.3 0.2)")
    p.add_argument("--ao-sigma", type=float, default=8.0, help="AO için bulanıklık sigması (varsayılan: 8)")
    p.add_argument("--onizle", action="store_true", help="pygame ile ışık önizlemesi aç")
    return p


def haritalari_kaydet(klasor, ad, yukseklik, normal_rgb, ao=None):
    """Bu fonksiyon haritaları 8 bit PNG olarak kaydeder ve yollarını döndürür.
    Komut satırı ve arayüz aynı dosya adlarını kullansın diye ortak tutuldu."""
    os.makedirs(klasor, exist_ok=True)
    yollar = {
        "height": os.path.join(klasor, f"{ad}_height.png"),
        "normal": os.path.join(klasor, f"{ad}_normal.png"),
    }
    Image.fromarray(gri_8bit(yukseklik)).save(yollar["height"])
    Image.fromarray(normal_rgb).save(yollar["normal"])
    if ao is not None:
        yollar["ao"] = os.path.join(klasor, f"{ad}_ao.png")
        Image.fromarray(gri_8bit(ao)).save(yollar["ao"])
    return yollar


def main(argv=None):
    args = arguman_ayristirici().parse_args(argv)

    if len(args.sigmalar) != len(args.agirliklar):
        print("Hata: --sigmalar ve --agirliklar aynı sayıda değer almalı.")
        return 2
    if not os.path.isfile(args.girdi):
        print(f"Hata: girdi dosyası bulunamadı: {args.girdi}")
        return 2

    rgb = np.asarray(Image.open(args.girdi).convert("RGB"))
    ad = os.path.splitext(os.path.basename(args.girdi))[0]
    print(f"Girdi: {args.girdi}  ({rgb.shape[1]}x{rgb.shape[0]})")

    baslangic = time.perf_counter()
    yukseklik = height_map(rgb, isik_temizle=args.isik_temizle, isik_sigma=args.isik_sigma,
                           sigmalar=args.sigmalar, agirliklar=args.agirliklar,
                           ters=args.ters, tile=args.tile)
    normal = normal_map(yukseklik, args.siddet, args.y_ters, args.tile)
    ao = ambient_occlusion(yukseklik, args.ao_sigma, args.tile) if args.ao else None
    yollar = haritalari_kaydet(args.cikti_klasoru, ad, yukseklik, normal, ao)

    sure = time.perf_counter() - baslangic
    for tur, yol in yollar.items():
        print(f"  {tur:<7}-> {yol}")
    print(f"Süre: {sure:.2f} sn")

    if args.onizle:
        from .preview import onizle
        # Önizleme normal map'i her zaman OpenGL tarzı yorumlar.
        normal_onizleme = normal_map(yukseklik, args.siddet, False, args.tile) if args.y_ters else normal
        return onizle(rgb, yukseklik, normal_onizleme)
    return 0


if __name__ == "__main__":
    sys.exit(main())
