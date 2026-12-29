# BU DOSYA: "Dusuk" sinifi daha az oldugu icin dengeleme yontemlerini ve karar esigini dener.
# Yazi halindeki ayarlari degere cevirmek icin
import ast
# json dosyalari
import json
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
# imblearn: dengesiz veri kutuphanesi. Azinligi cogaltan yontemler
from imblearn.over_sampling import SMOTE, RandomOverSampler
# Orneklemeyi yalnizca egitimde yapan hat (test verisine dokunmaz)
from imblearn.pipeline import Pipeline as ImbPipeline
# Cogunlugu azaltan yontem
from imblearn.under_sampling import RandomUnderSampler
# Temiz kopya
from sklearn.base import clone
# Basari olculeri
from sklearn.metrics import (average_precision_score, balanced_accuracy_score,
                             f1_score, matthews_corrcoef, precision_recall_curve,
                             roc_auc_score)
# Katlara bolme araclari
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

# Kendi dosyalarimiz
from degerlendirme import metrikler
from modeller import MODELLER, RASTGELE, on_isleme
from veri import VERI_SETLERI

# Uyarilari gizle
warnings.filterwarnings("ignore")

# Klasorler
PROJE = Path(__file__).resolve().parent.parent
SEKIL = PROJE / "figures" / "dengesizlik"
SONUC = PROJE / "sonuclar"
# Bu deney derin uyku verisinde yapilir
VERI_SETI = "derin_uyku"
# Denenecek modeller
MODEL_ADLARI = ["Lojistik Regresyon", "Random Forest", "Gradient Boosting"]

# Denenecek yontemler
YONTEMLER = {
    # Hicbir sey yapma
    "Hiçbiri": None,
    # Azinlik sinifina daha buyuk agirlik ver
    "class_weight": "agirlik",
    # Azinliktan rastgele kisileri tekrar et
    "ROS": RandomOverSampler(random_state=RASTGELE),
    # Cogunluktan rastgele kisileri cikar
    "RUS": RandomUnderSampler(random_state=RASTGELE),
    # Azinliga benzer yapay kisiler uret
    "SMOTE": SMOTE(random_state=RASTGELE, k_neighbors=5),
}


# egitim.py'nin buldugu en iyi ayarlari okur
def ayarlari_oku():
    with open(SONUC / f"{VERI_SETI}_ayarlar.json", encoding="utf-8") as f:
        ham = json.load(f)
    # "None", "0.1" gibi yazilari gercek degere cevirir
    def cevir(v):
        if v == "None":
            return None
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return v
    # Butun modellerin ayarlarini cevir
    return {m: {k: cevir(v) for k, v in d.items()} for m, d in ham.items()}


# Model + dengeleme yontemi hattini kurar
def hat(model_ad, yontem, ayarlar, sayisal, kategorik):
    # Modelin temiz kopyasi
    model = clone(MODELLER[model_ad][0])
    # Ayar adlarinin basindaki model__ kismini at
    p = {k.replace("model__", ""): v for k, v in ayarlar[model_ad].items()}
    # Agirligi burada yontem belirleyecek, eski ayari cikar
    p.pop("class_weight", None)
    # Ayarlari modele ver
    model.set_params(**p)
    # Secilen yontem
    ornekleyici = YONTEMLER[yontem]
    # Yontem agirliksa
    if ornekleyici == "agirlik":
        # Model bunu desteklemiyorsa bu denemeyi atla
        if "class_weight" not in model.get_params():
            return None
        # Agirligi ac
        model.set_params(class_weight="balanced")
        ornekleyici = None
    # Hattin ilk adimi on isleme
    adimlar = [("on_isleme", on_isleme(sayisal, kategorik))]
    # Ornekleme varsa araya ekle
    if ornekleyici is not None:
        adimlar.append(("ornekleme", clone(ornekleyici)))
    # Son adim model
    adimlar.append(("model", model))
    return ImbPipeline(adimlar)


# Bir denemenin puanlarini toplar
def olc(y, p, esik=0.5):
    # Olasiligi 0/1'e cevir
    t = (p >= esik).astype(int)
    # Ortak olculer
    m = metrikler(y, p, esik)
    return {"Dogruluk": m["Dogruluk"], "Dengeli_dogruluk": balanced_accuracy_score(y, t),
            "Duyarlilik": m["Duyarlilik"], "Ozgulluk": m["Ozgulluk"], "Kesinlik": m["Kesinlik"],
            "F1": m["F1"], "MCC": matthews_corrcoef(y, t), "AUC": m["AUC"],
            "PR_AUC": average_precision_score(y, p)}


# Butun model ve yontem ciftlerini 10 katla dener
def karsilastirma(X, y, sayisal, kategorik, ayarlar):
    # 10 kat
    cv = StratifiedKFold(10, shuffle=True, random_state=RASTGELE)
    satirlar = []
    # Her model
    for m_ad in MODEL_ADLARI:
        # Her yontem
        for y_ad in YONTEMLER:
            # Hatti kur
            h = hat(m_ad, y_ad, ayarlar, sayisal, kategorik)
            # Desteklenmiyorsa gec
            if h is None:
                continue
            # Her katin puanlari
            kat = []
            # Katlari dolas
            for egt, test in cv.split(X, y):
                # Egit
                hh = clone(h).fit(X.iloc[egt], y.iloc[egt])
                # Test puanlarini ekle
                kat.append(olc(y.iloc[test], hh.predict_proba(X.iloc[test])[:, 1]))
            # 10 katin ortalamasi
            ort = pd.DataFrame(kat).mean().to_dict()
            # Satiri ekle
            satirlar.append({"Model": m_ad, "Yontem": y_ad, **ort})
            print(f"  {m_ad:20s} {y_ad:13s} Duyarlılık={ort['Duyarlilik']:.3f} "
                  f"Özgüllük={ort['Ozgulluk']:.3f} F1={ort['F1']:.3f} MCC={ort['MCC']:.3f} "
                  f"AUC={ort['AUC']:.3f}")
    # Tabloya cevir ve kaydet
    tablo = pd.DataFrame(satirlar)
    tablo.round(4).to_csv(SONUC / "dengesizlik_karsilastirma.csv", index=False, encoding="utf-8-sig")
    return tablo


# Karsilastirmayi cubuk grafik yapar
def karsilastirma_grafigi(tablo):
    # Gosterilecek olculer
    metrik = ["Duyarlilik", "Ozgulluk", "F1", "MCC"]
    adlar = {"Duyarlilik": "Duyarlılık", "Ozgulluk": "Özgüllük", "F1": "F1", "MCC": "MCC"}
    modeller = tablo["Model"].unique()
    # Her model icin bir grafik
    fig, eksen = plt.subplots(1, len(modeller), figsize=(5 * len(modeller), 4.2), sharey=True)
    for ax, m in zip(eksen, modeller):
        t = tablo[tablo["Model"] == m].set_index("Yontem")[metrik]
        # Cubuklarin yeri ve genisligi
        x = np.arange(len(t)); w = 0.2
        # Her olcu icin yan yana cubuk
        for i, c in enumerate(metrik):
            ax.bar(x + (i - 1.5) * w, t[c], w, label=adlar[c])
        ax.set_xticks(x); ax.set_xticklabels(t.index, rotation=20)
        ax.set_title(m); ax.grid(alpha=0.3, axis="y"); ax.set_ylim(0, 1)
    # Ortak aciklama kutusu
    h, l = eksen[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=9, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("Dengesizlik yöntemleri - derin uyku (10 kat CV)")
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(SEKIL / "yontem_karsilastirma.png", dpi=150); plt.close(fig)


# En iyi uyari sinirini (karar esigini) arar
def esik_ayari(X, y, sayisal, kategorik, ayarlar, m_ad, y_ad):
    # %80/%20 bolme
    X_egt, X_test, y_egt, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RASTGELE)
    # Hatti kur
    h = hat(m_ad, y_ad, ayarlar, sayisal, kategorik)
    # Egitimdeki her kisi icin, onu gormemis modelin olasiligi
    oof = cross_val_predict(h, X_egt, y_egt, method="predict_proba",
                            cv=StratifiedKFold(5, shuffle=True, random_state=RASTGELE))[:, 1]

    # Denenecek esikler
    esikler = np.round(np.arange(0.05, 0.96, 0.01), 2)
    # Her esigin F1 puani
    f1 = [f1_score(y_egt, oof >= e) for e in esikler]
    # En iyisi. Test verisine bakmadan seciliyor
    en_iyi = float(esikler[int(np.argmax(f1))])

    # Butun egitim verisiyle egit
    h.fit(X_egt, y_egt)
    # Test olasiliklari
    p_test = h.predict_proba(X_test)[:, 1]
    # 0,50 ile secilen esigi testte karsilastir
    satirlar = [{"Esik": "0.50 (varsayılan)", **olc(y_test, p_test, 0.5)},
                {"Esik": f"{en_iyi:.2f} (eğitimde F1 en iyi)", **olc(y_test, p_test, en_iyi)}]
    tablo = pd.DataFrame(satirlar)
    tablo.round(4).to_csv(SONUC / "dengesizlik_esik.csv", index=False, encoding="utf-8-sig")

   
    # Esige gore kesinlik ve duyarlilik
    kes, duy, e_pr = precision_recall_curve(y_egt, oof)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2))
    # Sol grafik: esik degistikce olculer
    a1.plot(e_pr, kes[:-1], label="Kesinlik")
    a1.plot(e_pr, duy[:-1], label="Duyarlılık")
    a1.plot(esikler, f1, label="F1", lw=2)
    # 0,50 ve secilen esik cizgileri
    a1.axvline(0.5, c="gray", ls=":", label="0.50")
    a1.axvline(en_iyi, c="red", ls="--", label=f"Seçilen eşik {en_iyi:.2f}")
    a1.set_xlabel("Karar eşiği"); a1.set_ylabel("Değer")
    a1.set_title("Eşiğe göre metrikler (eğitim, out-of-fold)"); a1.legend(fontsize=8)
    a1.grid(alpha=0.3)

    # Sag grafik: kesinlik-duyarlilik egrisi
    k2, d2, _ = precision_recall_curve(y_test, p_test)
    a2.plot(d2, k2, label=f"PR-AUC = {average_precision_score(y_test, p_test):.3f}")
    a2.axhline(y_test.mean(), c="gray", ls="--", label=f"Taban oran ({y_test.mean():.2f})")
    a2.set_xlabel("Duyarlılık"); a2.set_ylabel("Kesinlik")
    a2.set_title("Precision-Recall eğrisi (test)"); a2.legend(); a2.grid(alpha=0.3)
    fig.suptitle(f"Karar eşiği ayarı - {m_ad} + {y_ad}")
    fig.tight_layout(); fig.savefig(SEKIL / "esik_ayari.png", dpi=150); plt.close(fig)
    return en_iyi, tablo


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    SEKIL.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)
    # Veriyi ve ayarlari al
    X, y, sayisal, kategorik = VERI_SETLERI[VERI_SETI]()
    ayarlar = ayarlari_oku()
    print(f"Veri: {VERI_SETI}  ({len(y)} kişi, azınlık sınıfı oranı {y.mean():.2f})\n")

    # A bolumu: yontemleri karsilastir
    print("[A] Yöntem karşılaştırması (10 kat CV, eşik 0.50)")
    tablo = karsilastirma(X, y, sayisal, kategorik, ayarlar)
    karsilastirma_grafigi(tablo)

    # MCC'si en yuksek olani sec
    en = tablo.sort_values(["MCC", "F1"], ascending=False).iloc[0]
    print(f"\n  -> MCC'ye göre en iyi: {en['Model']} + {en['Yontem']} "
          f"(MCC={en['MCC']:.3f}, F1={en['F1']:.3f})")

    # B bolumu: onun esigini ayarla
    print(f"\n[B] Karar eşiği ayarı: {en['Model']} + {en['Yontem']} (test verisinde)")
    esik, et = esik_ayari(X, y, sayisal, kategorik, ayarlar, en["Model"], en["Yontem"])
    print(et.round(3).to_string(index=False))

    # Secimi kaydet
    with open(SONUC / "dengesizlik_secim.json", "w", encoding="utf-8") as f:
        json.dump({"model": en["Model"], "yontem": en["Yontem"], "esik": esik},
                  f, ensure_ascii=False, indent=2)
    print("\nGrafikler: figures/dengesizlik/   Tablolar: sonuclar/dengesizlik_*.csv")
