# BU DOSYA: "Butun ozellikler" ile "secilmis ozellikler" sonuclarini yan yana koyar.
# Yeni model egitmez, egitim.py'nin kaydettigi tablolari okur.
# Dosya yollari
from pathlib import Path

# Grafik
import matplotlib
# Pencere acma
matplotlib.use("Agg")
import matplotlib.pyplot as plt
# Sayi dizileri
import numpy as np
# Tablolar
import pandas as pd

# Kendi veri.py dosyamiz
from veri import VERI_SETLERI

# Klasorler
PROJE = Path(__file__).resolve().parent.parent
SONUC = PROJE / "sonuclar"
SEKIL = PROJE / "figures" / "ozellik_secimi"

# Karsilastirilacak veri setleri ve grafikteki adlari
SETLER = {"derin_uyku": "Derin uyku", "ogrenci": "Öğrenci"}
# Karsilastirilacak olculer
OLCUTLER = ["AUC", "F1", "MCC"]
# Mavi: tum ozellikler, turuncu: secilmisler
RENK_TUM, RENK_SECILI = "#257de0", "#f47230"


# Bir veri setinin iki sonuc tablosunu karsilastirir
def karsilastir(ad, yontem):
    # Butun ozelliklerle alinan sonuclar
    tum = pd.read_csv(SONUC / f"{ad}_{yontem}.csv", index_col=0)
    # Secilmis ozelliklerle alinan sonuclar
    sec = pd.read_csv(SONUC / f"{ad}_secili_{yontem}.csv", index_col=0)
    satirlar = []
    # Her model
    for m in tum.index:
        # Satirin basi
        satir = {"Veri": ad, "Yontem": yontem, "Model": m}
        # Her olcu
        for o in OLCUTLER:
            # Iki deger ve farki (arti ise secim iyilestirmis)
            satir[f"{o}_tum"] = tum.loc[m, o]
            satir[f"{o}_secili"] = sec.loc[m, o]
            satir[f"{o}_fark"] = sec.loc[m, o] - tum.loc[m, o]
            # 10-katta standart sapmayi da ekle
            if yontem == "kfold":
                satir[f"{o}_std_tum"] = tum.loc[m, f"{o}_std"]
        satirlar.append(satir)
    return satirlar


# Farklari noktalarla gosteren grafik
def grafik(tablo):
    # Veri seti x olcu izgarasi
    fig, eksenler = plt.subplots(len(SETLER), len(OLCUTLER), figsize=(12, 7), sharey=True)
    # Her veri seti bir satir
    for i, (ad, baslik) in enumerate(SETLER.items()):
        # Ozellik sayilari
        n_tum = VERI_SETLERI[ad]()[0].shape[1]
        n_sec = VERI_SETLERI[f"{ad}_secili"]()[0].shape[1]
        # Yalnizca 10-kat sonuclari
        t = tablo[(tablo["Veri"] == ad) & (tablo["Yontem"] == "kfold")]
        # Modellerin dikey yeri
        konum = np.arange(len(t))
        # Her olcu bir sutun
        for j, o in enumerate(OLCUTLER):
            ax = eksenler[i, j]
            # Iki noktayi birlestiren cizgi
            ax.hlines(konum, t[f"{o}_tum"], t[f"{o}_secili"], color="#b5b5b5", lw=2, zorder=1)
            # Tum ozelliklerin noktasi
            ax.scatter(t[f"{o}_tum"], konum, s=60, color=RENK_TUM, edgecolor="white",
                       linewidth=1.5, zorder=2, label="Tüm özellikler")
            # Secilmislerin noktasi
            ax.scatter(t[f"{o}_secili"], konum, s=60, color=RENK_SECILI, marker="D",
                       edgecolor="white", linewidth=1.5, zorder=3, label="Seçili özellikler")
            # Sagdaki noktanin yeri
            sag = t[[f"{o}_tum", f"{o}_secili"]].max(axis=1)
            # Yanina farki yaz
            for k, x, f in zip(konum, sag, t[f"{o}_fark"]):
                ax.annotate(f"{f:+.3f}", (x, k), xytext=(9, 0), textcoords="offset points",
                            va="center", fontsize=8, color="#444444")
            # Bosluk, model adlari, izgara
            ax.margins(x=0.22)
            ax.set_yticks(konum, t["Model"])
            ax.grid(alpha=0.25, axis="x")
            # Gereksiz cerceveyi kaldir
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.tick_params(axis="y", length=0)
            ax.set_title(f"{baslik} ({n_tum} → {n_sec} özellik): {o}", fontsize=10)
    # Ilk model en ustte gorunsun
    eksenler[0, 0].invert_yaxis()
    fig.suptitle("Öznitelik seçiminin etkisi (10-kat çapraz doğrulama ortalaması)\n"
                 "Sayılar: seçili - tüm. Eksenler sıfırdan başlamaz.", fontsize=11)
    # Ortak aciklama kutusu
    kollar, adlar = eksenler[0, 0].get_legend_handles_labels()
    fig.legend(kollar, adlar, loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    # Kaydet
    fig.savefig(SEKIL / "secim_karsilastirma.png", dpi=150)
    plt.close(fig)


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    SEKIL.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    # Butun karsilastirmalari tek tabloda topla
    tablo = pd.DataFrame([s for ad in SETLER for y in ("holdout", "kfold")
                          for s in karsilastir(ad, y)])
    # Kaydet
    tablo.round(4).to_csv(SONUC / "secim_karsilastirma.csv", index=False, encoding="utf-8-sig")
    # Grafigi ciz
    grafik(tablo)
    # Sonuclari ekrana yaz
    for ad in SETLER:
        for y in ("holdout", "kfold"):
            t = tablo[(tablo["Veri"] == ad) & (tablo["Yontem"] == y)]
            print(f"\n{ad} - {y}")
            print(t.drop(columns=["Veri", "Yontem"]).dropna(axis=1).round(3).to_string(index=False))
    print("\nTablo: sonuclar/secim_karsilastirma.csv   "
          "Grafik: figures/ozellik_secimi/secim_karsilastirma.png")
