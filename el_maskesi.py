"""1. Gün: Kameradan el segmentasyonu.

Akış:
  kare al -> aynala -> ROI kes -> bulanıklaştır -> HSV'ye çevir
  -> ten rengi (veya parlama) eşikle -> (varsa) pozlamayı dengele, arka plandan farkla VE'le
  -> morfoloji ile temizle -> maskeyi göster

Çalıştır:  python el_maskesi.py
Tuşlar:    b = arka planı kaydet (elin kutuda DEĞİLKEN bas), q veya ESC = çıkış
"""
import cv2
import numpy as np

# Başlangıç HSV aralığı (slider ile ayarlanır). Gerçek kamera kayıtlarıyla seçildi:
# ışık alan deri solgunlaşır (doygunluk 15-40'a iner), bu yüzden S alt sınırı düşük.
# Duvar ve eşyalar zaten arka plan çıkarma ile elendiği için bu gevşeklik güvenli.
VARSAYILAN_ALT = (0, 15, 60)
VARSAYILAN_UST = (30, 255, 255)

# Elin konacağı kutu (640x480 karede, sağ tarafta): x, y, genişlik, yükseklik.
# Büyük tutuldu ki el kameraya yakınken de sığsın; sağa yaslı ki ortadaki yüz girmesin.
ROI = (300, 20, 330, 400)

# Arka plan çıkarma eşiği: bir piksel kayıtlı arka plandan en az bu kadar
# (herhangi bir renk kanalında, 0-255) farklıysa "değişmiş, el olabilir" sayılır.
# Çok düşük olursa kamera gürültüsü, çok yüksek olursa elin kendisi elenir.
# Pozlama dengeleme sayesinde düşük tutulabiliyor (gerçek kayıtlarla seçildi).
FARK_ESIGI = 20

# Parlama: ışığın doğrudan vurduğu deri (ör. başparmak eklemi) neredeyse beyaz görünür,
# rengi (H) kaybolur ve ten eşiğine girmez. Bu yüzden "parlak ve renksiz" pikseller de
# arka plandan farklıysa el sayılır. (Duvar da parlak/renksizdir ama arka plandan farkı yoktur.)
PARLAMA_S_MAX = 40    # doygunluk bundan düşükse renksiz
PARLAMA_V_MIN = 130   # parlaklık bundan yüksekse parlak


def arka_plan_kaydet(roi_bgr):
    """Boş kutunun görüntüsünü, maske_uret ile aynı bulanıklıkta arka plan olarak saklar."""
    return cv2.GaussianBlur(roi_bgr, (7, 7), 0)


def pozlama_dengele(bulanik, arka_plan, ten_maskesi):
    """Kameranın otomatik parlaklık değişimini kayıtlı arka plana uygular.

    Kamera ortam ışığına göre pozlamayı kendiliğinden değiştirir; arka plan kaydedildikten
    sonra duvar birkaç saniyede 20 birim kararıp aydınlanabilir. Düzeltilmezse duvar
    "arka plandan farklı" görünür ve el sanılır.
    Ten rengi olmayan pikseller büyük ihtimalle arka plandır (duvar, dolap). Bu piksellerde
    şimdiki kare ile arka plan arasındaki farkın ortancası (median) kameranın genel parlaklık
    kaymasıdır. Ortanca kullanılır, çünkü araya karışan birkaç el pikselinden etkilenmez.
    """
    arka_plan_mi = ten_maskesi == 0
    if np.count_nonzero(arka_plan_mi) < 100:   # neredeyse her yer ten rengiyse tüm kareye bak
        arka_plan_mi[:] = True
    kayma = np.median(bulanik[arka_plan_mi].astype(np.float32)
                      - arka_plan[arka_plan_mi].astype(np.float32), axis=0)  # B, G, R kayması
    return np.clip(arka_plan.astype(np.float32) + kayma, 0, 255).astype(np.uint8)


def maske_uret(roi_bgr, alt, ust, arka_plan=None):
    """ROI görüntüsünden el maskesi (0/255) üretir.

    arka_plan verilirse sadece arka plandan farklı olan pikseller el sayılır
    (kahverengi kapı gibi ten rengi nesneler elenir). Bu pikseller ya ten renginde
    ya da ışık vurmuş deri gibi parlak ve renksiz olmalıdır.
    """
    # 1) Gürültüyü azalt: küçük parlama ve tanecikler eşiklemeyi bozmasın
    bulanik = cv2.GaussianBlur(roi_bgr, (7, 7), 0)

    # 2) BGR -> HSV: renk (H) parlaklıktan (V) ayrıldığı için ışığa daha dayanıklı
    hsv = cv2.cvtColor(bulanik, cv2.COLOR_BGR2HSV)

    # 3) Eşikleme: HSV aralığındaki pikseller 255 (el), diğerleri 0
    maske = cv2.inRange(hsv, np.array(alt), np.array(ust))

    # 4) Arka plan çıkarma: önce kameranın parlaklık kaymasını arka plana uygula
    #    (pozlama dengeleme), sonra kayıtlı boş kutuyla aradaki farkı al (absdiff).
    #    Üç renk kanalının en büyük farkına bakıyoruz; el arka plandan sadece
    #    renkte de, sadece parlaklıkta da farklı olsa yakalanır.
    #    Sonuç = (ten VEYA parlama) VE değişen:
    #    kapı ten rengindedir ama yerinden oynamadığı için elenir;
    #    ışık vurmuş deri ten rengi değildir ama parlak/renksiz ve yeni olduğu için eklenir.
    if arka_plan is not None:
        arka_plan = pozlama_dengele(bulanik, arka_plan, maske)
        fark = cv2.absdiff(bulanik, arka_plan).max(axis=2)
        _, degisen = cv2.threshold(fark, FARK_ESIGI, 255, cv2.THRESH_BINARY)
        parlama = cv2.inRange(hsv, np.array((0, 0, PARLAMA_V_MIN)),
                              np.array((179, PARLAMA_S_MAX, 255)))
        maske = cv2.bitwise_and(cv2.bitwise_or(maske, parlama), degisen)

    # 5) Morfoloji: açma küçük beyaz lekeleri siler, kapama el içindeki delikleri doldurur.
    #    Çekirdek görüntü boyutuyla orantılı: 640x480 kutuda 5x5, oyunun 320x240 kutusunda 3x3.
    #    Sabit büyük çekirdek küçük görüntüde ince parmakları siler, parmak aralarını kapatır.
    boyut = 5 if min(roi_bgr.shape[:2]) >= 250 else 3
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (boyut, boyut))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek, iterations=2)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek, iterations=2)
    return maske


# Slider'lar: (pencerede görünen ad, varsayılan değer, en büyük değer).
# HSV'nin her kanalı için bir min, bir max var; aralığın içindeki pikseller el sayılır.
# OpenCV pencereleri Türkçe karakter gösteremediği için adlar ASCII yazıldı.
SLIDERLAR = [
    ("Renk min", VARSAYILAN_ALT[0], 179),       # H: renk tonu (OpenCV'de 0-179)
    ("Renk max", VARSAYILAN_UST[0], 179),
    ("Doygunluk min", VARSAYILAN_ALT[1], 255),  # S: rengin canlılığı
    ("Doygunluk max", VARSAYILAN_UST[1], 255),
    ("Parlaklik min", VARSAYILAN_ALT[2], 255),  # V: ışık miktarı
    ("Parlaklik max", VARSAYILAN_UST[2], 255),
]

# Yardım panelinde yazı renkleri (BGR)
BEYAZ, SARI, YESIL, KIRMIZI = (230, 230, 230), (0, 220, 255), (120, 255, 120), (80, 80, 255)


def slider_penceresi():
    """HSV değerlerini canlı ayarlamak için slider'ları oluşturur."""
    cv2.namedWindow("Ayarlar")
    for ad, varsayilan, maksimum in SLIDERLAR:
        cv2.createTrackbar(ad, "Ayarlar", varsayilan, maksimum, lambda _: None)


def slider_oku():
    """Slider'lardan güncel (alt, ust) HSV sınırlarını okur."""
    al = lambda ad: cv2.getTrackbarPos(ad, "Ayarlar")
    return ((al("Renk min"), al("Doygunluk min"), al("Parlaklik min")),
            (al("Renk max"), al("Doygunluk max"), al("Parlaklik max")))


def ayar_paneli(alt, ust, maske, arka_plan_var=False):
    """Ayarlar penceresinde, slider'ların altında açıklama ve güncel durumu gösterir."""
    panel = np.full((380, 620, 3), 40, np.uint8)

    # 1) Renk şeridi: her H değerinin hangi renge karşılık geldiğini gösterir.
    #    Beyaz çerçeve, Renk min-max ile seçilen aralıktır (ten için kırmızı-turuncu bölge).
    hsv_serit = np.zeros((1, 180, 3), np.uint8)
    hsv_serit[0, :, 0] = np.arange(180)
    hsv_serit[0, :, 1:] = 255
    serit = cv2.resize(cv2.cvtColor(hsv_serit, cv2.COLOR_HSV2BGR), (540, 22),
                       interpolation=cv2.INTER_NEAREST)
    panel[10:32, 10:550] = serit
    cv2.rectangle(panel, (10 + alt[0] * 3, 8), (10 + ust[0] * 3 + 2, 33), (255, 255, 255), 2)

    # 2) Arka plan durumu: kayıtlı değilse kullanıcıya ne yapacağını söyle
    if arka_plan_var:
        arka_plan_satiri = ("Arka plan: KAYITLI (kamera/kapi oynarsa B ile yenile)", YESIL)
    else:
        arka_plan_satiri = ("Arka plan: YOK -> elini kutudan cek ve B'ye bas", KIRMIZI)

    # 3) Açıklama satırları: her slider ne işe yarar, hangi sorunda hangisi oynatılır
    beyaz_oran = 100 * cv2.countNonZero(maske) / maske.size
    satirlar = [
        ("Ustteki serit: renk tonlari. Beyaz cerceve = secili Renk araligi", BEYAZ),
        ("HEDEF: 'El maskesi'nde el BEYAZ, arka plan SIYAH olsun", SARI),
        ("Renk (H): renk tonu. Ten rengi genelde 0-30 arasidir", BEYAZ),
        ("Doygunluk (S): rengin canliligi. Beyaz/gri duvar dusuktur", BEYAZ),
        ("Parlaklik (V): isik miktari. Golgede kalan yerler dusuktur", BEYAZ),
        ("SORUN  ->  COZUM", SARI),
        ("Kapi, dolap gibi ten rengi esyalar beyaz -> elini cek, B'ye bas", BEYAZ),
        ("Arka plan da beyaz -> Doygunluk min'i ARTIR", BEYAZ),
        ("Parmak kopuk veya elde delik -> Parlaklik min, Doygunluk min AZALT", BEYAZ),
        ("Yuz da beyaz -> yuzunu kutudan cikar veya Renk max'i AZALT", BEYAZ),
        arka_plan_satiri,
        (f"Simdi: Renk {alt[0]}-{ust[0]}  Doygunluk {alt[1]}-{ust[1]}  "
         f"Parlaklik {alt[2]}-{ust[2]}", YESIL),
        (f"Maskede beyaz alan: %{beyaz_oran:.0f}   (cikista ayarlar konsola yazilir)", YESIL),
    ]
    for i, (yazi, renk) in enumerate(satirlar):
        cv2.putText(panel, yazi, (10, 58 + i * 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, renk, 1,
                    cv2.LINE_AA)
    cv2.imshow("Ayarlar", panel)


def main():
    kamera = cv2.VideoCapture(0)
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı.")
    # Küçük çözünürlük = daha hızlı işleme (oyunda gecikme olmasın)
    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    slider_penceresi()
    alt, ust = VARSAYILAN_ALT, VARSAYILAN_UST
    arka_plan = None  # B tuşuna basılana kadar sadece ten rengine bakılır
    x, y, w, h = ROI

    while True:
        ok, kare = kamera.read()
        if not ok:
            break
        kare = cv2.flip(kare, 1)  # ayna etkisi: sağa götürünce ekranda da sağa gider

        alt, ust = slider_oku()
        # copy: kutu çerçevesi kareye çizilince ROI'ye bulaşmasın (arka plan temiz kaydedilsin)
        roi = kare[y:y + h, x:x + w].copy()
        maske = maske_uret(roi, alt, ust, arka_plan)

        cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(kare, "Elini kutuya koy", (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow("Kamera", kare)
        cv2.imshow("El maskesi", maske)
        ayar_paneli(alt, ust, maske, arka_plan is not None)

        tus = cv2.waitKey(1) & 0xFF
        # b: kutunun şu anki (boş) halini arka plan olarak kaydet
        if tus == ord("b"):
            arka_plan = arka_plan_kaydet(roi)
        # q veya ESC (27) basılırsa çık
        if tus in (ord("q"), 27):
            break

    kamera.release()
    cv2.destroyAllWindows()
    # Ayarlar kaydedilmediği için son değerleri yaz; iyi çalışanlar varsayılan yapılabilir
    print(f"Son ayarlar: VARSAYILAN_ALT = {alt}, VARSAYILAN_UST = {ust}")


if __name__ == "__main__":
    main()
