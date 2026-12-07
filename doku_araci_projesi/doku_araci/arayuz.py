"""Sekmeli masaüstü arayüzü: aracın tüm özellikleri tek pencerede.

Çalıştırma (doku_araci_projesi klasöründen):  python -m doku_araci.arayuz

Arayüz tkinter ile yazıldı (Python ile birlikte gelir, ek bağımlılık yok).
Görüntü işleme burada YAPILMAZ: tüm hesaplar haritalar.py / islemler.py /
onizleme.py'deki aynı fonksiyonlarla yapılır, arayüz sadece sonuçları gösterir.
Uzun süren işler (harita üretme, testler, doğrulama) arka plan iş parçacığında
çalışır ki pencere donmasın; sonuçlar bir kuyruk üzerinden ana döngüye aktarılır.
"""

import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageTk

from .__main__ import haritalari_kaydet
from .haritalar import (ambient_occlusion, height_map_adimlari, normal_map,
                        varsayilan_isik_sigma)
from .islemler import histogram, sobel
from .onizleme import aydinlat, isik_yonu, karsilastirma, onizleme_verisi

PROJE_KLASORU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORNEK_DOKU = os.path.join(PROJE_KLASORU, "ornekler", "tas.png")
KART_BOYUTU = 215          # İşlem Adımları sekmesindeki görsellerin kenarı
HARITA_BOYUTU = 330        # Haritalar sekmesindeki görsellerin kenarı
BOSLUK = 12


# --------------------------------------------------------------------------
# Küçük yardımcılar (dizi -> ekranda gösterilebilir görsel)
# --------------------------------------------------------------------------

def pil_gorsel(dizi):
    """NumPy dizisini Pillow görseline çevirir: 0-1 float -> gri, uint8 -> olduğu gibi."""
    dizi = np.asarray(dizi)
    if dizi.dtype != np.uint8:
        dizi = (np.clip(dizi, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(dizi)


def sigdir(gorsel, en, boy):
    """Görseli en-boy oranını koruyarak verilen kutuya sığdırır (sadece gösterim için)."""
    olcek = min(en / gorsel.width, boy / gorsel.height)
    yeni = (max(1, round(gorsel.width * olcek)), max(1, round(gorsel.height * olcek)))
    yontem = Image.LANCZOS if olcek < 1 else Image.NEAREST
    return gorsel.resize(yeni, yontem)


def gradyan_gorsel(g):
    """Sobel çıktısını gösterilebilir yapar: 0 -> orta gri, + açık, - koyu."""
    en_buyuk = max(np.abs(g).max(), 1e-12)
    return 0.5 + g / (2 * en_buyuk)


def etikete_koy(etiket, gorsel):
    """Görseli bir Label'da gösterir. PhotoImage'a referans tutulmazsa Python onu
    silip görsel kaybolur; bu yüzden etiketin üstüne saklıyoruz."""
    foto = ImageTk.PhotoImage(gorsel)
    etiket.configure(image=foto, text="")
    etiket.foto = foto


def kaydirilabilir_cerceve(ust):
    """Dikey kaydırma çubuğu olan bir çerçeve döndürür: (dış çerçeve, iç çerçeve, tuval)."""
    dis = ttk.Frame(ust)
    tuval = tk.Canvas(dis, highlightthickness=0)
    cubuk = ttk.Scrollbar(dis, orient="vertical", command=tuval.yview)
    ic = ttk.Frame(tuval)
    ic.bind("<Configure>", lambda _e: tuval.configure(scrollregion=tuval.bbox("all")))
    tuval.create_window((0, 0), window=ic, anchor="nw")
    tuval.configure(yscrollcommand=cubuk.set)
    tuval.pack(side="left", fill="both", expand=True)
    cubuk.pack(side="right", fill="y")
    return dis, ic, tuval


# --------------------------------------------------------------------------
# Uygulama
# --------------------------------------------------------------------------

class Uygulama:
    def __init__(self, kok):
        self.kok = kok
        kok.title("Oyun Doku Aracı")
        # Pencere ekrandan büyük olmasın (küçük dizüstü ekranları için)
        en = min(1340, kok.winfo_screenwidth() - 40)
        boy = min(880, kok.winfo_screenheight() - 80)
        kok.geometry(f"{en}x{boy}+10+10")
        kok.minsize(1100, 720)

        self.kuyruk = queue.Queue()
        self.girdi_yolu = None
        self.rgb = None
        self.sonuc = None            # son üretilen haritalar (sözlük)
        self.onizleme = None         # ışık önizlemesi için hazır diziler
        self.fare = (0, 0)
        self.cizim_bekliyor = False

        stil = ttk.Style()
        stil.configure("Baslik.TLabel", font=("Segoe UI", 10, "bold"))
        stil.configure("Buyuk.TButton", font=("Segoe UI", 10, "bold"))

        self.defter = ttk.Notebook(kok)
        self.defter.pack(fill="both", expand=True, padx=6, pady=6)
        self._haritalar_sekmesi()
        self._adimlar_sekmesi()
        self._onizleme_sekmesi()
        self._doseme_sekmesi()
        self._testler_sekmesi()
        self._dogrulama_sekmesi()
        self._unity_sekmesi()

        self.durum = tk.StringVar(value="Hazır.")
        ttk.Label(kok, textvariable=self.durum, anchor="w", relief="sunken").pack(fill="x", side="bottom")

        kok.bind("<Key>", self._tus)
        kok.bind_all("<MouseWheel>", self._tekerlek)
        kok.after(50, self._kuyrugu_isle)
        if os.path.isfile(ORNEK_DOKU):
            self.girdi_yukle(ORNEK_DOKU)
            self.uret()

    # ---------------------------------------------------------- arka plan işleri

    def arka_planda(self, is_fonksiyonu, bitince):
        """is_fonksiyonu'nu ayrı iş parçacığında çalıştırır; bitince sonucu kuyruğa
        koyar. tkinter pencereleri sadece ana iş parçacığından değiştirilebildiği
        için 'bitince' her zaman ana döngüde (_kuyrugu_isle içinde) çağrılır."""
        def calistir():
            try:
                self.kuyruk.put((bitince, is_fonksiyonu()))
            except Exception as hata:               # noqa: BLE001
                self.kuyruk.put((self._hata_goster, hata))
        threading.Thread(target=calistir, daemon=True).start()

    def _kuyrugu_isle(self):
        try:
            while True:
                fonksiyon, deger = self.kuyruk.get_nowait()
                fonksiyon(deger)
        except queue.Empty:
            pass
        self.kok.after(50, self._kuyrugu_isle)

    def _hata_goster(self, hata):
        self.uret_dugmesi.configure(state="normal")
        self.durum.set(f"Hata: {hata}")
        messagebox.showerror("Hata", str(hata))

    def _tus(self, olay):
        """Işık Önizleme sekmesindeyken 1-4 tuşları modu değiştirir."""
        if self.defter.index("current") == 2 and olay.char and olay.char in "1234":
            self.mod.set(int(olay.char))
            self.onizleme_ciz()

    def _tekerlek(self, olay):
        if self.defter.index("current") == 1:       # sadece İşlem Adımları kayar
            self.adim_tuvali.yview_scroll(int(-olay.delta / 120), "units")

    # ================================================================ 1. Haritalar

    def _haritalar_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=BOSLUK)
        self.defter.add(sekme, text="  1. Haritalar  ")

        sol = ttk.Frame(sekme)
        sol.pack(side="left", fill="y", padx=(0, BOSLUK))

        ttk.Label(sol, text="Girdi görseli", style="Baslik.TLabel").pack(anchor="w")
        dugmeler = ttk.Frame(sol)
        dugmeler.pack(fill="x", pady=4)
        ttk.Button(dugmeler, text="Görsel seç…", command=self.gorsel_sec).pack(side="left")
        ttk.Button(dugmeler, text="Örnek taş dokusu",
                   command=lambda: self.girdi_yukle(ORNEK_DOKU)).pack(side="left", padx=4)
        self.girdi_yazisi = tk.StringVar(value="(görsel yok)")
        ttk.Label(sol, textvariable=self.girdi_yazisi, wraplength=280, foreground="#555").pack(anchor="w")

        p = ttk.LabelFrame(sol, text="Parametreler", padding=8)
        p.pack(fill="x", pady=10)
        self.siddet = tk.DoubleVar(value=2.0)
        self.ters = tk.BooleanVar(value=False)
        self.tile = tk.BooleanVar(value=False)
        self.y_ters = tk.BooleanVar(value=False)
        self.isik_temizle = tk.BooleanVar(value=True)
        self.isik_sigma = tk.StringVar(value="")
        self.sigmalar = tk.StringVar(value="1 4 12")
        self.agirliklar = tk.StringVar(value="0.5 0.3 0.2")
        self.ao_sigma = tk.DoubleVar(value=8.0)
        self.ao_kaydet = tk.BooleanVar(value=True)

        satirlar = [
            ("Normal şiddeti", ttk.Spinbox(p, from_=0.1, to=20, increment=0.5, width=8,
                                           textvariable=self.siddet)),
            ("Işık temizleme σ\n(boş = otomatik)", ttk.Entry(p, width=10, textvariable=self.isik_sigma)),
            ("Ölçek sigmaları", ttk.Entry(p, width=14, textvariable=self.sigmalar)),
            ("Ölçek ağırlıkları", ttk.Entry(p, width=14, textvariable=self.agirliklar)),
            ("AO sigması", ttk.Spinbox(p, from_=1, to=64, increment=1, width=8,
                                       textvariable=self.ao_sigma)),
        ]
        for i, (yazi, kutu) in enumerate(satirlar):
            ttk.Label(p, text=yazi).grid(row=i, column=0, sticky="w", pady=3)
            kutu.grid(row=i, column=1, sticky="w", padx=6)
        secenekler = [
            (self.isik_temizle, "Aydınlatmayı temizle"),
            (self.tile, "Döşenebilir (tile, wrap dolgu)"),
            (self.ters, "Yüksekliği ters çevir"),
            (self.y_ters, "Y ters (DirectX / Unreal)"),
            (self.ao_kaydet, "AO haritasını da kaydet"),
        ]
        for j, (degisken, yazi) in enumerate(secenekler, start=len(satirlar)):
            ttk.Checkbutton(p, text=yazi, variable=degisken).grid(row=j, column=0, columnspan=2,
                                                                  sticky="w", pady=1)

        self.uret_dugmesi = ttk.Button(sol, text="Haritaları üret", style="Buyuk.TButton",
                                       command=self.uret)
        self.uret_dugmesi.pack(fill="x", ipady=4)
        ttk.Button(sol, text="Klasöre kaydet…", command=self.kaydet).pack(fill="x", pady=6)
        self.sure_yazisi = tk.StringVar(value="")
        ttk.Label(sol, textvariable=self.sure_yazisi, foreground="#555", wraplength=280).pack(anchor="w")
        ttk.Label(sol, wraplength=280, foreground="#555", text=(
            "Unity / Godot için Y ters kapalı kalmalı. Ayrıntılar "
            "'Unity'de Kullanım' sekmesinde.")).pack(anchor="w", pady=(12, 0))

        sag = ttk.Frame(sekme)
        sag.pack(side="left", fill="both", expand=True)
        self.harita_etiketleri = {}
        for i, (anahtar, baslik) in enumerate([("orijinal", "Orijinal"), ("height", "Height map"),
                                               ("normal", "Normal map"), ("ao", "Ambient occlusion")]):
            kutu = ttk.Frame(sag)
            kutu.grid(row=i // 2, column=i % 2, padx=8, pady=4, sticky="n")
            ttk.Label(kutu, text=baslik, style="Baslik.TLabel").pack(anchor="w")
            etiket = ttk.Label(kutu, text="—", width=40, anchor="center")
            etiket.pack()
            self.harita_etiketleri[anahtar] = etiket

    def gorsel_sec(self):
        yol = filedialog.askopenfilename(
            title="Materyal görseli seç", initialdir=os.path.join(PROJE_KLASORU, "ornekler"),
            filetypes=[("Görseller", "*.png *.jpg *.jpeg *.bmp *.tga *.tif *.tiff"), ("Tümü", "*.*")])
        if yol:
            self.girdi_yukle(yol)
            self.uret()

    def girdi_yukle(self, yol):
        try:
            self.rgb = np.asarray(Image.open(yol).convert("RGB"))
        except OSError as hata:
            messagebox.showerror("Görsel açılamadı", str(hata))
            return
        self.girdi_yolu = yol
        h, w = self.rgb.shape[:2]
        self.girdi_yazisi.set(f"{os.path.basename(yol)}  ({w}x{h})")
        etikete_koy(self.harita_etiketleri["orijinal"],
                    sigdir(Image.fromarray(self.rgb), HARITA_BOYUTU, HARITA_BOYUTU))

    def _parametreler(self):
        """Arayüzdeki değerleri okuyup doğrular; hatalıysa ValueError fırlatır."""
        try:
            sigmalar = [float(s) for s in self.sigmalar.get().replace(",", " ").split()]
            agirliklar = [float(s) for s in self.agirliklar.get().replace(",", " ").split()]
            isik_sigma = float(self.isik_sigma.get()) if self.isik_sigma.get().strip() else None
            siddet, ao_sigma = float(self.siddet.get()), float(self.ao_sigma.get())
        except (ValueError, tk.TclError):
            raise ValueError("Sayısal alanlarda geçersiz değer var.") from None
        if not sigmalar or len(sigmalar) != len(agirliklar):
            raise ValueError("Ölçek sigmaları ve ağırlıkları aynı sayıda olmalı.")
        return dict(siddet=siddet, ters=self.ters.get(), tile=self.tile.get(),
                    y_ters=self.y_ters.get(), isik_temizle=self.isik_temizle.get(),
                    isik_sigma=isik_sigma, sigmalar=sigmalar, agirliklar=agirliklar,
                    ao_sigma=ao_sigma)

    def uret(self):
        if self.rgb is None:
            messagebox.showinfo("Görsel yok", "Önce bir görsel seçin.")
            return
        try:
            p = self._parametreler()
        except ValueError as hata:
            messagebox.showerror("Parametre hatası", str(hata))
            return
        rgb = self.rgb
        self.uret_dugmesi.configure(state="disabled")
        self.durum.set("Haritalar hesaplanıyor…")

        def hesapla():
            t = time.perf_counter()
            adimlar = height_map_adimlari(rgb, p["isik_temizle"], p["isik_sigma"],
                                          p["sigmalar"], p["agirliklar"], p["ters"], p["tile"])
            h = adimlar["height"]
            normal = normal_map(h, p["siddet"], p["y_ters"], p["tile"])
            ao = ambient_occlusion(h, p["ao_sigma"], p["tile"])
            sure = time.perf_counter() - t
            gx, gy = sobel(h, p["tile"])
            # Önizleme normal map'i her zaman OpenGL tarzı yorumlar.
            normal_gl = normal_map(h, p["siddet"], False, p["tile"]) if p["y_ters"] else normal
            return dict(p=p, adimlar=adimlar, normal=normal, normal_gl=normal_gl, ao=ao,
                        gx=gx, gy=gy, sure=sure, rgb=rgb,
                        onizleme=onizleme_verisi(rgb, h, normal_gl))
        self.arka_planda(hesapla, self._uretim_bitti)

    def _uretim_bitti(self, sonuc):
        self.sonuc = sonuc
        self.onizleme = sonuc["onizleme"]
        self.uret_dugmesi.configure(state="normal")
        h, w = sonuc["rgb"].shape[:2]
        self.sure_yazisi.set(f"{w}x{h} görsel {sonuc['sure']:.2f} sn'de işlendi "
                             f"(height + normal + AO).")
        self.durum.set("Haritalar hazır. Diğer sekmeler güncellendi.")
        for anahtar, dizi in (("height", sonuc["adimlar"]["height"]),
                              ("normal", sonuc["normal"]), ("ao", sonuc["ao"])):
            etikete_koy(self.harita_etiketleri[anahtar],
                        sigdir(pil_gorsel(dizi), HARITA_BOYUTU, HARITA_BOYUTU))
        self._adimlari_doldur()
        self._onizleme_gorsellerini_hazirla()
        self.onizleme_ciz()
        self.doseme_ciz()

    def kaydet(self):
        if self.sonuc is None:
            messagebox.showinfo("Harita yok", "Önce haritaları üretin.")
            return
        klasor = filedialog.askdirectory(title="Çıktı klasörü", initialdir=PROJE_KLASORU)
        if not klasor:
            return
        ad = os.path.splitext(os.path.basename(self.girdi_yolu))[0]
        yollar = haritalari_kaydet(klasor, ad, self.sonuc["adimlar"]["height"], self.sonuc["normal"],
                                   self.sonuc["ao"] if self.ao_kaydet.get() else None)
        self.durum.set("Kaydedildi: " + ", ".join(os.path.basename(y) for y in yollar.values()))
        messagebox.showinfo("Kaydedildi", "\n".join(yollar.values()))

    # =========================================================== 2. İşlem Adımları

    def _adimlar_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=(BOSLUK, BOSLUK, 0, 0))
        self.defter.add(sekme, text="  2. İşlem Adımları  ")
        ttk.Label(sekme, wraplength=1200, text=(
            "Height map ve normal map'in nasıl üretildiği, adım adım. Her görsel bir önceki adımın "
            "çıktısıdır. Parametreleri 'Haritalar' sekmesinde değiştirip yeniden üretince burası "
            "da güncellenir.")).pack(anchor="w", pady=(0, 8))
        dis, self.adim_cercevesi, self.adim_tuvali = kaydirilabilir_cerceve(sekme)
        dis.pack(fill="both", expand=True)

    def _kart(self, sira, baslik, aciklama, gorsel=None):
        """Bir adım kartı: başlık, görsel ve tek cümlelik açıklama."""
        kart = ttk.Frame(self.adim_cercevesi, padding=6, relief="groove")
        kart.grid(row=sira // 5, column=sira % 5, padx=5, pady=5, sticky="n")
        ttk.Label(kart, text=f"{sira + 1}. {baslik}", style="Baslik.TLabel").pack(anchor="w")
        if gorsel is not None:
            etiket = ttk.Label(kart)
            etiket.pack(pady=3)
            etikete_koy(etiket, sigdir(gorsel, KART_BOYUTU, KART_BOYUTU))
        ttk.Label(kart, text=aciklama, wraplength=KART_BOYUTU, foreground="#444").pack(anchor="w")
        return kart

    def _histogram_karti(self, sira, baslik, aciklama, gri):
        """Histogramı tuval üstünde çubuklarla çizer (256 kutu)."""
        kart = self._kart(sira, baslik, aciklama)
        tuval = tk.Canvas(kart, width=KART_BOYUTU, height=120, bg="white", highlightthickness=0)
        tuval.pack(before=kart.winfo_children()[1], pady=3)
        sayilar = histogram(gri).astype(np.float64)
        en_buyuk = max(sayilar.max(), 1)
        for i, sayi in enumerate(sayilar):
            x = i * KART_BOYUTU / 256
            tuval.create_line(x, 120, x, 120 - 115 * sayi / en_buyuk, fill="#3b6ea5")

    def _adimlari_doldur(self):
        for cocuk in self.adim_cercevesi.winfo_children():
            cocuk.destroy()
        s = self.sonuc
        a, p = s["adimlar"], s["p"]
        sira = 0

        def ekle(baslik, aciklama, dizi):
            nonlocal sira
            self._kart(sira, baslik, aciklama, pil_gorsel(dizi))
            sira += 1

        ekle("Orijinal", "Girdi görseli (renkli).", s["rgb"])
        ekle("Gri tonlama", "0.299R + 0.587G + 0.114B. Yükseklik tek sayı olduğu için renk tek "
             "kanala indirildi; parlak = yüksek varsayımı.", a["gri"] / 255)
        if a["isik_temiz"] is not None:
            sigma = p["isik_sigma"] or varsayilan_isik_sigma(a["gri"].shape)
            ekle("Aydınlatma temizlendi", f"Görsel − Gaussian(σ={sigma:g}) + ortalama. Yavaş değişen "
                 "ışık/gölge silindi, doku kaldı (yüksek geçiren filtre).", a["isik_temiz"] / 255)
            once = a["isik_temiz"]
        else:
            once = a["gri"]
        self._histogram_karti(sira, "Histogram (eşitleme öncesi)",
                              "Parlaklıklar dar bir aralığa sıkışmış olabilir.", once)
        sira += 1
        ekle("Histogram eşitlendi", "Birikimli histogram (CDF) ile parlaklıklar 0-255'e yayıldı; "
             "kontrast arttı.", a["esitlenmis"])
        self._histogram_karti(sira, "Histogram (eşitleme sonrası)",
                              "Değerler tüm aralığa yayıldı (CDF yaklaşık doğrusal).",
                              a["esitlenmis"] * 255)
        sira += 1
        for sigma, agirlik, bulanik in a["olcekler"]:
            ekle(f"Ölçek σ={sigma:g} (ağırlık {agirlik:g})",
                 "Küçük σ ince pürüzü, büyük σ taşın genel şeklini taşır.", bulanik)
        ekle("Height map", "Ölçeklerin ağırlıklı toplamı, 0-1'e normalize edildi"
             + (" ve ters çevrildi." if p["ters"] else "."), a["height"])
        ekle("Sobel gx", "Sağ − sol: yatay eğim. Gri = düz, açık = sağa doğru yükseliyor.",
             gradyan_gorsel(s["gx"]))
        ekle("Sobel gy", "Üst − alt: dikey eğim (Y yukarı, OpenGL tarzı). Açık = yukarı yükseliyor.",
             gradyan_gorsel(s["gy"]))
        ekle("Normal map", f"n = normalize(−gx·{p['siddet']:g}, −gy·{p['siddet']:g}, 1), renk = "
             "(n·0.5+0.5)·255. Düz yüzey (128,128,255) mavisi."
             + (" Y ters (DirectX)." if p["y_ters"] else ""), s["normal"])
        ekle("Ambient occlusion", f"Gaussian(σ={p['ao_sigma']:g}) − height > 0 olan yerler çukurdur, "
             "koyu gösterilir.", s["ao"])
        self.adim_tuvali.yview_moveto(0)

    # ============================================================ 3. Işık Önizleme

    def _onizleme_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=BOSLUK)
        self.defter.add(sekme, text="  3. Işık Önizleme  ")
        ust = ttk.Frame(sekme)
        ust.pack(fill="x")
        self.mod = tk.IntVar(value=4)
        for deger, yazi in ((1, "1  Doku × aydınlatma"), (2, "2  Sadece normal map"),
                            (3, "3  Sadece height map"), (4, "4  Karşılaştırma")):
            ttk.Radiobutton(ust, text=yazi, value=deger, variable=self.mod,
                            command=self.onizleme_ciz).pack(side="left", padx=(0, 14))
        self.isik_yazisi = tk.StringVar(value="")
        ttk.Label(ust, textvariable=self.isik_yazisi, font=("Consolas", 10)).pack(side="right")
        ttk.Label(sekme, foreground="#444", wraplength=1250, text=(
            "Fareyi görselin üstünde gezdirin: ışık fare yönünden gelir (ortada = tepeden). "
            "Aydınlatma Lambert ile hesaplanır: parlaklık = max(0, n · L). Karşılaştırmada solda "
            "haritasız sade doku (düz normal), sağda normal map + height'tan türetilen AO eklenmiş "
            "hali aynı ışık altında. Klavyede 1-4 ile mod değişir.")).pack(anchor="w", pady=6)
        self.onizleme_tuvali = tk.Canvas(sekme, bg="#1e1e22", highlightthickness=0)
        self.onizleme_tuvali.pack(fill="both", expand=True)
        self.onizleme_tuvali.bind("<Motion>", self._fare_hareketi)

    def _onizleme_gorsellerini_hazirla(self):
        aw, ah = self.onizleme["boyut"]
        self.onizleme_normal = ImageTk.PhotoImage(
            Image.fromarray(self.onizleme["normal_rgb"]).resize((aw, ah), Image.LANCZOS))
        self.onizleme_height = ImageTk.PhotoImage(
            Image.fromarray(self.onizleme["height_rgb"]).resize((aw, ah), Image.LANCZOS))
        self.fare = (aw // 4, ah // 4)               # başlangıçta ışık sol üstten

    def _fare_hareketi(self, olay):
        """Her fare olayında çizmek yerine en fazla ~60 kare/sn çizeriz."""
        self.fare = (olay.x, olay.y)
        if not self.cizim_bekliyor:
            self.cizim_bekliyor = True
            self.kok.after(16, self.onizleme_ciz)

    def onizleme_ciz(self):
        self.cizim_bekliyor = False
        t = self.onizleme_tuvali
        t.delete("all")
        if self.onizleme is None:
            t.create_text(20, 20, anchor="nw", fill="white", text="Önce haritaları üretin.")
            return
        aw, ah = self.onizleme["boyut"]
        mod = self.mod.get()
        genislik = 2 * aw + BOSLUK if mod == 4 else aw
        isik = isik_yonu(self.fare[0], self.fare[1], genislik / 2, ah / 2, max(aw, ah) / 2)
        self.isik_yazisi.set(f"ışık = ({isik[0]:+.2f}, {isik[1]:+.2f}, {isik[2]:+.2f})")

        def ciz(dizi_0_1, x):
            foto = ImageTk.PhotoImage(pil_gorsel(dizi_0_1))
            t.create_image(x, 0, image=foto, anchor="nw")
            return foto

        if mod == 1:
            self._fotolar = [ciz(aydinlat(self.onizleme["renk"], self.onizleme["normaller"], isik), 0)]
        elif mod == 2:
            t.create_image(0, 0, image=self.onizleme_normal, anchor="nw")
        elif mod == 3:
            t.create_image(0, 0, image=self.onizleme_height, anchor="nw")
        else:
            sade, haritali = karsilastirma(self.onizleme, isik)
            self._fotolar = [ciz(sade, 0), ciz(haritali, aw + BOSLUK)]
            for x, yazi in ((0, "Sade doku (haritasız)"), (aw + BOSLUK, "Normal + height (AO) eklenmiş")):
                kutu = t.create_text(x + 10, 10, anchor="nw", fill="white", text=yazi,
                                     font=("Segoe UI", 10, "bold"))
                x0, y0, x1, y1 = t.bbox(kutu)
                t.tag_lower(t.create_rectangle(x0 - 5, y0 - 3, x1 + 5, y1 + 3, fill="#000000",
                                               outline=""), kutu)
        if mod in (1, 4):                             # ışık kaynağının konumu
            fx, fy = self.fare
            t.create_oval(fx - 6, fy - 6, fx + 6, fy + 6, outline="#ffe066", width=2)

    # ============================================================ 4. Döşeme kontrolü

    def _doseme_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=BOSLUK)
        self.defter.add(sekme, text="  4. Döşeme Kontrolü  ")
        ust = ttk.Frame(sekme)
        ust.pack(fill="x")
        self.doseme_haritasi = tk.StringVar(value="normal")
        for deger, yazi in (("orijinal", "Orijinal"), ("height", "Height"),
                            ("normal", "Normal"), ("ao", "AO")):
            ttk.Radiobutton(ust, text=yazi, value=deger, variable=self.doseme_haritasi,
                            command=self.doseme_ciz).pack(side="left", padx=(0, 12))
        ttk.Label(ust, text="   Tekrar:").pack(side="left")
        self.doseme_tekrar = tk.IntVar(value=3)
        ttk.Spinbox(ust, from_=2, to=4, width=4, textvariable=self.doseme_tekrar,
                    command=self.doseme_ciz).pack(side="left", padx=4)
        ttk.Label(sekme, foreground="#444", wraplength=1250, text=(
            "Seçilen harita yan yana ve alt alta dizilir. Oyunda doku tekrarlandığında ek yeri "
            "görünmemesi için 'Haritalar' sekmesinde 'Döşenebilir (tile)' açık olmalı: o zaman "
            "konvolüsyonlarda kenar dolgusu 'wrap' olur (sağdan taşan çekirdek soldaki piksellere "
            "bakar). Kapalıyken 'reflect' kullanılır ve kenarlarda iz kalabilir. (Girdi görselinin "
            "kendisi döşenebilir değilse orijinalde de ek yeri görünür.)")).pack(anchor="w", pady=6)
        self.doseme_bilgi = tk.StringVar(value="")
        ttk.Label(sekme, textvariable=self.doseme_bilgi, style="Baslik.TLabel").pack(anchor="w")
        self.doseme_etiketi = ttk.Label(sekme)
        self.doseme_etiketi.pack(pady=6)

    def doseme_ciz(self):
        if self.sonuc is None:
            return
        s = self.sonuc
        dizi = {"orijinal": s["rgb"], "height": s["adimlar"]["height"],
                "normal": s["normal"], "ao": s["ao"]}[self.doseme_haritasi.get()]
        try:
            n = int(self.doseme_tekrar.get())
        except (ValueError, tk.TclError):
            n = 3
        gorsel = pil_gorsel(dizi)
        dosenmis = Image.new(gorsel.mode, (gorsel.width * n, gorsel.height * n))
        for i in range(n):
            for j in range(n):
                dosenmis.paste(gorsel, (j * gorsel.width, i * gorsel.height))
        etikete_koy(self.doseme_etiketi, sigdir(dosenmis, 620, 620))
        self.doseme_bilgi.set(f"{n}x{n} döşeme  —  tile modu: {'AÇIK (wrap)' if s['p']['tile'] else 'KAPALI (reflect)'}")

    # ==================================================================== 5. Testler

    def _testler_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=BOSLUK)
        self.defter.add(sekme, text="  5. Testler  ")
        ust = ttk.Frame(sekme)
        ust.pack(fill="x")
        self.test_dugmesi = ttk.Button(ust, text="Testleri çalıştır", style="Buyuk.TButton",
                                       command=self.testleri_calistir)
        self.test_dugmesi.pack(side="left")
        self.test_ozeti = tk.StringVar(value="test_islemler.py: gri tonlama, konvolüsyon "
                                             "(çift döngülü referansla), Gaussian, Sobel, normal map, "
                                             "tile, histogram, AO, önizleme hesapları ve hız.")
        ttk.Label(ust, textvariable=self.test_ozeti, wraplength=1000).pack(side="left", padx=12)
        cerceve = ttk.Frame(sekme)
        cerceve.pack(fill="both", expand=True, pady=8)
        self.test_metni = tk.Text(cerceve, font=("Consolas", 10), wrap="none")
        cubuk = ttk.Scrollbar(cerceve, command=self.test_metni.yview)
        self.test_metni.configure(yscrollcommand=cubuk.set)
        self.test_metni.pack(side="left", fill="both", expand=True)
        cubuk.pack(side="right", fill="y")
        self.test_metni.tag_configure("gecti", foreground="#1a7f37")
        self.test_metni.tag_configure("kaldi", foreground="#c0392b", font=("Consolas", 10, "bold"))
        self.test_metni.tag_configure("ozet", font=("Consolas", 11, "bold"))

    def testleri_calistir(self):
        """test_islemler.py'yi ayrı bir Python sürecinde çalıştırır (komut satırında
        çalıştırmakla birebir aynı) ve çıktısını satır satır pencereye aktarır."""
        self.test_metni.delete("1.0", "end")
        self.test_dugmesi.configure(state="disabled")
        self.test_ozeti.set("Testler çalışıyor…")
        ortam = dict(os.environ, PYTHONIOENCODING="utf-8")

        def calistir():
            surec = subprocess.Popen(
                [sys.executable, "-u", os.path.join(PROJE_KLASORU, "test_islemler.py")],
                cwd=PROJE_KLASORU, env=ortam, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            for satir in surec.stdout:
                self.kuyruk.put((self._test_satiri, satir))
            return surec.wait()
        self.arka_planda(calistir, self._testler_bitti)

    def _test_satiri(self, satir):
        etiket = ("gecti" if satir.startswith("GEÇTİ") else "kaldi" if satir.startswith("KALDI")
                  else "ozet" if "test geçti" in satir else None)
        self.test_metni.insert("end", satir, etiket)
        self.test_metni.see("end")

    def _testler_bitti(self, kod):
        self.test_dugmesi.configure(state="normal")
        son = self.test_metni.get("end-2l", "end").strip()
        self.test_ozeti.set(("Tüm testler geçti: " if kod == 0 else "Başarısız test var: ") + son)

    # ========================================================== 6. OpenCV doğrulama

    def _dogrulama_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=BOSLUK)
        self.defter.add(sekme, text="  6. OpenCV Doğrulama  ")
        ust = ttk.Frame(sekme)
        ust.pack(fill="x")
        self.dogrulama_dugmesi = ttk.Button(ust, text="Doğrulamayı çalıştır", style="Buyuk.TButton",
                                            command=self.dogrulama_calistir)
        self.dogrulama_dugmesi.pack(side="left")
        self.dogrulama_durumu = tk.StringVar(value=(
            "Elle yazılan işlemler OpenCV'nin hazır fonksiyonlarıyla aynı girdide karşılaştırılır. "
            "OpenCV sadece burada kullanılır, ana kodda yoktur."))
        ttk.Label(ust, textvariable=self.dogrulama_durumu, wraplength=1000).pack(side="left", padx=12)

        ttk.Label(sekme, text="Doğruluk (256x256 rastgele görsel)", style="Baslik.TLabel").pack(anchor="w", pady=(12, 2))
        self.dogruluk_tablosu = self._tablo(sekme, [("İşlem", 190), ("En büyük fark", 120),
                                                    ("Tolerans", 90), ("Sonuç", 80), ("Not", 420)], 7)
        ttk.Label(sekme, text="Hız (en iyi 3 ölçüm)", style="Baslik.TLabel").pack(anchor="w", pady=(12, 2))
        self.hiz_tablosu = self._tablo(sekme, [("Boyut", 100), ("İşlem", 200), ("Bizim kod", 120),
                                               ("OpenCV", 120), ("Oran", 90)], 9)
        ttk.Label(sekme, foreground="#444", wraplength=1250, text=(
            "Oran = bizim süre / OpenCV süresi. OpenCV C++ ile yazılmış ve SIMD işlemci komutlarıyla "
            "optimize edilmiştir; bizim kod okunaklı NumPy'dir. Sonuçlar aynı, hız farklı. "
            "Sobel'de bizim gy = −OpenCV gy'dir, çünkü OpenGL normal map'leri için Y'yi yukarı "
            "pozitif aldık.")).pack(anchor="w", pady=8)

    def _tablo(self, ust, sutunlar, satir_sayisi):
        tablo = ttk.Treeview(ust, columns=[ad for ad, _ in sutunlar], show="headings",
                             height=satir_sayisi)
        for ad, genislik in sutunlar:
            tablo.heading(ad, text=ad)
            tablo.column(ad, width=genislik, anchor="w")
        tablo.tag_configure("kaldi", foreground="#c0392b")
        tablo.pack(anchor="w")
        return tablo

    def dogrulama_calistir(self):
        if PROJE_KLASORU not in sys.path:
            sys.path.insert(0, PROJE_KLASORU)
        import dogrulama_opencv as d
        if d.cv2 is None:
            self.dogrulama_durumu.set("OpenCV (cv2) kurulu değil; doğrulama atlandı. "
                                      "Kurmak için: pip install opencv-python")
            return
        for tablo in (self.dogruluk_tablosu, self.hiz_tablosu):
            tablo.delete(*tablo.get_children())
        self.dogrulama_dugmesi.configure(state="disabled")
        self.dogrulama_durumu.set(f"OpenCV {d.cv2.__version__}: doğruluk hesaplanıyor…")

        def calistir():
            satirlar = [k() for k in d.KARSILASTIRMALAR]
            self.kuyruk.put((self._dogruluk_geldi, satirlar))
            return d.hiz_tablosu()
        self.arka_planda(calistir, self._hiz_geldi)

    def _dogruluk_geldi(self, satirlar):
        for ad, fark, tolerans, notu in satirlar:
            tamam = fark <= tolerans
            self.dogruluk_tablosu.insert("", "end", values=(ad, f"{fark:.2e}", f"{tolerans:.0e}",
                                                            "GEÇTİ" if tamam else "KALDI", notu),
                                         tags=() if tamam else ("kaldi",))
        self.dogrulama_durumu.set("Doğruluk tamam. Hız ölçülüyor (10-20 sn sürebilir)…")

    def _hiz_geldi(self, satirlar):
        for boyut, ad, t_bizim, t_ocv, oran in satirlar:
            self.hiz_tablosu.insert("", "end", values=(boyut, ad, f"{t_bizim:.1f} ms",
                                                       f"{t_ocv:.1f} ms", f"{oran:.0f}x"))
        self.dogrulama_dugmesi.configure(state="normal")
        self.dogrulama_durumu.set("Doğrulama bitti.")

    # ========================================================= 7. Unity'de Kullanım

    def _unity_sekmesi(self):
        sekme = ttk.Frame(self.defter, padding=BOSLUK)
        self.defter.add(sekme, text="  7. Unity'de Kullanım  ")
        metin = tk.Text(sekme, wrap="word", font=("Segoe UI", 11), relief="flat",
                        background=self.kok.cget("background"))
        metin.pack(fill="both", expand=True)
        metin.tag_configure("baslik", font=("Segoe UI", 13, "bold"), spacing1=10, spacing3=4)
        bolumler = [
            ("Unity'ye aktarma", [
                "1. Normal map (_normal.png): Inspector'da Texture Type = Normal map, Apply.",
                "2. Height map (_height.png): sRGB (Color Texture) kutusunu kapatın; bu renk değil, veridir.",
                "3. AO (_ao.png): sRGB kapalı.",
                "4. Materyal (Built-in Standard veya URP/HDRP Lit): Albedo = orijinal doku, Normal Map = "
                "_normal.png, Height Map = _height.png (parallax ≈ 0.02 ile başlayın), Occlusion = _ao.png.",
                "5. Doku tekrarlanacaksa 'Döşenebilir (tile)' ile üretin ve materyalde Tiling'i artırın.",
            ]),
            ("Normal map yönü", [
                "Unity ve Godot OpenGL tarzı (yeşil = yukarı) bekler: varsayılan çıktı doğrudur.",
                "Unreal Engine DirectX tarzı bekler: 'Y ters (DirectX / Unreal)' seçeneğini açın.",
            ]),
            ("Sınırlılıklar", [
                "• Tek fotoğraftan gerçek derinlik çıkmaz; parlaklık yükseklik gibi yorumlanır.",
                "• Renk ile yükseklik her zaman uyuşmaz (açık renk harç, koyu lekeler). "
                "'Yüksekliği ters çevir' sadece tüm görseli çevirir.",
                "• Fotoğraftaki sert gölgeler çukur sanılır; aydınlatma temizleme sadece geniş ölçekli "
                "gradyanları siler.",
                "• Siluet düz kalır: normal ve parallax sadece ışığı değiştirir, geometriyi değil.",
                "• AO basit bir yaklaşımdır, ışın tabanlı gerçek ortam gölgesi değildir.",
            ]),
        ]
        for baslik, satirlar in bolumler:
            metin.insert("end", baslik + "\n", "baslik")
            for satir in satirlar:
                metin.insert("end", satir + "\n")
        metin.configure(state="disabled")


def main():
    if sys.platform == "win32":
        # Windows ölçeklendirmesinde (%125, %150) yazılar bulanık olmasın ve pencere
        # ekrana sığsın diye uygulamayı DPI farkında yapıyoruz.
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    kok = tk.Tk()
    Uygulama(kok)
    kok.mainloop()


if __name__ == "__main__":
    main()
