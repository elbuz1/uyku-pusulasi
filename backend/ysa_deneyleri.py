# BU DOSYA: Yapay sinir aginin ayarlarini tek tek degistirip etkisini olcer.
# Yazi halindeki ayarlari degere cevirmek icin
import ast
# json dosyalari
import json
# Komut satiri girdileri
import sys
# Sure olcumu
import time
# Uyarilar
import warnings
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
# Basari olculeri
from sklearn.metrics import f1_score, matthews_corrcoef, roc_auc_score
# Katlara bolme
from sklearn.model_selection import StratifiedKFold

# Kendi dosyalarimiz
from modeller import RASTGELE, hat_olustur
from veri import VERI_SETLERI
from ysa import YSA

# Uyarilari gizle
warnings.filterwarnings("ignore")

# Klasorler
PROJE = Path(__file__).resolve().parent.parent
SONUC = PROJE / "sonuclar"
# Veri seti adi komuttan gelir, verilmezse derin uyku
VERI_SETI = sys.argv[1] if len(sys.argv) > 1 else "derin_uyku"
SEKIL = PROJE / "figures" / "ysa_deneyleri"
TABLO = SONUC / "ysa_deneyleri.csv"
# Baska veri setiyse sonuclari ayri yere yaz ki oncekinin ustune yazilmasin
if VERI_SETI != "derin_uyku":
    SEKIL = SEKIL / VERI_SETI
    TABLO = SONUC / f"ysa_deneyleri_{VERI_SETI}.csv"
# YSA yavas oldugundan 5 kat yeterli
K = 5


# egitim.py'nin YSA icin buldugu en iyi ayarlar
def temel_ayarlar():
    with open(SONUC / f"{VERI_SETI}_ayarlar.json", encoding="utf-8") as f:
        a = json.load(f)["Yapay Sinir Agi"]
    # Adlari sadelestir, degerleri cevir
    a = {k.replace("model__", ""): ast.literal_eval(v) for k, v in a.items()}
    # Sabit tutulan ayarlari ekle
    a.update(class_weight="balanced", epoch=150, batch_boyutu=32)
    return a


# Yapilacak deneylerin listesi
def deneyler(t):
   
    # Temel ayarlari alir, yalnizca verileni degistirir
    def d(**degisiklik):
        return {**t, **degisiklik}
    return {
        # A: bir parcayi cikarinca ne oluyor
        "A) Ablasyon": {
            "Tam model": d(),
            "- Dropout": d(dropout=0.0),
            "- L2": d(l2=0.0),
            "- class_weight": d(class_weight=None),
            "- Dropout ve L2": d(dropout=0.0, l2=0.0),
        },
        # B: ne zaman duralim, ogrenme oranini kucultelim mi
        "B) Eğitim stratejisi": {
            "Sabit 150 epoch": d(),
            "Early stopping": d(epoch=300, erken_durdurma=True),
            "ReduceLROnPlateau": d(lr_zamanlayici="plateau"),
            "ES + Plateau": d(epoch=300, erken_durdurma=True, lr_zamanlayici="plateau"),
        },
        # C: bir seferde kac kisiye bakilsin
        "C) Batch size": {f"batch={b}": d(batch_boyutu=b) for b in (16, 32, 64, 128)},
        # D: ogrenme adimi ne kadar buyuk olsun
        "D) Öğrenme oranı": {f"lr={lr}": d(ogrenme_orani=lr) for lr in (0.0005, 0.001, 0.005, 0.01)},
    }


# Tek bir ayari 5 katla dener
def calistir_bir(ayar, X, y, sayisal, kategorik, kat):
    # Sonuc kutulari
    auc, f1, mcc, epoch, en_iyi, egri = [], [], [], [], [], None
    # Katlari dolas
    for i, (egt, test) in enumerate(kat):
        # Agi kur ve egit
        h = hat_olustur(YSA(**ayar), sayisal, kategorik).fit(X.iloc[egt], y.iloc[egt])
        # Test olasiliklari
        p = h.predict_proba(X.iloc[test])[:, 1]
        # Gercek sonuclar
        yt = y.iloc[test]
        # Puanlari ekle
        auc.append(roc_auc_score(yt, p)); f1.append(f1_score(yt, p >= 0.5))
        mcc.append(matthews_corrcoef(yt, p >= 0.5))
        # Hattin icindeki YSA nesnesi
        m = h.named_steps["model"]
        # Kac epoch calistigi ve en iyi epoch
        epoch.append(m.calisan_epoch_); en_iyi.append(m.en_iyi_epoch_)
        # Grafik icin yalnizca ilk katin egrisini sakla
        if i == 0:
            egri = m.gecmis_
    # Ortalamalari ver
    return {"AUC": np.mean(auc), "AUC_std": np.std(auc), "F1": np.mean(f1), "MCC": np.mean(mcc),
            "Calisan_epoch": np.mean(epoch), "En_dusuk_val_loss_epoch": np.mean(en_iyi)}, egri


# Bir deney grubunun grafigini cizer
def grup_grafigi(grup, egriler, tablo):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.3),
                                 gridspec_kw={"width_ratios": [2, 1]})
    # Sol: her denemenin dogrulama kaybi
    for etiket, g in egriler.items():
        a1.plot(range(1, len(g["val_loss"]) + 1), g["val_loss"], label=etiket, lw=1.4)
    # 100. epoch cizgisi
    a1.axvline(100, c="gray", ls=":", lw=1)
    a1.set_xlabel("Epoch"); a1.set_ylabel("Doğrulama kaybı")
    a1.set_title("Doğrulama kaybı (1. kat)"); a1.legend(fontsize=8); a1.grid(alpha=0.3)
    # Sag: AUC cubuklari ve oynakliklari
    t = tablo[tablo["Grup"] == grup]
    a2.barh(t["Deney"], t["AUC"], xerr=t["AUC_std"], color="tab:blue", alpha=0.8)
    a2.set_xlim(max(0.5, t["AUC"].min() - 0.08), min(1.0, t["AUC"].max() + 0.06))
    a2.invert_yaxis(); a2.set_xlabel(f"{K} kat CV AUC"); a2.set_title("AUC (± std)")
    a2.grid(alpha=0.3, axis="x")
    fig.suptitle(f"YSA deneyleri - {VERI_SETI} - {grup}")
    fig.tight_layout()
    # Dosya adi icin grubun harfi (a, b, c, d)
    ad = grup.split(")")[0].lower()
    fig.savefig(SEKIL / f"ysa_{ad}.png", dpi=150); plt.close(fig)


# Ogrenme oraninin zamanla nasil kuculdugunu cizer
def lr_grafigi(egri_plateau, egri_es_plateau):
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for ad, g in [("ReduceLROnPlateau", egri_plateau), ("ES + Plateau", egri_es_plateau)]:
        # Kayit varsa ciz
        if g and "learning_rate" in g:
            ax.plot(range(1, len(g["learning_rate"]) + 1), g["learning_rate"], label=ad)
    # Logaritmik eksen: cok kucuk sayilar da gorunsun
    ax.set_yscale("log"); ax.set_xlabel("Epoch"); ax.set_ylabel("Öğrenme oranı (log)")
    ax.set_title("Öğrenme oranı zamanlaması (1. kat)"); ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(SEKIL / "ysa_ogrenme_orani_zamanlama.png", dpi=150)
    plt.close(fig)


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    SEKIL.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    # Veriyi al
    X, y, sayisal, kategorik = VERI_SETLERI[VERI_SETI]()
    # Butun denemeler ayni katlari kullansin
    kat = list(StratifiedKFold(K, shuffle=True, random_state=RASTGELE).split(X, y))
    # Temel ayarlar
    t = temel_ayarlar()
    print(f"Temel YSA: {t}\n")

    # Sonuc kutulari
    satirlar, tum_egriler = [], {}
    bas = time.time()
    # Her deney grubu
    for grup, liste in deneyler(t).items():
        print(grup)
        egriler = {}
        # Gruptaki her deneme
        for etiket, ayar in liste.items():
            t0 = time.time()
            # Denemeyi yap
            sonuc, egri = calistir_bir(ayar, X, y, sayisal, kategorik, kat)
            # Sonucu sakla
            satirlar.append({"Grup": grup, "Deney": etiket, **sonuc})
            egriler[etiket] = egri
            tum_egriler[etiket] = egri
            print(f"  {etiket:20s} AUC={sonuc['AUC']:.3f}±{sonuc['AUC_std']:.3f}  "
                  f"F1={sonuc['F1']:.3f}  MCC={sonuc['MCC']:.3f}  "
                  f"epoch={sonuc['Calisan_epoch']:.0f} (en iyi val_loss @ {sonuc['En_dusuk_val_loss_epoch']:.0f})"
                  f"  [{time.time() - t0:.0f} sn]")
        # Tabloya cevir ve grubun grafigini ciz
        tablo = pd.DataFrame(satirlar)
        grup_grafigi(grup, egriler, tablo)

    # Tabloyu kaydet
    tablo.round(4).to_csv(TABLO, index=False, encoding="utf-8-sig")
    # Ogrenme orani grafigi
    lr_grafigi(tum_egriler.get("ReduceLROnPlateau"), tum_egriler.get("ES + Plateau"))
    print(f"\nToplam süre: {(time.time() - bas) / 60:.1f} dk")
    print(f"Grafikler: {SEKIL}   Tablo: {TABLO}")
