"""Taş-kağıt-makas oyununun kamera gerektirmeyen testleri.

Çalıştır:  python -m unittest test_oyun -v
Kamera ve pencere açılmaz: oyun mantığı fonksiyonları doğrudan çağrılır, zaman
elle verilir. El tanıma zinciri sentetik (çizilmiş) el maskeleriyle denenir.
"""
import random
import unittest
from collections import deque

import cv2
import numpy as np

import oyun
from jest import el_analiz, parmak_yonu


class KazanmaTesti(unittest.TestCase):
    def test_dokuz_kombinasyon(self):
        """3x3 = 9 hamle çiftinin hepsi için beklenen sonuç."""
        beklenen = {
            ("TAS", "TAS"): "BERABERE", ("TAS", "KAGIT"): "BILGISAYAR", ("TAS", "MAKAS"): "OYUNCU",
            ("KAGIT", "TAS"): "OYUNCU", ("KAGIT", "KAGIT"): "BERABERE", ("KAGIT", "MAKAS"): "BILGISAYAR",
            ("MAKAS", "TAS"): "BILGISAYAR", ("MAKAS", "KAGIT"): "OYUNCU", ("MAKAS", "MAKAS"): "BERABERE",
        }
        self.assertEqual(len(beklenen), 9)
        for (oyuncu_h, pc), sonuc in beklenen.items():
            with self.subTest(oyuncu=oyuncu_h, bilgisayar=pc):
                self.assertEqual(oyun.kazanani_bul(oyuncu_h, pc), sonuc)


class EslemeTesti(unittest.TestCase):
    def test_parmak_sayisi(self):
        """0 -> TAŞ, 5 -> KAĞIT, 2 -> MAKAS, diğerleri TANINMADI."""
        self.assertEqual(oyun.hamle_bul(0), "TAS")
        self.assertEqual(oyun.hamle_bul(5), "KAGIT")
        self.assertEqual(oyun.hamle_bul(2, "YUKARI"), "MAKAS")
        self.assertEqual(oyun.hamle_bul(2, "SAG"), "MAKAS")  # yana yatık makas da makastır
        for parmak, yon in [(None, None), (1, "YUKARI"), (1, "SAG"), (3, None), (4, None)]:
            with self.subTest(parmak=parmak):
                self.assertEqual(oyun.hamle_bul(parmak, yon), "TANINMADI")

    def test_uzanmamis_parmak_yumruktur(self):
        """1-2 parmak sayılıp parmak uzanmamışsa (bilekli yumruk) TAŞ sayılır."""
        self.assertEqual(oyun.hamle_bul(1, "UZANMAMIS"), "TAS")
        self.assertEqual(oyun.hamle_bul(2, "UZANMAMIS"), "TAS")


class KilitlemeTesti(unittest.TestCase):
    def test_cogunluk(self):
        """Tek karelik yanlış algılama kilitlenen hamleyi değiştiremez."""
        gecmis = deque(["MAKAS"] * 7 + ["KAGIT"], maxlen=oyun.KILIT_PENCERESI)
        self.assertEqual(oyun.hamleyi_kilitle(gecmis), "MAKAS")

    def test_sadece_son_8_kare(self):
        """Pencere dolunca eski kareler düşer: son 8 karede ne varsa o."""
        gecmis = deque(maxlen=oyun.KILIT_PENCERESI)
        for hamle in ["TAS"] * 20 + ["KAGIT"] * 8:
            gecmis.append(hamle)
        self.assertEqual(oyun.hamleyi_kilitle(gecmis), "KAGIT")

    def test_bos_gecmis(self):
        self.assertEqual(oyun.hamleyi_kilitle(deque()), "TANINMADI")

    def test_cogunluk_taninmadi(self):
        """Karelerin çoğu tanınmadıysa sonuç TANINMADI (tur sayılmaz)."""
        gecmis = deque(["TANINMADI"] * 5 + ["TAS"] * 3, maxlen=8)
        self.assertEqual(oyun.hamleyi_kilitle(gecmis), "TANINMADI")

    def test_klavye_kameranin_yerine_gecer(self):
        durum = oyun.yeni_mac()
        gecmis = deque(["TAS"] * 8, maxlen=8)
        self.assertEqual(oyun.canli_hamle(durum, gecmis), "TAS")
        durum["klavye_hamlesi"] = "MAKAS"
        self.assertEqual(oyun.canli_hamle(durum, gecmis), "MAKAS")


class TurAkisiTesti(unittest.TestCase):
    AT_ANI = oyun.KELIME_SURESI * 3  # TAŞ, KAĞIT, MAKAS bitince "AT!"

    def setUp(self):
        self.durum = oyun.yeni_mac()
        oyun.tur_baslat(self.durum, 0.0)

    def test_geri_sayim_bitmeden_kilitlenmez(self):
        oyun.durumu_guncelle(self.durum, self.AT_ANI - 0.05, "TAS")
        self.assertEqual(self.durum["asama"], "GERI_SAYIM")

    def test_at_aninda_kilitlenir_ve_puan_verilir(self):
        self.durum["bilgisayar_hamlesi"] = "MAKAS"
        oyun.durumu_guncelle(self.durum, self.AT_ANI, "TAS")
        self.assertEqual(self.durum["asama"], "SONUC")
        self.assertEqual(self.durum["son_tur"]["kazanan"], "OYUNCU")
        self.assertEqual((self.durum["oyuncu_puan"], self.durum["bilgisayar_puan"]), (1, 0))
        # Sonuç ekranında hamle değişse de kilitlenen hamle değişmez
        oyun.durumu_guncelle(self.durum, self.AT_ANI + 1.0, "KAGIT")
        self.assertEqual(self.durum["son_tur"]["oyuncu"], "TAS")
        self.assertEqual(self.durum["asama"], "SONUC")
        # 2 saniye sonra yeni tur başlar
        oyun.durumu_guncelle(self.durum, self.AT_ANI + oyun.SONUC_SURESI, "KAGIT")
        self.assertEqual(self.durum["asama"], "GERI_SAYIM")

    def test_beraberlik_puan_vermez(self):
        self.durum["bilgisayar_hamlesi"] = "KAGIT"
        oyun.durumu_guncelle(self.durum, self.AT_ANI, "KAGIT")
        self.assertEqual(self.durum["son_tur"]["kazanan"], "BERABERE")
        self.assertEqual((self.durum["oyuncu_puan"], self.durum["bilgisayar_puan"]), (0, 0))

    def test_taninmadi_tur_sayilmaz(self):
        oyun.durumu_guncelle(self.durum, self.AT_ANI, "TANINMADI")
        self.assertEqual(self.durum["asama"], "TEKRAR")
        self.assertEqual((self.durum["oyuncu_puan"], self.durum["bilgisayar_puan"]), (0, 0))
        self.assertIsNone(self.durum["son_tur"])
        # Bekleme bitince geri sayım yeniden başlar
        oyun.durumu_guncelle(self.durum, self.AT_ANI + oyun.TEKRAR_SURESI, "TAS")
        self.assertEqual(self.durum["asama"], "GERI_SAYIM")

    def test_bilgisayar_hamlesi_tur_basinda_secilir_ve_degismez(self):
        """Bilgisayar hamlesi geri sayımdan önce seçilir; oyuncunun hamlesi onu değiştirmez."""
        for tohum in range(30):
            random.seed(tohum)
            durum = oyun.yeni_mac()
            oyun.tur_baslat(durum, 0.0)
            secilen = durum["bilgisayar_hamlesi"]
            self.assertIn(secilen, oyun.HAMLELER)
            oyuncu_h = random.choice(oyun.HAMLELER)
            oyun.durumu_guncelle(durum, self.AT_ANI, oyuncu_h)
            self.assertEqual(durum["son_tur"]["bilgisayar"], secilen)

    def test_bilgisayar_uc_hamleyi_de_yapar(self):
        random.seed(1)
        secimler = set()
        for _ in range(50):
            oyun.tur_baslat(self.durum, 0.0)
            secimler.add(self.durum["bilgisayar_hamlesi"])
        self.assertEqual(secimler, set(oyun.HAMLELER))


class MacTesti(unittest.TestCase):
    def tur_oyna(self, durum, simdi, oyuncu_h, pc_h):
        """Bir turu baştan sona oynatır, bitiş zamanını döndürür."""
        durum["bilgisayar_hamlesi"] = pc_h
        simdi += oyun.KELIME_SURESI * 3
        oyun.durumu_guncelle(durum, simdi, oyuncu_h)        # AT!
        simdi += oyun.SONUC_SURESI
        oyun.durumu_guncelle(durum, simdi, oyuncu_h)        # sonuç bitti
        return simdi

    def test_ilk_3_puan_kazanir(self):
        durum = oyun.yeni_mac()
        oyun.tur_baslat(durum, 0.0)
        t = 0.0
        # Sırayla: kazan, kaybet, berabere, kazan, kaybet, kazan -> 3-2 oyuncu
        turlar = [("TAS", "MAKAS"), ("TAS", "KAGIT"), ("TAS", "TAS"),
                  ("KAGIT", "TAS"), ("MAKAS", "TAS"), ("MAKAS", "KAGIT")]
        for i, (o, p) in enumerate(turlar):
            t = self.tur_oyna(durum, t, o, p)
            if i < len(turlar) - 1:
                self.assertEqual(durum["asama"], "GERI_SAYIM", f"{i + 1}. turdan sonra maç bitmemeli")
        self.assertEqual(durum["asama"], "MAC_BITTI")
        self.assertEqual((durum["oyuncu_puan"], durum["bilgisayar_puan"]), (3, 2))

    def test_bilgisayar_kazanir(self):
        durum = oyun.yeni_mac()
        oyun.tur_baslat(durum, 0.0)
        t = 0.0
        for _ in range(3):
            t = self.tur_oyna(durum, t, "TAS", "KAGIT")
        self.assertEqual(durum["asama"], "MAC_BITTI")
        self.assertEqual((durum["oyuncu_puan"], durum["bilgisayar_puan"]), (0, 3))
        # Maç bittikten sonra zaman geçse de yeni tur başlamaz
        oyun.durumu_guncelle(durum, t + 10, "TAS")
        self.assertEqual(durum["asama"], "MAC_BITTI")


def sentetik_el(parmak_acilari, boyut=(200, 165)):
    """Avuç (daire) + bilek + verilen açılarda parmaklar (kalın çizgi) çizen sentetik maske.

    Açı: 0 = dik yukarı, eksi = sola, artı = sağa (derece).
    Boyut, oyundaki el kutusunun boyutudur (KAMERA_ROI: 165x200).
    """
    h, w = boyut
    maske = np.zeros((h, w), np.uint8)
    merkez = (w // 2, int(h * 0.62))
    cv2.circle(maske, merkez, 34, 255, -1)                                  # avuç
    cv2.rectangle(maske, (merkez[0] - 24, merkez[1]), (merkez[0] + 24, h), 255, -1)  # bilek
    for aci in parmak_acilari:
        r = np.radians(aci)
        bas = (int(merkez[0] + 28 * np.sin(r)), int(merkez[1] - 28 * np.cos(r)))
        uc = (int(merkez[0] + 95 * np.sin(r)), int(merkez[1] - 95 * np.cos(r)))
        cv2.line(maske, bas, uc, 255, 13)
    return maske


def maskeden_hamle(maske):
    """Oyundaki zincirin aynısı: parmak sayısı -> (1-2 ise) uzanma kontrolü -> hamle."""
    parmak, kontur, _ = el_analiz(maske)
    yon = parmak_yonu(kontur)[0] if parmak in (1, 2) else None
    return oyun.hamle_bul(parmak, yon)


class SentetikElTesti(unittest.TestCase):
    def test_yumruk_tas(self):
        self.assertEqual(maskeden_hamle(sentetik_el([])), "TAS")

    def test_acik_avuc_kagit(self):
        self.assertEqual(maskeden_hamle(sentetik_el([-70, -32, -8, 14, 36])), "KAGIT")

    def test_iki_parmak_makas(self):
        self.assertEqual(maskeden_hamle(sentetik_el([-14, 14])), "MAKAS")

    def test_el_yok_taninmadi(self):
        self.assertEqual(maskeden_hamle(np.zeros((200, 165), np.uint8)), "TANINMADI")

    def test_uc_parmak_taninmadi(self):
        self.assertEqual(maskeden_hamle(sentetik_el([-25, 0, 25])), "TANINMADI")


if __name__ == "__main__":
    unittest.main(verbosity=2)
