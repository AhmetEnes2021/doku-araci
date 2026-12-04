"""Taş-Kağıt-Makas: el jestiyle bilgisayara karşı oynanan oyun.

Akış (her karede, tek döngüde):
  kameradan kare al -> 320x240'a küçült -> el maskesi (el_maskesi.py)
  -> parmak sayısı (jest.py) -> hamle (TAŞ / KAĞIT / MAKAS / TANINMADI)
  -> son 8 karenin çoğunluk oyu -> geri sayım bitince ("AT!") hamle kilitlenir

Tur: "TAŞ... KAĞIT... MAKAS... AT!" geri sayımı. Geri sayım boyunca algılanan hamle
canlı yazılır, oyuncu yanlışı görüp düzeltebilir. "AT!" anında hamle kilitlenir ve
turun başında rastgele seçilmiş bilgisayar hamlesiyle karşılaştırılır.
Maç: ilk 3 puanı alan kazanır, beraberlik puan vermez.

Çalıştır:  python oyun.py        (eski küp kaçış oyunu: python oyun_kupkacis.py)
Tuşlar:    B = arka planı kaydet (elin kutuda DEĞİLKEN), ENTER = maçı başlat,
           R = maç bitince yeniden başla, ESC = çıkış
           Klavye yedeği (geri sayım sırasında): R = taş, P = kağıt, S = makas
"""
import random
import time
from collections import Counter, deque

import cv2
import pygame

from el_maskesi import ROI, VARSAYILAN_ALT, VARSAYILAN_UST, arka_plan_kaydet, maske_uret
from jest import ciz, el_analiz, parmak_yonu

# --- Oyun ayarları ---
GENISLIK, YUKSEKLIK = 800, 500
FPS = 30
GERI_SAYIM = ["TAŞ...", "KAĞIT...", "MAKAS...", "AT!"]
KELIME_SURESI = 0.7    # geri sayımda her kelime kaç saniye görünür
SONUC_SURESI = 2.0     # tur sonucu kaç saniye görünür
TEKRAR_SURESI = 1.5    # "Tekrar dene" mesajı kaç saniye görünür
MAC_PUANI = 3          # ilk bu kadar puanı alan maçı kazanır
KILIT_PENCERESI = 8    # hamle kilitlenirken son kaç karenin çoğunluğuna bakılır

# Hamleler (kodda Türkçe karaktersiz ad, ekranda düzgün ad)
HAMLELER = ["TAS", "KAGIT", "MAKAS"]
EKRAN_ADI = {"TAS": "TAŞ", "KAGIT": "KAĞIT", "MAKAS": "MAKAS", "TANINMADI": "TANINMADI"}
# Kim kimi yener: taş makası, makas kağıdı, kağıt taşı
YENER = {"TAS": "MAKAS", "MAKAS": "KAGIT", "KAGIT": "TAS"}
# Parmak sayısı -> hamle (tabloda olmayan sayılar TANINMADI)
PARMAK_HAMLE = {0: "TAS", 5: "KAGIT", 2: "MAKAS"}
# Klavye yedeği
KLAVYE_HAMLE = {pygame.K_r: "TAS", pygame.K_p: "KAGIT", pygame.K_s: "MAKAS"}

# --- Kamera ayarları ---
# Küçük çözünürlük = görüntü işleme daha hızlı, oyun takılmaz.
KAMERA_BOYUT = (320, 240)
# El kutusu: el_maskesi.py'deki 640x480 kutusunun yarısı (320x240 kare için).
KAMERA_ROI = tuple(deger // 2 for deger in ROI)
ONIZLEME_BOYUT = (160, 120)  # sağ alt köşedeki kamera önizlemesinin boyutu
ONIZLEME_KONUM = (GENISLIK - ONIZLEME_BOYUT[0] - 10, YUKSEKLIK - ONIZLEME_BOYUT[1] - 10)

# Renkler (RGB)
ARKA_RENK, PANEL_RENGI = (235, 240, 250), (255, 255, 255)
SIYAH, GRI, BEYAZ = (20, 20, 20), (120, 120, 120), (255, 255, 255)
YESIL, KIRMIZI, MAVI = (40, 150, 60), (200, 50, 50), (40, 80, 200)


# ---------------------------------------------------------------------------
# Oyun mantığı (kamera ve ekran olmadan test edilebilir)
# ---------------------------------------------------------------------------

def hamle_bul(parmak, yon=None):
    """Parmak sayısını taş-kağıt-makas hamlesine çevirir.

    0 parmak (yumruk) -> TAS, 5 parmak (açık avuç) -> KAGIT, 2 parmak -> MAKAS,
    el yok / 1 / 3 / 4 parmak -> TANINMADI.
    jest.py'deki yumruk düzeltmesi burada da kullanılır: 1-2 parmak sayılıp parmak
    aslında uzanmamışsa (yon == "UZANMAMIS"), bilek/kol ya da başparmak yüzünden
    yanlış sayılmış bir yumruktur -> TAS.
    """
    if parmak in (1, 2) and yon == "UZANMAMIS":
        return "TAS"
    return PARMAK_HAMLE.get(parmak, "TANINMADI")


def kazanani_bul(oyuncu, bilgisayar):
    """İki hamleden kazananı bulur: "OYUNCU", "BILGISAYAR" veya "BERABERE"."""
    if oyuncu == bilgisayar:
        return "BERABERE"
    if YENER[oyuncu] == bilgisayar:
        return "OYUNCU"
    return "BILGISAYAR"


def hamleyi_kilitle(gecmis):
    """Son karelerdeki hamlelerin çoğunluk oyunu döndürür (Counter ile).

    Tek karelik yanlış algılama sonucu değiştiremez. Geçmiş boşsa TANINMADI.
    gecmis: deque(maxlen=KILIT_PENCERESI) -> dolunca en eski kare kendiliğinden düşer.
    """
    if not gecmis:
        return "TANINMADI"
    return Counter(gecmis).most_common(1)[0][0]


def canli_hamle(durum, gecmis):
    """Şu an geçerli olan oyuncu hamlesi: bu turda klavyeyle seçildiyse o, yoksa kameradaki çoğunluk."""
    return durum["klavye_hamlesi"] or hamleyi_kilitle(gecmis)


def yeni_mac():
    """Maçın başlangıç durumunu döndürür (R ile yeniden başlarken de kullanılır)."""
    return {
        "asama": "BASLANGIC",     # BASLANGIC, GERI_SAYIM, SONUC, TEKRAR, MAC_BITTI
        "asama_zamani": 0.0,      # şu anki aşamanın başladığı an
        "oyuncu_puan": 0,
        "bilgisayar_puan": 0,
        "bilgisayar_hamlesi": None,
        "klavye_hamlesi": None,   # bu turda klavyeyle seçilen hamle (yoksa None)
        "son_tur": None,          # son turun sonucu: {"oyuncu", "bilgisayar", "kazanan"}
    }


def tur_baslat(durum, simdi):
    """Yeni tur başlatır: bilgisayarın hamlesini ŞİMDİ rastgele seçer ve geri sayımı başlatır.

    Bilgisayar hamlesini oyuncu daha jest yapmadan seçer, oyuncunun hamlesine hiç bakmaz
    (hile yapamaz). Hamle sadece "AT!" anında ekranda gösterilir.
    """
    durum["asama"] = "GERI_SAYIM"
    durum["asama_zamani"] = simdi
    durum["bilgisayar_hamlesi"] = random.choice(HAMLELER)
    durum["klavye_hamlesi"] = None


def turu_bitir(durum, oyuncu_hamlesi, simdi):
    """"AT!" anında çağrılır: kilitlenen hamleyi bilgisayarınkiyle karşılaştırır, skoru günceller.

    Hamle TANINMADI ise tur sayılmaz, "Tekrar dene" aşamasına geçilir.
    """
    durum["asama_zamani"] = simdi
    if oyuncu_hamlesi == "TANINMADI":
        durum["asama"] = "TEKRAR"
        return

    kazanan = kazanani_bul(oyuncu_hamlesi, durum["bilgisayar_hamlesi"])
    if kazanan == "OYUNCU":
        durum["oyuncu_puan"] += 1
    elif kazanan == "BILGISAYAR":
        durum["bilgisayar_puan"] += 1
    durum["son_tur"] = {"oyuncu": oyuncu_hamlesi, "bilgisayar": durum["bilgisayar_hamlesi"],
                        "kazanan": kazanan}
    durum["asama"] = "SONUC"


def mac_bitti_mi(durum):
    """Oyunculardan biri MAC_PUANI'na ulaştıysa True döndürür."""
    return max(durum["oyuncu_puan"], durum["bilgisayar_puan"]) >= MAC_PUANI


def durumu_guncelle(durum, simdi, oyuncu_hamlesi):
    """Zamana bakarak aşamayı ilerletir: geri sayım -> sonuç -> yeni tur veya maç sonu.

    oyuncu_hamlesi: şu anki canlı hamle; geri sayım bittiği anda kilitlenir.
    """
    gecen = simdi - durum["asama_zamani"]
    # "AT!" kelimesinin geldiği an: ilk üç kelime (TAŞ, KAĞIT, MAKAS) bitti
    at_ani = KELIME_SURESI * (len(GERI_SAYIM) - 1)

    if durum["asama"] == "GERI_SAYIM" and gecen >= at_ani:
        turu_bitir(durum, oyuncu_hamlesi, simdi)
    elif durum["asama"] == "SONUC" and gecen >= SONUC_SURESI:
        if mac_bitti_mi(durum):
            durum["asama"] = "MAC_BITTI"
        else:
            tur_baslat(durum, simdi)
    elif durum["asama"] == "TEKRAR" and gecen >= TEKRAR_SURESI:
        tur_baslat(durum, simdi)


# ---------------------------------------------------------------------------
# Kamera
# ---------------------------------------------------------------------------

def kamera_ac():
    """Kamerayı 320x240'ta açar. Açılamazsa None döner (oyun klavye moduyla açılır)."""
    try:
        kamera = cv2.VideoCapture(0)
    except cv2.error:
        return None
    if not kamera.isOpened():
        return None
    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, KAMERA_BOYUT[0])
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, KAMERA_BOYUT[1])
    return kamera


def kameradan_hamle(kamera, arka_plan):
    """Kameradan bir kare okuyup o karedeki hamleyi bulur: (çizimli kare, hamle, temiz ROI).

    Kare okunamazsa çökmez: (None, "TANINMADI", None) döner.
    """
    ok, kare = kamera.read()
    if not ok or kare is None:
        return None, "TANINMADI", None

    # 1) Aynala ve küçült: kamera 320x240'ı desteklemese bile boyut sabit kalsın
    kare = cv2.resize(cv2.flip(kare, 1), KAMERA_BOYUT)

    # 2) El kutusunu (ROI) kes, maskeyi üret (el_maskesi.py)
    x, y, w, h = KAMERA_ROI
    roi = kare[y:y + h, x:x + w]
    temiz_roi = roi.copy()  # çizimsiz hali; B'ye basılınca arka plan olarak kaydedilir
    maske = maske_uret(roi, VARSAYILAN_ALT, VARSAYILAN_UST, arka_plan)

    # 3) Parmak sayısı (jest.py); 1-2 parmaksa parmak gerçekten uzanmış mı diye bak
    parmak, kontur, dipler = el_analiz(maske)
    yon, merkez, uc = parmak_yonu(kontur) if parmak in (1, 2) else (None, None, None)
    hamle = hamle_bul(parmak, yon)

    # 4) Önizleme için konturu ve kutuyu kareye çiz
    ciz(roi, kontur, dipler, merkez, uc)
    cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 255, 0), 2)
    return kare, hamle, temiz_roi


def kareyi_yuzeye_cevir(kare):
    """OpenCV karesini (BGR, numpy) pygame yüzeyine (RGB) çevirir ve küçültür."""
    kucuk = cv2.resize(kare, ONIZLEME_BOYUT)
    rgb = cv2.cvtColor(kucuk, cv2.COLOR_BGR2RGB)  # OpenCV BGR, pygame RGB kullanır
    return pygame.image.frombuffer(rgb.tobytes(), ONIZLEME_BOYUT, "RGB")


# ---------------------------------------------------------------------------
# Çizim
# ---------------------------------------------------------------------------

def ortaya_yaz(ekran, font, metin, renk, merkez):
    """Metni verilen merkez noktasına ortalayarak yazar."""
    yuzey = font.render(metin, True, renk)
    ekran.blit(yuzey, yuzey.get_rect(center=merkez))


def taraf_ciz(ekran, fontlar, x, baslik, hamle, renk):
    """Bir oyuncunun panelini çizer: başlık (Sen / Bilgisayar) ve hamlesi büyük yazıyla."""
    yazi, orta_yazi, buyuk_yazi = fontlar
    panel = pygame.Rect(x, 90, 330, 190)
    pygame.draw.rect(ekran, PANEL_RENGI, panel, border_radius=12)
    pygame.draw.rect(ekran, renk, panel, 3, border_radius=12)
    ortaya_yaz(ekran, orta_yazi, baslik, renk, (panel.centerx, panel.top + 30))
    ortaya_yaz(ekran, buyuk_yazi, hamle, SIYAH, (panel.centerx, panel.centery + 20))


def ekrani_ciz(ekran, fontlar, durum, oyuncu_hamlesi, onizleme, kamera_var, arka_plan_var, simdi):
    """Skoru, iki tarafın panelini, geri sayımı, durum mesajını ve kamera önizlemesini çizer."""
    yazi, orta_yazi, buyuk_yazi = fontlar
    ekran.fill(ARKA_RENK)
    asama = durum["asama"]

    # 1) Üstte skor
    ortaya_yaz(ekran, orta_yazi,
               f"Sen {durum['oyuncu_puan']}  -  {durum['bilgisayar_puan']} Bilgisayar",
               SIYAH, (GENISLIK // 2, 30))
    ortaya_yaz(ekran, yazi, f"İlk {MAC_PUANI} puanı alan kazanır", GRI, (GENISLIK // 2, 62))

    # 2) Ortada iki taraf. Geri sayımda oyuncunun canlı hamlesi, bilgisayarın "?" görünür;
    #    sonuçta kilitlenen iki hamle görünür.
    son = durum["son_tur"]
    if asama == "GERI_SAYIM":
        sen, pc = EKRAN_ADI[oyuncu_hamlesi], "?"
    elif asama in ("SONUC", "MAC_BITTI") and son is not None:
        sen, pc = EKRAN_ADI[son["oyuncu"]], EKRAN_ADI[son["bilgisayar"]]
    else:
        sen, pc = "-", "-"
    taraf_ciz(ekran, fontlar, 40, "Sen", sen, MAVI)
    taraf_ciz(ekran, fontlar, 430, "Bilgisayar", pc, KIRMIZI)

    # 3) Ortada geri sayım kelimesi veya tur sonucu
    orta = (GENISLIK // 2, 330)
    if asama == "BASLANGIC":
        ortaya_yaz(ekran, buyuk_yazi, "Taş - Kağıt - Makas", SIYAH, orta)
    elif asama == "GERI_SAYIM":
        sira = min(int((simdi - durum["asama_zamani"]) / KELIME_SURESI), len(GERI_SAYIM) - 1)
        ortaya_yaz(ekran, buyuk_yazi, GERI_SAYIM[sira], SIYAH, orta)
    elif asama == "SONUC":
        metin, renk = {"OYUNCU": ("AT!  Kazandın", YESIL),
                       "BILGISAYAR": ("AT!  Kaybettin", KIRMIZI),
                       "BERABERE": ("AT!  Berabere", GRI)}[son["kazanan"]]
        ortaya_yaz(ekran, buyuk_yazi, metin, renk, orta)
    elif asama == "TEKRAR":
        ortaya_yaz(ekran, buyuk_yazi, "Tekrar dene", KIRMIZI, orta)
    elif asama == "MAC_BITTI":
        if durum["oyuncu_puan"] > durum["bilgisayar_puan"]:
            ortaya_yaz(ekran, buyuk_yazi, "MAÇI KAZANDIN!", YESIL, orta)
        else:
            ortaya_yaz(ekran, buyuk_yazi, "MAÇI KAYBETTİN!", KIRMIZI, orta)

    # 4) Altta durum mesajı (aşamaya göre ne yapılacağı)
    if asama == "BASLANGIC":
        if kamera_var and not arka_plan_var:
            mesaj = "Elini kutudan çek, B'ye bas; sonra ENTER."
        else:
            mesaj = "ENTER ile maçı başlat."
    elif asama == "GERI_SAYIM":
        mesaj = f"Algılanan: {EKRAN_ADI[oyuncu_hamlesi]}"
    elif asama == "TEKRAR":
        mesaj = "Jest tanınmadı, tur sayılmadı."
    elif asama == "MAC_BITTI":
        mesaj = "R: yeniden başla   ESC: çıkış"
    else:
        mesaj = ""
    ekran.blit(orta_yazi.render(mesaj, True, SIYAH), (20, 385))
    ekran.blit(yazi.render("Yumruk = TAŞ   Açık avuç = KAĞIT   İki parmak = MAKAS",
                           True, GRI), (20, 435))
    ekran.blit(yazi.render("Klavye: R = taş   P = kağıt   S = makas   (ESC: çıkış)",
                           True, GRI), (20, 465))

    # 5) Sağ alt köşe: kamera önizlemesi ve algılanan hamle (kamera yoksa uyarı)
    kx, ky = ONIZLEME_KONUM
    if onizleme is not None:
        ekran.blit(onizleme, (kx, ky))
        pygame.draw.rect(ekran, SIYAH, (kx, ky, *ONIZLEME_BOYUT), 2)
        ortaya_yaz(ekran, yazi, EKRAN_ADI[oyuncu_hamlesi], SIYAH,
                   (kx + ONIZLEME_BOYUT[0] // 2, ky - 14))
        if not arka_plan_var:
            ortaya_yaz(ekran, yazi, "B: arka plan", KIRMIZI, (kx + ONIZLEME_BOYUT[0] // 2, ky - 38))
    else:
        # Kamera hiç açılmadıysa klavye modu; açık ama kare gelmiyorsa onu söyle
        satirlar = ("Kamera yok,", "klavye modu") if not kamera_var else ("Kamera karesi", "alınamıyor")
        ortaya_yaz(ekran, yazi, satirlar[0], KIRMIZI, (kx + ONIZLEME_BOYUT[0] // 2, ky + 40))
        ortaya_yaz(ekran, yazi, satirlar[1], KIRMIZI, (kx + ONIZLEME_BOYUT[0] // 2, ky + 66))


# ---------------------------------------------------------------------------
# Ana döngü
# ---------------------------------------------------------------------------

def main():
    """Pencereyi açar; her karede tuşları okur, kameradan hamleyi bulur, oyunu ilerletir ve çizer."""
    pygame.init()
    ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK))
    pygame.display.set_caption("Taş Kağıt Makas - El Jestleri")
    saat = pygame.time.Clock()
    fontlar = (pygame.font.SysFont(None, 28), pygame.font.SysFont(None, 40),
               pygame.font.SysFont(None, 64))

    kamera = kamera_ac()
    arka_plan = None
    gecmis = deque(maxlen=KILIT_PENCERESI)  # son 8 karenin hamlesi (kilitleme için)
    durum = yeni_mac()
    onizleme, temiz_roi = None, None

    calisiyor = True
    while calisiyor:
        saat.tick(FPS)
        simdi = time.time()

        # 1) Olaylar: pencere kapatma ve tuşlar
        for olay in pygame.event.get():
            if olay.type == pygame.QUIT:
                calisiyor = False
            elif olay.type == pygame.KEYDOWN:
                if olay.key == pygame.K_ESCAPE:
                    calisiyor = False
                elif olay.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and durum["asama"] == "BASLANGIC":
                    tur_baslat(durum, simdi)
                elif olay.key == pygame.K_r and durum["asama"] == "MAC_BITTI":
                    # Maç bittiyse R yeniden başlatır (oyun sırasında R = taş)
                    durum = yeni_mac()
                    tur_baslat(durum, simdi)
                elif olay.key in KLAVYE_HAMLE and durum["asama"] == "GERI_SAYIM":
                    durum["klavye_hamlesi"] = KLAVYE_HAMLE[olay.key]
                elif olay.key == pygame.K_b and temiz_roi is not None:
                    arka_plan = arka_plan_kaydet(temiz_roi)
                    gecmis.clear()  # eski maskeyle bulunan hamleler kilitlemeyi etkilemesin

        # 2) Kamera: kare al, hamleyi bul ve geçmişe ekle. Kare alınamazsa TANINMADI eklenir.
        if kamera is not None:
            kare, hamle, roi = kameradan_hamle(kamera, arka_plan)
            gecmis.append(hamle)
            if kare is not None:
                onizleme = kareyi_yuzeye_cevir(kare)
                temiz_roi = roi

        # 3) Canlı hamle (klavye ya da son 8 karenin çoğunluğu) ve aşamayı ilerlet.
        #    Geri sayım bittiği karede bu hamle kilitlenir.
        oyuncu_hamlesi = canli_hamle(durum, gecmis)
        durumu_guncelle(durum, simdi, oyuncu_hamlesi)

        # 4) Çiz
        ekrani_ciz(ekran, fontlar, durum, oyuncu_hamlesi, onizleme,
                   kamera is not None, arka_plan is not None, simdi)
        pygame.display.flip()

    if kamera is not None:
        kamera.release()
    pygame.quit()


if __name__ == "__main__":
    main()
