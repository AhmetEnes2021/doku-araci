"""Temel görüntü işleme adımları: hepsi NumPy ile elle yazıldı.

Bu dosyada hazır görüntü işleme fonksiyonu (cv2, scipy, skimage) kullanılmaz.
Her fonksiyon bir dizi alır, yeni bir dizi döndürür (girdiyi değiştirmez).
"""

import numpy as np


# --------------------------------------------------------------------------
# Gri tonlama ve histogram
# --------------------------------------------------------------------------

def gri_tonlama(rgb):
    """Bu fonksiyon RGB görseli tek kanallı griye çevirir.

    Ağırlıklar (0.299, 0.587, 0.114) insan gözünün renk hassasiyetinden gelir:
    göz yeşile en çok, maviye en az duyarlıdır. Çıktı 0-255 aralığında float.
    """
    rgb = np.asarray(rgb, dtype=np.float64)
    if rgb.ndim == 2:                      # zaten gri
        return rgb.copy()
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]   # varsa alfa kanalı yok sayılır
    return 0.299 * r + 0.587 * g + 0.114 * b


def histogram(gri):
    """Bu fonksiyon 0-255 arası her parlaklık değerinden kaç piksel olduğunu sayar."""
    degerler = np.clip(np.round(gri), 0, 255).astype(np.int64)
    return np.bincount(degerler.ravel(), minlength=256)


def histogram_esitle(gri):
    """Bu fonksiyon histogram eşitleme yapar, çünkü dar bir aralığa sıkışmış
    parlaklıkları 0-255'e yayınca yükseklik farkları belirginleşir.

    Yöntem: birikimli histogram (CDF) bir "dönüşüm tablosu" olarak kullanılır.
    yeni_deger = (cdf[v] - cdf_min) / (toplam - cdf_min) * 255
    """
    degerler = np.clip(np.round(gri), 0, 255).astype(np.int64)
    cdf = np.cumsum(histogram(degerler))
    cdf_min = cdf[cdf > 0][0]              # ilk dolu kutunun birikimli değeri
    toplam = degerler.size
    if toplam == cdf_min:                  # tüm pikseller aynı: eşitlenecek bir şey yok
        return degerler.astype(np.float64)
    tablo = (cdf - cdf_min) / (toplam - cdf_min) * 255.0
    return np.clip(tablo, 0, 255)[degerler]


def normalize_0_1(dizi):
    """Bu fonksiyon diziyi en küçük değer 0, en büyük değer 1 olacak şekilde ölçekler.

    Sabit bir dizide bölme sıfıra gitmesin diye sıfır dizisi döndürülür.
    """
    dizi = np.asarray(dizi, dtype=np.float64)
    en_kucuk, en_buyuk = dizi.min(), dizi.max()
    if en_buyuk - en_kucuk < 1e-12:
        return np.zeros_like(dizi)
    return (dizi - en_kucuk) / (en_buyuk - en_kucuk)


# --------------------------------------------------------------------------
# Konvolüsyon
# --------------------------------------------------------------------------

def kenar_doldur(goruntu, dolgu_y, dolgu_x, tile=False):
    """Bu fonksiyon görselin kenarlarına dolgu ekler, çünkü çekirdek kenar
    piksellerde görselin dışına taşar.

    tile=False -> 'reflect': kenar ayna gibi yansıtılır (doğal görünür).
    tile=True  -> 'wrap'   : sağdan taşan kısım soldan gelir; böylece doku
                             yan yana dizildiğinde ek yeri görünmez.
    """
    mod = "wrap" if tile else "reflect"
    return np.pad(goruntu, ((dolgu_y, dolgu_y), (dolgu_x, dolgu_x)), mode=mod)


def konvolusyon(goruntu, cekirdek, tile=False):
    """Bu fonksiyon 2D konvolüsyonu "kaydırılmış dizilerin toplamı" ile yapar.

    Piksel piksel gezmek yerine çekirdeğin her hücresi için görselin kaydırılmış
    bir kopyasını o hücrenin ağırlığıyla çarpıp topluyoruz:
        sonuc = sum_{i,j} cekirdek[i, j] * dolgulu[i : i+h, j : j+w]
    Döngü yalnızca çekirdek hücreleri üzerinde döner (3x3 için 9 tur), her tur
    tüm görsel üzerinde tek bir NumPy işlemidir; bu yüzden hızlıdır.

    Not: Çekirdeği ters çevirmiyoruz (matematikte buna korelasyon denir;
    OpenCV filter2D de böyle çalışır). Gaussian ve kutu çekirdekleri simetrik
    olduğu için fark etmez; Sobel çekirdeklerini bu tanıma göre yazdık.
    """
    goruntu = np.asarray(goruntu, dtype=np.float64)
    cekirdek = np.asarray(cekirdek, dtype=np.float64)
    kh, kw = cekirdek.shape
    if kh % 2 == 0 or kw % 2 == 0:
        raise ValueError("Çekirdek boyutları tek sayı olmalı (merkez pikseli olsun diye).")

    h, w = goruntu.shape
    dolgulu = kenar_doldur(goruntu, kh // 2, kw // 2, tile)
    sonuc = np.zeros((h, w), dtype=np.float64)
    for i in range(kh):
        for j in range(kw):
            agirlik = cekirdek[i, j]
            if agirlik != 0.0:             # sıfır ağırlıklı hücre katkı yapmaz, atla
                sonuc += agirlik * dolgulu[i:i + h, j:j + w]
    return sonuc


# --------------------------------------------------------------------------
# Gaussian bulanıklaştırma
# --------------------------------------------------------------------------

def gauss_cekirdek_1d(sigma):
    """Bu fonksiyon 1 boyutlu Gaussian çekirdeği üretir: g(x) = exp(-x^2 / (2 sigma^2)).

    Yarıçap 3*sigma alınır, çünkü eğrinin %99.7'si bu aralıktadır. Toplam 1'e
    bölünür ki bulanıklaştırma görselin ortalama parlaklığını değiştirmesin.
    """
    yaricap = max(1, int(np.ceil(3 * sigma)))
    x = np.arange(-yaricap, yaricap + 1, dtype=np.float64)
    g = np.exp(-(x ** 2) / (2 * sigma ** 2))
    return g / g.sum()


def gauss_cekirdek_2d(sigma):
    """Bu fonksiyon 2D Gaussian çekirdeği üretir: 1D çekirdeğin kendisiyle dış çarpımı."""
    g = gauss_cekirdek_1d(sigma)
    return np.outer(g, g)


def gauss_bulanik(goruntu, sigma, tile=False):
    """Bu fonksiyon görseli Gaussian ile bulanıklaştırır.

    2D Gaussian "ayrılabilir" bir çekirdektir: önce satırlarda (1 x k), sonra
    sütunlarda (k x 1) 1D çekirdek uygulamak, k x k çekirdekle aynı sonucu verir
    ama k*k yerine 2*k işlem yapar. Büyük sigmada bu çok büyük hız farkıdır.
    """
    goruntu = np.asarray(goruntu, dtype=np.float64)
    if sigma <= 0:
        return goruntu.copy()
    g = gauss_cekirdek_1d(sigma)
    yatay = konvolusyon(goruntu, g[np.newaxis, :], tile)    # 1 x k
    return konvolusyon(yatay, g[:, np.newaxis], tile)        # k x 1


def yuksek_geciren(goruntu, sigma, tile=False):
    """Bu fonksiyon geniş ölçekli parlaklık değişimlerini (aydınlatma, gölge
    gradyanı) siler, küçük ölçekli dokuyu bırakır.

    Geniş bulanık hal = "yavaş değişen ışık". Görselden çıkarınca geriye doku
    kalır; sonra orijinal ortalamayı geri ekleyerek değerleri yeniden ortalarız.
    """
    goruntu = np.asarray(goruntu, dtype=np.float64)
    return goruntu - gauss_bulanik(goruntu, sigma, tile) + goruntu.mean()


# --------------------------------------------------------------------------
# Sobel
# --------------------------------------------------------------------------

# gx = sağ - sol  (x sağa doğru artar)
SOBEL_X = np.array([[-1, 0, 1],
                    [-2, 0, 2],
                    [-1, 0, 1]], dtype=np.float64)

# gy = üst - alt  (y YUKARI doğru artar). Görselde satır numarası aşağı doğru
# artar; ama OpenGL/Unity normal map'lerinde Y ekseni yukarıyı gösterir. Bu
# yüzden üst satırı pozitif aldık.
SOBEL_Y = np.array([[ 1,  2,  1],
                    [ 0,  0,  0],
                    [-1, -2, -1]], dtype=np.float64)


def sobel(goruntu, tile=False):
    """Bu fonksiyon her pikselde yatay (gx) ve dikey (gy) türevi hesaplar.

    Sobel çekirdeği bir fark (türev) ile çapraz yönde küçük bir yumuşatmayı
    (1-2-1) birleştirir; böylece gürültüye karşı basit farktan daha dayanıklıdır.
    """
    return konvolusyon(goruntu, SOBEL_X, tile), konvolusyon(goruntu, SOBEL_Y, tile)
