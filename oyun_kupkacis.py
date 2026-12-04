"""3. Gün: El jestleriyle kontrol edilen pygame oyunu.

Akış (her karede, tek döngüde):
  kameradan kare al -> 320x240'a küçült -> el maskesi (el_maskesi.py)
  -> parmak sayısı ve yön (jest.py) -> jest -> oyuncuyu hareket ettir
  -> engelleri ilerlet -> çarpışma kontrolü -> ekranı çiz

Oyun: sağdan gelen ve yukarıdan düşen engellerden kaç. Skor = hayatta kalma süresi.
Program açılınca oyun hemen başlamaz: önce arka planı kaydetmek ve jestleri denemek
için başlangıç ekranı gelir, ENTER ile başlanır.

Çalıştır:  python oyun_kupkacis.py   (eski küp kaçış oyunu; yeni oyun: python oyun.py)
Tuşlar:    B = arka planı kaydet (elin kutuda DEĞİLKEN), ENTER = oyunu başlat,
           R = yeniden başla, ESC = çıkış
           Klavye yedeği: sol/sağ ok = hareket, boşluk veya yukarı ok = zıpla
"""
import random
import time
from collections import deque

import cv2
import pygame

from el_maskesi import ROI, VARSAYILAN_ALT, VARSAYILAN_UST, arka_plan_kaydet, maske_uret
from jest import PENCERE, ciz, el_analiz, jest_bul, jest_yumusat, parmak_yonu

# --- Oyun ayarları ---
GENISLIK, YUKSEKLIK = 800, 500
ZEMIN_Y = 440          # zeminin üst kenarı (oyuncu ve sağdan gelen engeller burada durur)
FPS = 30               # hedef kare hızı; aşağıdaki hızlar 30 FPS'teki bir kare içindir
OYUNCU_HIZI = 8        # sağa/sola her karede kaç piksel gidilir
ZIPLAMA_HIZI = -17     # zıplama anındaki dikey hız (eksi = yukarı)
YERCEKIMI = 1          # her karede dikey hıza eklenir, oyuncuyu aşağı çeker
# Kamera karanlıkta yavaşlayıp 30 FPS veremezse oyun da yavaşlamasın diye
# hareketler "geçen süre / normal kare süresi" ile ölçeklenir. En fazla 3 kat:
# tek bir uzun takılmada engeller oyuncunun içinden atlayıp geçmesin.
MAX_OLCEK = 3

# --- Zorluk ayarları (oyunu kolaylaştırmak/zorlaştırmak için bunlarla oyna) ---
ILK_ENGEL_SURESI = 2.5        # oyun başladıktan kaç saniye sonra ilk engel gelsin
ENGEL_ARALIGI = (1.2, 2.2)    # iki engel arasındaki süre (sn), bu aralıkta rastgele
# Zemin engelleri arasında en az bu kadar süre olsun. Zıplama havada ~1,1 sn sürer,
# jesti değiştirmek (açık el) ve yumuşatma da ~0,5 sn gecikme ekler; daha kısa arayla
# gelen iki zemin engelinin ikincisinden kaçmak imkânsız olur. Süre dolmadıysa
# zemin engeli yerine yukarıdan blok düşer.
ZEMIN_ENGEL_ARALIGI = 2.0
ZEMIN_ENGEL_HIZI = 5          # sağdan gelen kutunun hızı (piksel/kare, zorluk 1'de)
DUSEN_ENGEL_HIZI = 4          # yukarıdan düşen bloğun hızı (piksel/kare, zorluk 1'de)
ZEMIN_ENGEL_YUKSEKLIK = (25, 45)  # zemin engellerinin yüksekliği (piksel)
ZORLUK_ARTIS_SURESI = 60      # her bu kadar saniyede engeller bir kat hızlanır
MAX_ZORLUK = 1.8              # zorluk bu değerin üstüne çıkmaz

# --- Kamera ayarları ---
# Küçük çözünürlük = görüntü işleme daha hızlı, oyun takılmaz.
KAMERA_BOYUT = (320, 240)
# El kutusu: el_maskesi.py'deki 640x480 kutusunun yarısı (320x240 kare için).
# Böylece kutu bir yerde değişince oyundaki de aynı oranda değişir.
KAMERA_ROI = tuple(deger // 2 for deger in ROI)
ONIZLEME_BOYUT = (200, 150)  # köşedeki kamera önizlemesinin ekrandaki boyutu

# Renkler (RGB)
GOK, ZEMIN_RENGI = (190, 225, 250), (90, 160, 80)
OYUNCU_RENGI, ENGEL_RENGI = (40, 80, 200), (210, 50, 50)
SIYAH, BEYAZ = (20, 20, 20), (255, 255, 255)


def kamera_ac():
    """Kamerayı 320x240'ta açar. Kamera yoksa None döner (oyun klavyeyle oynanır)."""
    kamera = cv2.VideoCapture(0)
    if not kamera.isOpened():
        return None
    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, KAMERA_BOYUT[0])
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, KAMERA_BOYUT[1])
    return kamera


def kameradan_jest(kamera, arka_plan, gecmis):
    """Kameradan bir kare okuyup jesti bulur: (çizimli kare, jest, temiz ROI).

    Kare okunamazsa (None, "YOK", None) döner.
    """
    ok, kare = kamera.read()
    if not ok:
        return None, "YOK", None

    # 1) Aynala ve küçült: kamera 320x240'ı desteklemese bile boyut sabit kalsın
    kare = cv2.resize(cv2.flip(kare, 1), KAMERA_BOYUT)

    # 2) El kutusunu (ROI) kes, maskeyi üret (1. gün)
    x, y, w, h = KAMERA_ROI
    roi = kare[y:y + h, x:x + w]
    temiz_roi = roi.copy()  # çizimsiz hali; B'ye basılınca arka plan olarak kaydedilir
    maske = maske_uret(roi, VARSAYILAN_ALT, VARSAYILAN_UST, arka_plan)

    # 3) Parmak sayısı, yön ve jest (2. gün); son 7 karenin çoğunluğu ile yumuşat
    parmak, kontur, dipler = el_analiz(maske)
    yon, merkez, uc = parmak_yonu(kontur) if parmak in (1, 2) else (None, None, None)
    jest = jest_yumusat(gecmis, jest_bul(parmak, yon))

    # 4) Önizleme için konturu ve kutuyu kareye çiz
    ciz(roi, kontur, dipler, merkez, uc)
    cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 255, 0), 2)
    return kare, jest, temiz_roi


def kareyi_yuzeye_cevir(kare):
    """OpenCV karesini (BGR, numpy) pygame yüzeyine (RGB) çevirir ve küçültür."""
    kucuk = cv2.resize(kare, ONIZLEME_BOYUT)
    rgb = cv2.cvtColor(kucuk, cv2.COLOR_BGR2RGB)  # OpenCV BGR, pygame RGB kullanır
    return pygame.image.frombuffer(rgb.tobytes(), ONIZLEME_BOYUT, "RGB")


def yeni_oyun():
    """Oyunun başlangıç durumunu döndürür (R ile yeniden başlarken de kullanılır)."""
    return {
        "oyuncu": pygame.Rect(100, ZEMIN_Y - 50, 40, 50),
        "dikey_hiz": 0,
        "engeller": [],           # her engel: {"rect": Rect, "vx": yatay hız, "vy": dikey hız}
        "baslangic": time.time(),
        "sonraki_engel": time.time() + ILK_ENGEL_SURESI,
        "son_zemin_engeli": 0.0,  # son zemin engelinin eklendiği an (aralık kontrolü için)
        "bitti": False,
        "skor": 0.0,
    }


def engel_ekle(durum, zorluk, simdi):
    """Rastgele bir engel ekler: ya sağdan gelen kutu ya da yukarıdan düşen blok.

    Son zemin engelinden beri ZEMIN_ENGEL_ARALIGI geçmediyse zemin engeli eklenmez,
    yerine düşen blok gelir; böylece art arda kaçılamayacak iki kutu gelmez.
    """
    # FRect: konumu ondalıklı tutan dikdörtgen. Rect tam sayıya yuvarlar; o zaman 5,4 ve
    # 5,5 piksel/kare hızlar 5 ve 6'ya dönüşür, arkadaki engel öndekine yetişebilir.
    zemin_olabilir = simdi - durum["son_zemin_engeli"] >= ZEMIN_ENGEL_ARALIGI
    if zemin_olabilir and random.random() < 0.5:
        # Sağdan gelen, zeminde duran kutu: üstünden zıplanır
        yukseklik = random.randint(*ZEMIN_ENGEL_YUKSEKLIK)
        rect = pygame.FRect(GENISLIK, ZEMIN_Y - yukseklik, 30, yukseklik)
        durum["engeller"].append({"rect": rect, "vx": -ZEMIN_ENGEL_HIZI * zorluk, "vy": 0})
        durum["son_zemin_engeli"] = simdi
    else:
        # Yukarıdan düşen blok: sağa/sola kaçılır
        rect = pygame.FRect(random.randint(20, GENISLIK - 60), -40, 40, 40)
        durum["engeller"].append({"rect": rect, "vx": 0, "vy": DUSEN_ENGEL_HIZI * zorluk})


def oyunu_guncelle(durum, yatay, zipla, olcek=1.0):
    """Bir karelik oyun mantığı: hareket, yerçekimi, engeller, çarpışma.

    yatay: -1 (sola), 0 (dur), +1 (sağa); zipla: True/False
    olcek: bu kare normalden kaç kat uzun sürdü (30 FPS'te 1; kare geç geldiyse daha büyük)
    """
    if durum["bitti"]:
        return
    simdi = time.time()
    durum["skor"] = simdi - durum["baslangic"]
    # Zorluk zamanla yavaşça artar ama bir sınırı vardır (oyun kaçılamaz hale gelmesin)
    zorluk = min(1 + durum["skor"] / ZORLUK_ARTIS_SURESI, MAX_ZORLUK)
    oyuncu = durum["oyuncu"]

    # 1) Yatay hareket: ekrandan çıkmasın diye kenarlarda sınırla
    oyuncu.x += round(yatay * OYUNCU_HIZI * olcek)
    oyuncu.x = max(0, min(GENISLIK - oyuncu.width, oyuncu.x))

    # 2) Zıplama ve yerçekimi: sadece yerdeyken zıplanabilir
    yerde = oyuncu.bottom >= ZEMIN_Y
    if zipla and yerde:
        durum["dikey_hiz"] = ZIPLAMA_HIZI
    durum["dikey_hiz"] += YERCEKIMI * olcek
    oyuncu.y += round(durum["dikey_hiz"] * olcek)
    if oyuncu.bottom >= ZEMIN_Y:  # zemine çarpınca dur
        oyuncu.bottom = ZEMIN_Y
        durum["dikey_hiz"] = 0

    # 3) Zamanı gelince yeni engel ekle (zorluk arttıkça daha sık)
    if simdi >= durum["sonraki_engel"]:
        engel_ekle(durum, zorluk, simdi)
        durum["sonraki_engel"] = simdi + random.uniform(*ENGEL_ARALIGI) / zorluk

    # 4) Engelleri ilerlet, ekrandan çıkanları sil
    for engel in durum["engeller"]:
        engel["rect"].x += engel["vx"] * olcek
        engel["rect"].y += engel["vy"] * olcek
    durum["engeller"] = [e for e in durum["engeller"]
                         if e["rect"].right > 0 and e["rect"].top < ZEMIN_Y]

    # 5) Çarpışma: oyuncu herhangi bir engele değerse oyun biter
    if any(oyuncu.colliderect(e["rect"]) for e in durum["engeller"]):
        durum["bitti"] = True


def oyunu_ciz(ekran, yazi, buyuk_yazi, durum, onizleme, jest, kamera_var, arka_plan_var):
    """Oyun sahnesini, skoru, kamera önizlemesini ve jest yazısını çizer."""
    # Sahne: gökyüzü, zemin, oyuncu, engeller
    ekran.fill(GOK)
    pygame.draw.rect(ekran, ZEMIN_RENGI, (0, ZEMIN_Y, GENISLIK, YUKSEKLIK - ZEMIN_Y))
    pygame.draw.rect(ekran, OYUNCU_RENGI, durum["oyuncu"])
    for engel in durum["engeller"]:
        pygame.draw.rect(ekran, ENGEL_RENGI, engel["rect"])

    # Skor (sol üst)
    ekran.blit(yazi.render(f"Skor: {durum['skor']:.1f} sn", True, SIYAH), (10, 10))

    # Kamera önizlemesi ve algılanan jest (sağ üst köşe)
    kx = GENISLIK - ONIZLEME_BOYUT[0] - 10
    if onizleme is not None:
        ekran.blit(onizleme, (kx, 10))
        pygame.draw.rect(ekran, SIYAH, (kx, 10, *ONIZLEME_BOYUT), 2)
        ekran.blit(yazi.render(f"Jest: {jest}", True, SIYAH), (kx, ONIZLEME_BOYUT[1] + 15))
        if not arka_plan_var:
            ekran.blit(yazi.render("B: arka planı kaydet", True, ENGEL_RENGI),
                       (kx, ONIZLEME_BOYUT[1] + 40))
    elif not kamera_var:
        uyari = yazi.render("Kamera yok: klavye ile oyna", True, ENGEL_RENGI)
        ekran.blit(uyari, (GENISLIK - uyari.get_width() - 10, 10))

    # Klavye yardımı (sol üst, skorun altında)
    ekran.blit(yazi.render("Ok tuşları + boşluk da çalışır", True, SIYAH), (10, 40))

    # Oyun bitti ekranı (başlangıç ekranı ayrıca baslangic_ekrani_ciz ile çizilir)
    if durum["bitti"]:
        mesaj = buyuk_yazi.render(f"Oyun bitti! Skor: {durum['skor']:.1f} sn", True, ENGEL_RENGI)
        alt_mesaj = yazi.render("R: yeniden başla   ESC: çıkış", True, SIYAH)
        ekran.blit(mesaj, mesaj.get_rect(center=(GENISLIK // 2, YUKSEKLIK // 2 - 20)))
        ekran.blit(alt_mesaj, alt_mesaj.get_rect(center=(GENISLIK // 2, YUKSEKLIK // 2 + 25)))


def baslangic_ekrani_ciz(ekran, yazi, buyuk_yazi, kamera_var, arka_plan_var):
    """Oyun başlamadan önce adımları gösteren paneli çizer (sahnenin üstüne).

    Panel sol tarafa çizilir ki sağ üstteki kamera önizlemesi görünmeye devam etsin
    ve oyuncu jestlerini başlamadan deneyebilsin.
    """
    if kamera_var:
        if arka_plan_var:
            arka_plan_satiri = ("Arka plan: KAYITLI (gerekirse B ile yenile)", (120, 255, 120))
        else:
            arka_plan_satiri = ("Arka plan: henüz kaydedilmedi", (255, 120, 120))
        satirlar = [
            ("1) Elini kameradaki yeşil kutudan çek", BEYAZ),
            ("2) B tuşuna bas: kutunun boş hali kaydedilir", BEYAZ),
            arka_plan_satiri,
            ("3) Elini kutuya koy, jestleri dene (sağ üstte görünür)", BEYAZ),
            ("   Yumruk: dur   Parmak sola/sağa: git   Açık el: zıpla", (200, 200, 200)),
            ("4) Hazır olunca ENTER'a bas", (255, 220, 0)),
        ]
    else:
        satirlar = [
            ("Kamera bulunamadı: klavye ile oynanır", (255, 120, 120)),
            ("Sol/sağ ok: hareket   Boşluk veya yukarı ok: zıpla", BEYAZ),
            ("Hazır olunca ENTER'a bas", (255, 220, 0)),
        ]

    # Yarı saydam koyu panel (yüksekliği satır sayısına göre): arkadaki sahne hafif görünsün
    panel = pygame.Surface((560, 90 + len(satirlar) * 34), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 170))
    ekran.blit(panel, (10, 80))

    ekran.blit(buyuk_yazi.render("El Jestleriyle Oyun", True, BEYAZ), (30, 95))
    for i, (metin, renk) in enumerate(satirlar):
        ekran.blit(yazi.render(metin, True, renk), (30, 160 + i * 34))


def main():
    pygame.init()
    ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK))
    pygame.display.set_caption("El Jestleriyle Oyun")
    saat = pygame.time.Clock()
    yazi = pygame.font.SysFont(None, 28)
    buyuk_yazi = pygame.font.SysFont(None, 56)

    kamera = kamera_ac()
    arka_plan = None
    gecmis = deque(maxlen=PENCERE)   # jest yumuşatma için son 7 kare
    durum = yeni_oyun()
    basladi = False  # ENTER'a basılana kadar başlangıç ekranı gösterilir, oyun ilerlemez
    jest, onizleme, temiz_roi = "YOK", None, None

    calisiyor = True
    while calisiyor:
        # 0) Kare süresi: tick en fazla FPS kadar döndürür ve son kareden beri geçen ms'yi verir.
        #    Kamera beklettiyse olcek > 1 olur ve hareketler o kadar büyür.
        olcek = min(saat.tick(FPS) * FPS / 1000, MAX_OLCEK)

        # 1) Olaylar: pencere kapatma ve tek seferlik tuşlar
        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                calisiyor = False
            elif olay.type == pygame.KEYDOWN:
                if olay.key == pygame.K_ESCAPE:
                    calisiyor = False
                elif olay.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not basladi:
                    # Oyunu başlat: süre ve engel zamanlayıcısı bu andan itibaren işler
                    durum = yeni_oyun()
                    basladi = True
                elif olay.key == pygame.K_r and basladi:
                    durum = yeni_oyun()
                elif olay.key == pygame.K_b and temiz_roi is not None:
                    arka_plan = arka_plan_kaydet(temiz_roi)
                    gecmis.clear()

        # 2) Kamera: kare al ve jesti bul (kamera yoksa jest hep YOK)
        if kamera is not None:
            kare, jest, temiz_roi = kameradan_jest(kamera, arka_plan, gecmis)
            onizleme = kareyi_yuzeye_cevir(kare) if kare is not None else None

        # 3) Jesti oyun komutuna çevir: SOL/SAG yatay hareket, ZIPLA zıplama, DUR/YOK sabit
        yatay = {"SOL": -1, "SAG": 1}.get(jest, 0)
        zipla = jest == "ZIPLA"

        # 4) Klavye yedeği: basılı tuş varsa jestin yerine geçer
        tuslar = pygame.key.get_pressed()
        if tuslar[pygame.K_LEFT]:
            yatay = -1
        if tuslar[pygame.K_RIGHT]:
            yatay = 1
        if tuslar[pygame.K_SPACE] or tuslar[pygame.K_UP]:
            zipla = True

        # 5) Oyunu ilerlet (sadece başladıysa) ve çiz
        if basladi:
            oyunu_guncelle(durum, yatay, zipla, olcek)
        oyunu_ciz(ekran, yazi, buyuk_yazi, durum, onizleme, jest,
                  kamera is not None, arka_plan is not None)
        if not basladi:
            baslangic_ekrani_ciz(ekran, yazi, buyuk_yazi, kamera is not None, arka_plan is not None)
        pygame.display.flip()

    if kamera is not None:
        kamera.release()
    pygame.quit()


if __name__ == "__main__":
    main()
