"""pygame ile ışık önizlemesi: normal map'in doku üzerinde nasıl göründüğünü
fareyle ışığı gezdirerek gösterir.

Tuşlar: 1 = doku x aydınlatma, 2 = sadece normal map, 3 = sadece height map,
4 = karşılaştırma (solda sade doku, sağda normal + height eklenmiş hali),
ESC = çıkış.
"""

import os

import numpy as np

from .haritalar import ambient_occlusion

ANA_BOYUT = 512        # ana alanın en uzun kenarı (piksel)
KUCUK_BOYUT = 150      # sağdaki küçük önizlemelerin kenarı
KENAR_BOSLUK = 12
ISIK_Z = 0.6           # ışığın sabit yüksekliği (z > 0: ışık yüzeyin üstünde)
ORTAM_ISIGI = 0.15     # gölgede kalan yerler tamamen kararmasın diye
AO_ETKISI = 0.6        # karşılaştırmada AO'nun ne kadar karartacağı (0 = hiç, 1 = tam)
KARSILASTIRMA_MODU = 4


# --------------------------------------------------------------------------
# Saf NumPy hesapları (pygame olmadan da test edilebilir)
# --------------------------------------------------------------------------

def boyutlandir(dizi, yeni_h, yeni_w):
    """Bu fonksiyon görseli en yakın komşu yöntemiyle yeniden boyutlandırır.

    Her hedef satır/sütun için kaynakta karşılık gelen indeks hesaplanır ve
    dizi bu indekslerle tek seferde seçilir (döngü yok). Sadece ekranda
    göstermek için kullanılır; kaydedilen çıktılar asıl boyuttadır.
    """
    h, w = dizi.shape[:2]
    satirlar = (np.arange(yeni_h) * h / yeni_h).astype(np.int64)
    sutunlar = (np.arange(yeni_w) * w / yeni_w).astype(np.int64)
    return dizi[satirlar][:, sutunlar]


def normal_rgb_coz(normal_rgb):
    """Bu fonksiyon normal map rengini tekrar birim vektöre çevirir:
    n = renk / 255 * 2 - 1, ardından uzunluk 1 olacak şekilde normalize."""
    n = normal_rgb.astype(np.float64) / 255.0 * 2.0 - 1.0
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def isik_yonu(fare_x, fare_y, merkez_x, merkez_y, yaricap):
    """Bu fonksiyon fare konumundan ışık yönü vektörü üretir.

    Fare merkezdeyse ışık tam tepeden gelir (0, 0, z). Fare merkezden
    uzaklaştıkça x/y bileşenleri büyür, ışık yatay yöne yatar. Ekranda y aşağı
    doğru arttığı için dy'nin işareti çevrilir (normal map'te Y yukarı).
    """
    dx = (fare_x - merkez_x) / yaricap
    dy = -(fare_y - merkez_y) / yaricap
    v = np.array([dx, dy, ISIK_Z], dtype=np.float64)
    return v / np.linalg.norm(v)


def aydinlat(renk_0_1, normaller, isik):
    """Bu fonksiyon Lambert aydınlatması uygular: parlaklık = max(0, n . L).

    normaller (H, W, 3) @ isik (3,) -> her piksel için nokta çarpımı tek bir
    matris işlemiyle hesaplanır; piksel döngüsü yoktur.
    """
    lambert = np.clip(normaller @ isik, 0.0, None)
    parlaklik = ORTAM_ISIGI + (1.0 - ORTAM_ISIGI) * lambert
    return np.clip(renk_0_1 * parlaklik[..., np.newaxis], 0.0, 1.0)


def karsilastirma(veri, isik):
    """Bu fonksiyon aynı ışık altında iki görüntü üretir, çünkü haritaların
    katkısı ancak yan yana bakınca net görünür.

    sade    : Her pikselin normali düz (0, 0, 1) kabul edilir; height ve normal
              map yokmuş gibi. Işık yönü değişince tüm doku aynı oranda
              aydınlanır/kararır, kabartma hissi oluşmaz.
    haritali: Normal map'ten gelen normallerle Lambert aydınlatması, üstüne
              height map'ten türetilen ortam gölgesi (AO) ile çukurlar koyulaşır.
    """
    sade = aydinlat(veri["renk"], veri["duz_normaller"], isik)
    ao_carpani = 1.0 - AO_ETKISI * (1.0 - veri["ao"])
    haritali = aydinlat(veri["renk"], veri["normaller"], isik) * ao_carpani[..., np.newaxis]
    return sade, haritali


def onizleme_verisi(rgb, yukseklik, normal_rgb):
    """Bu fonksiyon önizlemede her karede yeniden kullanılacak dizileri bir kez
    hazırlar (ekran boyutuna küçültülmüş doku, normaller, height)."""
    h, w = yukseklik.shape
    olcek = ANA_BOYUT / max(h, w)
    ah, aw = max(1, round(h * olcek)), max(1, round(w * olcek))

    rgb = np.asarray(rgb)
    if rgb.ndim == 2:
        rgb = np.stack([rgb] * 3, axis=-1)
    height_rgb = np.stack([(yukseklik * 255).astype(np.uint8)] * 3, axis=-1)
    duz_normaller = np.zeros((ah, aw, 3))
    duz_normaller[..., 2] = 1.0
    return {
        "boyut": (aw, ah),
        "renk": boyutlandir(rgb[..., :3], ah, aw).astype(np.float64) / 255.0,
        "normaller": normal_rgb_coz(boyutlandir(normal_rgb, ah, aw)),
        "duz_normaller": duz_normaller,
        "ao": boyutlandir(ambient_occlusion(yukseklik), ah, aw),
        "orijinal_rgb": rgb[..., :3].astype(np.uint8),
        "normal_rgb": normal_rgb,
        "height_rgb": height_rgb,
    }


# --------------------------------------------------------------------------
# pygame kısmı
# --------------------------------------------------------------------------

def _yuzey(pygame, rgb_uint8):
    """NumPy (H, W, 3) dizisini pygame yüzeyine çevirir (pygame (W, H, 3) bekler)."""
    return pygame.surfarray.make_surface(np.ascontiguousarray(rgb_uint8.transpose(1, 0, 2)))


def ana_alan_genisligi(veri, mod):
    """Ana alanın genişliği: karşılaştırma modunda iki görüntü yan yana durur."""
    aw = veri["boyut"][0]
    return 2 * aw + KENAR_BOSLUK if mod == KARSILASTIRMA_MODU else aw


def pencere_boyutu(veri, mod=1):
    ah = veri["boyut"][1]
    genislik = KENAR_BOSLUK * 3 + ana_alan_genisligi(veri, mod) + KUCUK_BOYUT
    yukseklik = max(ah, 3 * (KUCUK_BOYUT + 22)) + KENAR_BOSLUK * 2 + 24
    return genislik, yukseklik


def _etiket(pygame, ekran, yazi_tipi, metin, x, y):
    """Görüntünün üstüne, okunabilsin diye koyu zeminli küçük bir etiket yazar."""
    yazi = yazi_tipi.render(metin, True, (255, 255, 255))
    zemin = pygame.Surface((yazi.get_width() + 10, yazi.get_height() + 6))
    zemin.set_alpha(170)
    zemin.fill((0, 0, 0))
    ekran.blit(zemin, (x, y))
    ekran.blit(yazi, (x + 5, y + 3))


def kucukleri_hazirla(pygame, veri):
    """Sağ paneldeki üç küçük önizleme yüzeyini bir kez üretir."""
    kucukler = []
    for ad, anahtar in (("Orijinal", "orijinal_rgb"), ("Height", "height_rgb"),
                        ("Normal", "normal_rgb")):
        yuzey = pygame.transform.smoothscale(_yuzey(pygame, veri[anahtar]),
                                             (KUCUK_BOYUT, KUCUK_BOYUT))
        kucukler.append((ad, yuzey))
    return kucukler


def kare_ciz(pygame, ekran, veri, kucukler, yazi_tipi, mod, fare):
    """Bu fonksiyon tek bir kareyi çizer. Mod 1 ve 4'te ışık fare konumundan hesaplanır."""
    aw, ah = veri["boyut"]
    ana_x, ana_y = KENAR_BOSLUK, KENAR_BOSLUK
    ana_genislik = ana_alan_genisligi(veri, mod)
    ekran.fill((30, 30, 34))

    # Işığın merkezi ana alanın ortası; karşılaştırmada iki görüntünün arası.
    isik = isik_yonu(fare[0], fare[1], ana_x + ana_genislik / 2, ana_y + ah / 2, max(aw, ah) / 2)
    isik_yazisi = f"isik=({isik[0]:+.2f}, {isik[1]:+.2f}, {isik[2]:+.2f})"

    if mod == KARSILASTIRMA_MODU:
        sade, haritali = karsilastirma(veri, isik)
        sag_x = ana_x + aw + KENAR_BOSLUK
        ekran.blit(_yuzey(pygame, (sade * 255).astype(np.uint8)), (ana_x, ana_y))
        ekran.blit(_yuzey(pygame, (haritali * 255).astype(np.uint8)), (sag_x, ana_y))
        _etiket(pygame, ekran, yazi_tipi, "Sade doku (haritasiz)", ana_x + 6, ana_y + 6)
        _etiket(pygame, ekran, yazi_tipi, "Normal + height (AO) eklenmis", sag_x + 6, ana_y + 6)
        baslik = f"4: Karsilastirma   {isik_yazisi}"
    elif mod == 1:
        goruntu = (aydinlat(veri["renk"], veri["normaller"], isik) * 255).astype(np.uint8)
        ekran.blit(_yuzey(pygame, goruntu), (ana_x, ana_y))
        baslik = f"1: Doku x aydinlatma   {isik_yazisi}"
    else:
        anahtar = "normal_rgb" if mod == 2 else "height_rgb"
        ana = pygame.transform.smoothscale(_yuzey(pygame, veri[anahtar]), (aw, ah))
        ekran.blit(ana, (ana_x, ana_y))
        baslik = "2: Sadece normal map" if mod == 2 else "3: Sadece height map"

    panel_x = ana_x + ana_genislik + KENAR_BOSLUK
    y = KENAR_BOSLUK
    for ad, yuzey in kucukler:
        ekran.blit(yazi_tipi.render(ad, True, (220, 220, 220)), (panel_x, y))
        ekran.blit(yuzey, (panel_x, y + 18))
        y += KUCUK_BOYUT + 22

    alt = ekran.get_height() - 22
    ekran.blit(yazi_tipi.render(baslik + "     [1/2/3/4 mod, ESC cikis]", True,
                                (240, 240, 160)), (KENAR_BOSLUK, alt))


def onizle(rgb, yukseklik, normal_rgb, en_fazla_kare=None):
    """Bu fonksiyon önizleme penceresini açar. Başarıda 0, açılamazsa 1 döndürür.

    en_fazla_kare: test için; verilirse o kadar kare çizip kendiliğinden kapanır.
    Ekran olmayan ortamlarda (ör. uzak sunucu) pencere açılamaz; bu durumda
    program çökmez, anlaşılır bir mesaj yazıp çıkar.
    """
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    try:
        import pygame
    except ImportError:
        print("Önizleme için pygame gerekli (pip install -r requirements.txt).")
        return 1

    veri = onizleme_verisi(rgb, yukseklik, normal_rgb)
    try:
        pygame.init()
        ekran = pygame.display.set_mode(pencere_boyutu(veri))
        pygame.display.set_caption("Doku araci - isik onizlemesi")
        yazi_tipi = pygame.font.Font(None, 20)
    except pygame.error as hata:
        print(f"Önizleme penceresi açılamadı: {hata}")
        print("Görüntü ekranı olmayan bir ortamda olabilirsiniz; haritalar yine de kaydedildi.")
        pygame.quit()
        return 1

    kucukler = kucukleri_hazirla(pygame, veri)
    mod_tuslari = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_4: KARSILASTIRMA_MODU}
    saat = pygame.time.Clock()
    mod, kare = 1, 0
    calisiyor = True
    while calisiyor:
        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                calisiyor = False
            elif olay.type == pygame.KEYDOWN:
                if olay.key == pygame.K_ESCAPE:
                    calisiyor = False
                elif olay.key in mod_tuslari:
                    yeni_mod = mod_tuslari[olay.key]
                    # Karşılaştırmaya girerken/çıkarken pencere genişliği değişir.
                    if (yeni_mod == KARSILASTIRMA_MODU) != (mod == KARSILASTIRMA_MODU):
                        ekran = pygame.display.set_mode(pencere_boyutu(veri, yeni_mod))
                    mod = yeni_mod

        kare_ciz(pygame, ekran, veri, kucukler, yazi_tipi, mod, pygame.mouse.get_pos())
        pygame.display.flip()
        saat.tick(60)

        kare += 1
        if en_fazla_kare is not None and kare >= en_fazla_kare:
            calisiyor = False

    pygame.quit()
    return 0
