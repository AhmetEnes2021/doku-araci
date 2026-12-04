"""2. Gün: Kontur analizi ile parmak sayma ve jest tanıma.

Akış:
  el maskesi (el_maskesi.py) -> en büyük kontur -> convex hull
  -> convexity defects (parmak araları) -> parmak sayısı
  -> (1-2 parmaksa) avuç merkezine göre parmak uzanmış mı, yönü ne -> jest
  -> son 7 karenin en sık jesti ile titremeyi azalt

Çalıştır:  python jest.py   (test modu: kontur, hull, parmak sayısı ve jest çizilir)
Tuşlar:    b = arka planı kaydet (elin kutuda DEĞİLKEN bas), q veya ESC = çıkış
"""
import math
from collections import Counter, deque

import cv2
import numpy as np

from el_maskesi import (ROI, VARSAYILAN_ALT, VARSAYILAN_UST, arka_plan_kaydet, ayar_paneli,
                        maske_uret, slider_oku, slider_penceresi)

# Kontur, maske alanının en az bu kadarını kaplamıyorsa "el yok" sayılır.
# Oran kullanıyoruz ki farklı çözünürlükte (oyunda 320x240) de çalışsın.
MIN_EL_ORANI = 0.05

# Parmak arası (defect) sayılma şartları:
#   derinlik > el yüksekliğinin %15'i  (sığ girintiler, kenar pürüzleri elenir)
#   açı < 90 derece                    (iki parmak arasındaki V şekli dardır)
MIN_DERINLIK_ORANI = 0.15
MAX_ACI = 90

# Hiç defect yoksa: kontur alanı / hull alanı (doluluk) bu değerden büyükse yumruk.
# Yumruk dolgun bir şekildir (oran 1'e yakın), tek parmak kalkınca yanlarda boşluk oluşur.
YUMRUK_DOLULUK = 0.9

# Parmak gerçekten uzanmış mı: parmak ucu avuç merkezinden en az "avuç yarıçapı x 1,7"
# uzakta olmalı. Yumrukta en uzak nokta yumruğun köşesidir ve bu orana ulaşmaz.
# (Avuç yarıçapı = avucun içine sığan en büyük dairenin yarıçapı, mesafe dönüşümüyle bulunur.)
PARMAK_UZUNLUK_ORANI = 1.7

# Tek parmağın yönü: avuç merkezinden parmak ucuna giden ok dikeyden bu açıdan
# (derece) fazla yatmışsa parmak yana bakıyordur (SAG/SOL). Daha azsa yukarı bakıyordur (YOK).
YON_ACISI = 30

# Titremeyi azaltmak için bakılan son kare sayısı
PENCERE = 7

# Parmak sayısı -> jest adı. 1 parmak tabloda yok, onun jesti parmağın yönünden gelir.
JESTLER = {0: "DUR", 5: "ZIPLA"}


def en_buyuk_kontur(maske):
    """Maskedeki en büyük beyaz bölgenin konturunu döndürür, el yoksa None."""
    # RETR_EXTERNAL: sadece dış sınırlar (elin içindeki deliklerle ilgilenmiyoruz)
    konturlar, _ = cv2.findContours(maske, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not konturlar:
        return None

    # En büyük alanlı kontur eldir; küçükler gürültüdür
    kontur = max(konturlar, key=cv2.contourArea)
    if cv2.contourArea(kontur) < MIN_EL_ORANI * maske.size:
        return None
    return kontur


def aci_hesapla(bas, son, dip):
    """Dip noktasındaki açıyı (derece) kosinüs teoremiyle hesaplar."""
    # Üçgenin kenarları: a = parmak uçları arası, b ve c = uçlardan dibe
    a = math.dist(bas, son)
    b = math.dist(bas, dip)
    c = math.dist(son, dip)
    if b * c == 0:
        return 180.0
    cos_deger = (b ** 2 + c ** 2 - a ** 2) / (2 * b * c)
    cos_deger = max(-1.0, min(1.0, cos_deger))  # yuvarlama hatasına karşı sınırla
    return math.degrees(math.acos(cos_deger))


def parmak_say(kontur):
    """Konturdan parmak sayısını ve parmak arası dip noktalarını döndürür."""
    # 1) Convex hull: konturu saran en küçük dışbükey çokgen (lastik bant gibi).
    #    returnPoints=False -> nokta yerine kontur indeksleri (defect hesabı bunu ister)
    hull_indeksleri = cv2.convexHull(kontur, returnPoints=False)

    # 2) Convexity defects: hull ile kontur arasındaki girintiler (parmak araları).
    #    Kontur kendini keserse OpenCV hata verebilir, o zaman defect yok sayarız.
    try:
        defectler = cv2.convexityDefects(kontur, hull_indeksleri)
    except cv2.error:
        defectler = None

    # 3) Sadece gerçek parmak aralarını say: dar açılı ve yeterince derin olanlar
    _, _, _, el_yuksekligi = cv2.boundingRect(kontur)
    dipler = []
    if defectler is not None:
        # Her satır: başlangıç, bitiş, dip indeksi ve derinlik.
        # reshape: OpenCV 4 (N,1,4), OpenCV 5 (N,4) döndürür; ikisini de düz listeye çevir.
        for bas_i, son_i, dip_i, derinlik in defectler.reshape(-1, 4):
            bas = tuple(kontur[bas_i][0])
            son = tuple(kontur[son_i][0])
            dip = tuple(kontur[dip_i][0])
            derinlik = derinlik / 256.0  # OpenCV derinliği 256 ile çarpılmış verir
            if aci_hesapla(bas, son, dip) < MAX_ACI and derinlik > MIN_DERINLIK_ORANI * el_yuksekligi:
                dipler.append(dip)

    # 4) n parmak arası varsa n+1 parmak vardır (en fazla 5)
    if dipler:
        return min(len(dipler) + 1, 5), dipler

    # 5) Hiç parmak arası yok: yumruk mu, tek parmak mı? Doluluk oranına bak.
    hull_alani = cv2.contourArea(cv2.convexHull(kontur))
    doluluk = cv2.contourArea(kontur) / hull_alani if hull_alani > 0 else 1.0
    return (0 if doluluk > YUMRUK_DOLULUK else 1), dipler


def el_analiz(maske):
    """Maskeden (parmak sayısı, kontur, dipler) döndürür. El yoksa (None, None, [])."""
    kontur = en_buyuk_kontur(maske)
    if kontur is None:
        return None, None, []
    parmak, dipler = parmak_say(kontur)
    return parmak, kontur, dipler


def avuc_bul(kontur):
    """Avucun merkezini ve yarıçapını döndürür: ((cx, cy), yaricap).

    Mesafe dönüşümü (distanceTransform), elin her pikseline en yakın kenara olan
    uzaklığı yazar. En büyük değer avucun ortasındadır (parmaklar ve bilek incedir),
    o değer de avucun içine sığan en büyük dairenin yarıçapıdır.
    """
    # Sadece bu konturu içeren küçük bir maske çiz (başka lekeler karışmasın)
    x, y, w, h = cv2.boundingRect(kontur)
    el = np.zeros((h + 2, w + 2), np.uint8)
    cv2.drawContours(el, [kontur - (x - 1, y - 1)], -1, 255, -1)

    mesafe = cv2.distanceTransform(el, cv2.DIST_L2, 5)
    _, yaricap, _, (mx, my) = cv2.minMaxLoc(mesafe)
    return (mx + x - 1, my + y - 1), yaricap


def parmak_yonu(kontur):
    """1-2 parmak sayıldığında parmağın durumunu bulur: (yon, merkez, uc).

    yon: "SAG", "SOL", "YUKARI" (yana bakmıyor) veya
         "UZANMAMIS" (aslında uzanmış parmak yok, yumruk: bilek/kol yüzünden 1 sayılmış).
    """
    # 1) Avuç merkezi ve yarıçapı (mesafe dönüşümü). Ağırlık merkezinden daha iyi,
    #    çünkü kutuya giren bilek/kol ağırlık merkezini aşağı çeker, avuç merkezini çekmez.
    (cx, cy), yaricap = avuc_bul(kontur)
    if yaricap == 0:
        return "YUKARI", None, None

    # 2) Parmak ucu: merkezin ÜSTÜNDE kalan kontur noktalarından merkeze en uzak olanı.
    #    Alttakileri almıyoruz, çünkü bilek kutunun altına kadar uzanır ve en uzak nokta orası çıkar.
    noktalar = kontur.reshape(-1, 2)
    ustteki = noktalar[noktalar[:, 1] < cy]
    if len(ustteki) == 0:
        return "YUKARI", None, None
    uzakliklar = (ustteki[:, 0] - cx) ** 2 + (ustteki[:, 1] - cy) ** 2
    uc = ustteki[np.argmax(uzakliklar)]
    merkez, uc_nokta = (int(cx), int(cy)), (int(uc[0]), int(uc[1]))

    # 3) Parmak gerçekten uzanmış mı? Uç, avuç yarıçapının 1,7 katından yakınsa
    #    dışarı taşan bir parmak yoktur: bu bir yumruktur.
    if math.sqrt(uzakliklar.max()) < PARMAK_UZUNLUK_ORANI * yaricap:
        return "UZANMAMIS", merkez, uc_nokta

    # 4) Yön: merkezden uca giden okun dikeyle yaptığı açı (atan2 ile).
    #    Ok yeterince yatmışsa uç hangi taraftaysa o yön. Uç merkezin üstünde
    #    olduğu için dikey_fark her zaman pozitiftir.
    #    Görüntü aynalandığı için ekranın sağı kullanıcının da sağıdır.
    yatay_fark = uc[0] - cx
    dikey_fark = cy - uc[1]
    dikeyle_aci = math.degrees(math.atan2(abs(yatay_fark), dikey_fark))
    if dikeyle_aci < YON_ACISI:
        yon = "YUKARI"
    elif yatay_fark > 0:
        yon = "SAG"
    else:
        yon = "SOL"
    return yon, merkez, uc_nokta


def jest_bul(parmak, yon=None):
    """Parmak sayısı ve yönden jest adını bulur.

    0 parmak -> DUR, 5 parmak -> ZIPLA, 1-2 parmak -> parmağın baktığı yön (SOL/SAG).
    2 de dahil: yumruktan yana açılan başparmak ile yumruk arasındaki dar açı
    bazen parmak arası sayılır ve tek başparmak 2 parmak görünür.
    1-2 parmak sayılıp parmak aslında uzanmamışsa (yon = UZANMAMIS) -> yumruktur, DUR.
    El yoksa, parmak yukarı bakıyorsa veya 3-4 parmaksa -> YOK.
    """
    if parmak in (1, 2):
        if yon == "UZANMAMIS":
            return "DUR"
        return yon if yon in ("SOL", "SAG") else "YOK"
    return JESTLER.get(parmak, "YOK")


def jest_yumusat(gecmis, jest):
    """Jesti geçmişe ekler ve son karelerde en sık görülen jesti döndürür.

    Tek karelik yanlış algılamalar çoğunluğu değiştiremez, böylece titreme azalır.
    gecmis: deque(maxlen=PENCERE) -> dolunca en eski kare kendiliğinden düşer.
    """
    gecmis.append(jest)
    return Counter(gecmis).most_common(1)[0][0]


def ciz(goruntu, kontur, dipler, merkez=None, uc=None):
    """Konturu (yeşil), hull'u (mavi), parmak aralarını (kırmızı) ve
    1-2 parmak varsa avuç merkezinden parmak ucuna yön okunu (sarı) çizer."""
    if kontur is None:
        return
    cv2.drawContours(goruntu, [kontur], -1, (0, 255, 0), 2)
    cv2.drawContours(goruntu, [cv2.convexHull(kontur)], -1, (255, 0, 0), 2)
    for dip in dipler:
        cv2.circle(goruntu, (int(dip[0]), int(dip[1])), 6, (0, 0, 255), -1)
    if merkez is not None:
        cv2.circle(goruntu, merkez, 6, (0, 255, 255), -1)
        cv2.arrowedLine(goruntu, merkez, uc, (0, 255, 255), 2, tipLength=0.2)


def main():
    """Test modu: kameradan jest tanır ve sonucu ekrana çizer."""
    kamera = cv2.VideoCapture(0)
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı.")
    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    slider_penceresi()
    alt, ust = VARSAYILAN_ALT, VARSAYILAN_UST
    arka_plan = None  # B tuşuna basılana kadar sadece ten rengine bakılır
    x, y, w, h = ROI
    gecmis = deque(maxlen=PENCERE)

    while True:
        ok, kare = kamera.read()
        if not ok:
            break
        kare = cv2.flip(kare, 1)

        # 1. günün adımları: ROI -> maske (arka plan kayıtlıysa farkı da kullanılır)
        alt, ust = slider_oku()
        roi = kare[y:y + h, x:x + w]
        temiz_roi = roi.copy()  # çizimlerden önceki hali; B'ye basılınca arka plan bu olur
        maske = maske_uret(roi, alt, ust, arka_plan)

        # 2. günün adımları: kontur -> parmak sayısı -> (tek parmaksa) yön -> jest -> yumuşatma
        parmak, kontur, dipler = el_analiz(maske)
        yon, merkez, uc = parmak_yonu(kontur) if parmak in (1, 2) else (None, None, None)
        jest = jest_yumusat(gecmis, jest_bul(parmak, yon))

        # Çizim: roi, karenin bir parçası (view) olduğu için doğrudan kareye çizilir
        ciz(roi, kontur, dipler, merkez, uc)
        cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 255, 0), 2)
        parmak_yazi = "-" if parmak is None else str(parmak)
        cv2.putText(kare, f"Parmak: {parmak_yazi}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(kare, f"Jest: {jest}", (10, 65),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.imshow("Kamera", kare)
        cv2.imshow("El maskesi", maske)
        ayar_paneli(alt, ust, maske, arka_plan is not None)

        tus = cv2.waitKey(1) & 0xFF
        # b: kutunun şu anki (boş) halini arka plan olarak kaydet
        if tus == ord("b"):
            arka_plan = arka_plan_kaydet(temiz_roi)
            gecmis.clear()  # eski maskeyle bulunan jestler yeni sonucu etkilemesin
        # q veya ESC (27) basılırsa çık
        if tus in (ord("q"), 27):
            break

    kamera.release()
    cv2.destroyAllWindows()
    # Ayarlar kaydedilmediği için son değerleri yaz; iyi çalışanlar varsayılan yapılabilir
    print(f"Son ayarlar: VARSAYILAN_ALT = {alt}, VARSAYILAN_UST = {ust}")


if __name__ == "__main__":
    main()
