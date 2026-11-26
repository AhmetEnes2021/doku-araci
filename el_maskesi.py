"""1. Gün: Kameradan el segmentasyonu.

Akış:
  kare al -> aynala -> ROI kes -> bulanıklaştır -> HSV'ye çevir
  -> ten rengi eşikle -> morfoloji ile temizle -> maskeyi göster

Çalıştır:  python el_maskesi.py
Çıkış:     q veya ESC
"""
import cv2
import numpy as np

# Başlangıç HSV aralığı (ten rengi için yaygın bir değer, slider ile ayarlanır)
VARSAYILAN_ALT = (0, 40, 60)
VARSAYILAN_UST = (25, 255, 255)

# Elin konacağı kutu (sağ üst): x, y, genişlik, yükseklik
ROI = (330, 40, 280, 280)


def maske_uret(roi_bgr, alt, ust):
    """ROI görüntüsünden el maskesi (0/255) üretir."""
    # 1) Gürültüyü azalt: küçük parlama ve tanecikler eşiklemeyi bozmasın
    bulanik = cv2.GaussianBlur(roi_bgr, (7, 7), 0)

    # 2) BGR -> HSV: renk (H) parlaklıktan (V) ayrıldığı için ışığa daha dayanıklı
    hsv = cv2.cvtColor(bulanik, cv2.COLOR_BGR2HSV)

    # 3) Eşikleme: HSV aralığındaki pikseller 255 (el), diğerleri 0
    maske = cv2.inRange(hsv, np.array(alt), np.array(ust))

    # 4) Morfoloji: açma küçük beyaz lekeleri siler, kapama el içindeki delikleri doldurur
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek, iterations=2)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek, iterations=2)
    return maske


def slider_penceresi():
    """HSV değerlerini canlı ayarlamak için slider'lar."""
    cv2.namedWindow("Ayarlar")
    degerler = [("H alt", VARSAYILAN_ALT[0], 179), ("S alt", VARSAYILAN_ALT[1], 255),
                ("V alt", VARSAYILAN_ALT[2], 255), ("H ust", VARSAYILAN_UST[0], 179),
                ("S ust", VARSAYILAN_UST[1], 255), ("V ust", VARSAYILAN_UST[2], 255)]
    for ad, varsayilan, maksimum in degerler:
        cv2.createTrackbar(ad, "Ayarlar", varsayilan, maksimum, lambda _: None)


def slider_oku():
    """Slider'lardan güncel (alt, ust) HSV sınırlarını okur."""
    al = lambda ad: cv2.getTrackbarPos(ad, "Ayarlar")
    return ((al("H alt"), al("S alt"), al("V alt")),
            (al("H ust"), al("S ust"), al("V ust")))


def main():
    kamera = cv2.VideoCapture(0)
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı.")
    # Küçük çözünürlük = daha hızlı işleme (oyunda gecikme olmasın)
    kamera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    kamera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    slider_penceresi()
    x, y, w, h = ROI

    while True:
        ok, kare = kamera.read()
        if not ok:
            break
        kare = cv2.flip(kare, 1)  # ayna etkisi: sağa götürünce ekranda da sağa gider

        alt, ust = slider_oku()
        roi = kare[y:y + h, x:x + w]
        maske = maske_uret(roi, alt, ust)

        cv2.rectangle(kare, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(kare, "Elini kutuya koy", (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow("Kamera", kare)
        cv2.imshow("El maskesi", maske)

        # q veya ESC (27) basılırsa çık
        if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
            break

    kamera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
