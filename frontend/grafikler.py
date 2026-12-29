# BU DOSYA: Grafikler sekmesindeki cizimleri hazirlar ve kayitli sonuclari okur.
# csv: Python ile hazir gelir, tablo dosyasi okur
import csv
# Dosya yollari
from pathlib import Path

# matplotlib'in grafik nesnesi (pencerenin icine yerlestirilebilir)
from matplotlib.figure import Figure

# Ana klasor
PROJE = Path(__file__).resolve().parent.parent
# Hazir resimlerin klasoru
SEKILLER = PROJE / "figures"
# Sonuc tablolarinin klasoru
SONUCLAR = PROJE / "sonuclar"

# Renkler. Bir rengi degistirmek icin yalnizca burayi degistirmek yeter
KART = "#131a2e"
CIZGI = "#2b3557"
METIN = "#e8ebf7"
SOLUK = "#a3abc6"
KIRMIZI = "#f87171"
MAVI = "#5ec8f2"
MOR = "#8b7cf6"

# Grafikte gorunecek grup adlari (once 0, sonra 1)
GRUP_ADLARI = {
    "derin_uyku": ("Derin uykusu yüksek olanlar", "Derin uykusu düşük olanlar"),
    "ogrenci": ("Notu 60 ve üstü olanlar", "Notu 60 altı olanlar"),
}

# Dosyada Turkce harfsiz yazilan model adlarinin dogrusu
MODEL_ADLARI = {"Karar Agaci": "Karar Ağacı", "Yapay Sinir Agi": "Yapay Sinir Ağı"}

# (veri, ozellik seti) -> (deney klasoru, aciklama klasoru)
KLASORLER = {
    ("derin_uyku", "tum"): ("derin_uyku", "derin_uyku"),
    ("derin_uyku", "secili"): ("derin_uyku_secili", "derin_uyku_secili"),
    ("ogrenci", "tum"): ("ogrenci", "ogrenci_tum"),
    ("ogrenci", "secili"): ("ogrenci_secili", "ogrenci_secili"),
}

# Listedeki ad -> (klasor turu, dosya adi)
GRAFIK_TURLERI = {
    "ROC eğrileri (10-kat)": ("deney", "roc_kfold.png"),
    "ROC eğrileri (hold-out)": ("deney", "roc_holdout.png"),
    "Karışıklık matrisleri (10-kat)": ("deney", "karisiklik_kfold.png"),
    "Karışıklık matrisleri (hold-out)": ("deney", "karisiklik_holdout.png"),
    "YSA eğitim ve kayıp grafiği": ("deney", "ysa_kayip.png"),
    "SHAP özeti": ("aciklama", "shap_ozet.png"),
    "SHAP önem sırası": ("aciklama", "shap_onem.png"),
    "LIME: doğru bilinen örnek": ("aciklama", "lime_dogru_pozitif.png"),
    "LIME: en emin hata": ("aciklama", "lime_en_emin_hata.png"),
}


# 5.83 -> "5 saat 50 dk"
def sure_yaz(saat):
    # Dakikaya cevir
    dakika = round(float(saat) * 60)
    # Saat ve kalan dakika
    s, dk = dakika // 60, dakika % 60
    # Dakika yoksa
    if dk == 0:
        return f"{s} saat"
    # Saat yoksa
    if s == 0:
        return f"{dk} dk"
    return f"{s} saat {dk} dk"


# Butun grafiklerin ortak koyu renkli bos hali
def bos_sekil(genislik, yukseklik, satir=1, sutun=1):
    # Bos resim
    sekil = Figure(figsize=(genislik, yukseklik), dpi=100, facecolor=KART, layout="constrained")
    # Icindeki cizim alanlari
    eksenler = sekil.subplots(satir, sutun, squeeze=False)
    # Her alanin renklerini ayarla
    for eksen in eksenler.flat:
        eksen.set_facecolor(KART)
        eksen.tick_params(colors=SOLUK, labelsize=10, length=0)
        eksen.xaxis.label.set_color(SOLUK)
        eksen.yaxis.label.set_color(SOLUK)
        # Yalnizca alt cizgi kalsin
        for ad, kenar in eksen.spines.items():
            kenar.set_visible(ad == "bottom")
            kenar.set_color(CIZGI)
    return sekil, eksenler


# Her bilginin sonuca etkisini gosteren cubuk grafik (SHAP)
def etki_grafigi(sonuc):
    # Ozellik -> okunur deger
    okunur = dict(map(tuple, sonuc["girdi_okunur"]))
    # Sirayi ters cevir, en guclu etki en ustte olsun
    etkenler = sonuc["etkenler"][::-1]
    # Cubuklarin adlari
    adlar = [f"{e['ozellik']}: {okunur[e['ozellik']]}" for e in etkenler]
    # Cubuklarin uzunluklari
    degerler = [e["shap"] for e in etkenler]
    # Riski artiran kirmizi, azaltan mavi
    renkler = [KIRMIZI if d > 0 else MAVI for d in degerler]

    # Yukseklik cubuk sayisina gore
    sekil, eksenler = bos_sekil(9.5, 0.42 * len(adlar) + 1.1)
    eksen = eksenler[0][0]
    # Yatay cubuklari ciz
    eksen.barh(adlar, degerler, color=renkler, height=0.55)
    # Ortadaki sifir cizgisi
    eksen.axvline(0, color=SOLUK, linewidth=1)
    # Sag ve sol esit genislikte olsun
    sinir = max(abs(d) for d in degerler) * 1.25 or 1
    eksen.set_xlim(-sinir, sinir)
    # Her cubugun ucuna degerini yaz
    for i, d in enumerate(degerler):
        eksen.annotate(f"{d:+.2f}".replace(".", ","), (d, i), xytext=(6 if d > 0 else -6, 0),
                       textcoords="offset points", va="center", ha="left" if d > 0 else "right",
                       color=METIN, fontsize=10)
    # Yatay sayilari gizle
    eksen.set_xticks([])
    # Yonu acikla
    eksen.set_xlabel("←  olumlu yönde            olumsuz yönde  →")
    eksen.tick_params(axis="y", labelcolor=METIN)
    # Grafigi ver
    return sekil


# "Sunu degistirseydiniz" sonuclarini cizer
def senaryo_grafigi(sonuc):
    # Ilk satir su anki durum
    satirlar = [("Şu anki durumunuz", sonuc["olasilik"])]
    # Senaryolari ekle
    for s in sonuc["senaryolar"]:
        satirlar.append((s["senaryo"], s["yeni_olasilik"]))
    # Ilk satir en ustte gorunsun
    satirlar.reverse()
    # Adlar
    adlar = [s[0] for s in satirlar]
    # Yuzdeler
    oranlar = [s[1] * 100 for s in satirlar]
    # Senaryolar mavi, siz mor
    renkler = [MAVI] * (len(satirlar) - 1) + [MOR]

    # Bos grafik
    sekil, eksenler = bos_sekil(9.5, 0.45 * len(adlar) + 1.2)
    eksen = eksenler[0][0]
    # Cubuklar
    eksen.barh(adlar, oranlar, color=renkler, height=0.55)
    # Yanlarina yuzdeyi yaz
    for i, oran in enumerate(oranlar):
        yazi = ">%99" if oran > 99 else "<%1" if oran < 1 else f"%{oran:.0f}"
        eksen.annotate(yazi, (oran, i), xytext=(6, 0), textcoords="offset points",
                       va="center", color=METIN, fontsize=10, zorder=4,
                       bbox={"facecolor": KART, "edgecolor": "none", "pad": 1})
    # Uyari siniri
    esik = sonuc["esik"] * 100
    # Kesik cizgiyle goster
    eksen.axvline(esik, color=SOLUK, linewidth=1.2, linestyle="--")
    eksen.annotate(f"uyarı sınırı %{esik:.0f}", (esik, 1), xycoords=("data", "axes fraction"),
                   xytext=(0, 4), textcoords="offset points", ha="center", color=SOLUK, fontsize=9)
    # Yaziya yer kalsin diye 100'den biraz fazla
    eksen.set_xlim(0, 108)
    eksen.set_xticks([])
    eksen.tick_params(axis="y", labelcolor=METIN)
    return sekil


# Bir deger degistikce olasiligin egrisi
def egri_grafigi(sonuc, egriler):
    # Her egriye bir alan
    sekil, eksenler = bos_sekil(9.5, 3.1, 1, len(egriler))
    # Egrileri dolas
    for i, egri in enumerate(egriler):
        eksen = eksenler[0][i]
        # Olasiligi yuzdeye cevir
        y = [o * 100 for o in egri["olasilik"]]
        # Egriyi ciz
        eksen.plot(egri["x"], y, color=MAVI, linewidth=2)
        # Uyari siniri
        eksen.axhline(sonuc["esik"] * 100, color=SOLUK, linewidth=1, linestyle="--")
        # Mor nokta: sizin yeriniz
        eksen.plot(egri["deger"], sonuc["olasilik"] * 100, "o", color=MOR, markersize=10,
                   markeredgecolor=METIN)
        # Baslik
        eksen.set_title(egri["ozellik"], color=METIN, fontsize=11)
        # Dikey eksen %0-%100
        eksen.set_ylim(-4, 104)
        eksen.set_yticks([0, 50, 100], ["%0", "%50", "%100"] if i == 0 else ["", "", ""])
        eksen.grid(axis="y", color=CIZGI, linewidth=0.8)
        eksen.set_axisbelow(True)
        # Yatis saatinde 25 yerine 01:00 yaz
        if egri["ozellik"] == "Yatış saati":
            saatler = [21, 23, 25]
            eksen.set_xticks(saatler, [f"{s % 24:02d}:00" for s in saatler])
    return sekil


# Sizi verideki iki grubun ortalamasiyla karsilastirir
def karsilastirma_grafigi(satirlar, veri):
    # Grup adlari
    siniflar = GRUP_ADLARI[veri]
    # Ilk ozellik en ustte
    satirlar = satirlar[::-1]
    # Bos grafik
    sekil, eksenler = bos_sekil(9.5, 0.5 * len(satirlar) + 1.3)
    eksen = eksenler[0][0]

    # Farkli birimleri ayni cizgide gostermek icin degeri 0-1 arasina cevirir
    def konum(satir, deger):
        oran = (deger - satir["min"]) / (satir["max"] - satir["min"])
        # 0-1 disina tasmasin
        return min(max(oran, 0), 1)

    # Her ozellik icin
    for i, satir in enumerate(satirlar):
        # Gri cizgi: verideki aralik
        eksen.plot([0, 1], [i, i], color=CIZGI, linewidth=4, solid_capstyle="round", zorder=1)
        # Mavi daire: 0 grubunun ortalamasi
        eksen.scatter(konum(satir, satir["ortalama"][0]), i, s=90, color=MAVI, zorder=2,
                      label=siniflar[0] if i == 0 else None)
        # Kirmizi kare: 1 grubunun ortalamasi
        eksen.scatter(konum(satir, satir["ortalama"][1]), i, s=90, marker="s", color=KIRMIZI, zorder=2,
                      label=siniflar[1] if i == 0 else None)
        # Mor elmas: siz
        eksen.scatter(konum(satir, satir["siz"]), i, s=120, marker="D", color=MOR,
                      edgecolor=METIN, zorder=3, label="Siz" if i == 0 else None)
    # Ozellik adlari
    eksen.set_yticks(range(len(satirlar)), [s["ozellik"] for s in satirlar])
    eksen.tick_params(axis="y", labelcolor=METIN)
    # Yatay eksenin iki ucu
    eksen.set_xticks([0, 1], ["verideki en düşük", "verideki en yüksek"])
    eksen.set_xlim(-0.08, 1.08)
    eksen.set_ylim(-0.6, len(satirlar) - 0.4)
    # Aciklama kutusu
    eksen.legend(loc="lower center", bbox_to_anchor=(0.5, 1), ncols=3, frameon=False,
                 labelcolor=METIN, fontsize=10)
    return sekil


# Secilen grafigin dosya yolunu bulur
def resim_yolu(veri, ozellik, tur):
    # Klasor adlari
    deney, aciklama = KLASORLER[(veri, ozellik)]
    # Grafik turu ve dosyasi
    grup, dosya = GRAFIK_TURLERI[tur]
    # Deney grafikleri dogrudan figures icinde
    if grup == "deney":
        return SEKILLER / deney / dosya
    # SHAP ve LIME ayri klasorde
    return SEKILLER / "aciklanabilirlik" / aciklama / dosya


# Model basari tablosunu CSV'den okur
def sonuc_tablosu(veri, ozellik, yontem):
    # Dosya adinin basi
    ad = KLASORLER[(veri, ozellik)][0]
    satirlar = []
    # Dosyayi ac
    with open(SONUCLAR / f"{ad}_{yontem}.csv", encoding="utf-8-sig") as dosya:
        # Her satir bir model
        for s in csv.DictReader(dosya):
            # Model adini Turkce yaz
            satir = [MODEL_ADLARI.get(s["Model"], s["Model"])]
            # Gosterilecek olculer
            for sutun in ("Dogruluk", "Duyarlilik", "Ozgulluk", "F1", "MCC", "AUC"):
                # Yaziyi sayiya cevir
                satir.append(float(s[sutun]))
            satirlar.append(satir)
    # Satirlari ver
    return satirlar


# McNemar sonuclarini CSV'den okur
def mcnemar_tablosu(veri, ozellik, yontem):
    # Dosya adinin basi
    ad = KLASORLER[(veri, ozellik)][0]
    satirlar = []
    # Dosyayi ac
    with open(SONUCLAR / f"{ad}_mcnemar_{yontem}.csv", encoding="utf-8-sig") as dosya:
        # Her satir iki modelin karsilastirmasi
        for s in csv.DictReader(dosya):
            # "Random Forest vs KNN" yazisini iki ada ayir
            a, b = [MODEL_ADLARI.get(m, m) for m in s["Karsilastirma"].split(" vs ")]
            # Yalniz A'nin ve yalniz B'nin dogru bildigi kisi sayisi, p degeri
            satirlar.append((a, b, int(s["b (A dogru, B yanlis)"]),
                             int(s["c (A yanlis, B dogru)"]), float(s["p_degeri"])))
    # Satirlari ver
    return satirlar
