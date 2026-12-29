# BU DOSYA: Hangi ozelliklerin gercekten ise yaradigini dort yolla arastirir:
# ileriye dogru, geriye dogru, RFECV ve ablasyon (cikarip bakma).
# Yazi olarak saklanan ayarlari gercek degere cevirmek icin
import ast
# json dosyalari
import json
# Komut satiri girdileri
import sys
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
# statsmodels: p degeri veren lojistik regresyon
import statsmodels.api as sm
# Modelin temiz kopyasi
from sklearn.base import clone
# RFECV: zayif ozellikleri adim adim eleyen yontem
from sklearn.feature_selection import RFECV
# Eksik doldurma
from sklearn.impute import SimpleImputer
# Lojistik regresyon
from sklearn.linear_model import LogisticRegression
# AUC
from sklearn.metrics import roc_auc_score
# Katlara bolme ve puanlama
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
# Olcekleme
from sklearn.preprocessing import StandardScaler

# Kendi dosyalarimiz
from modeller import MODELLER, RASTGELE, hat_olustur
from veri import VERI_SETLERI

# Uyarilari gizle
warnings.filterwarnings("ignore")

# Klasorler
PROJE = Path(__file__).resolve().parent.parent
SEKIL = PROJE / "figures" / "ozellik_secimi"
SONUC = PROJE / "sonuclar"
# Anlamlilik siniri: p degeri 0,05'ten kucukse ozellik anlamli
ALFA = 0.05


# Veriyi sayiya cevirir (bu testler hazir hattimizi kullanamiyor)
def kodla(X_egt, X_test, sayisal, kategorik):
    # Ortancayi yalnizca egitim verisinden ogren
    imp = SimpleImputer(strategy="median").fit(X_egt[sayisal])
    # Olcegi yalnizca egitim verisinden ogren
    olc = StandardScaler().fit(imp.transform(X_egt[sayisal]))

    # Ayni donusumu egitim ve teste uygular
    def donustur(X):
        # Sayisal sutunlar
        s = pd.DataFrame(olc.transform(imp.transform(X[sayisal])), columns=sayisal, index=X.index)
        # Kategorik sutunlar: bosa en sik degeri koy
        k = X[kategorik].fillna(X_egt[kategorik].mode().iloc[0]).astype(str)
        return s, k

    # Egitim verisi
    s_egt, k_egt = donustur(X_egt)
    # Test verisi
    s_test, k_test = donustur(X_test)
    # Kategorileri 0/1 sutunlarina ac, ilkini at (fazlasi ayni bilgiyi tekrar eder)
    kuk_egt = pd.get_dummies(k_egt, drop_first=True, dtype=float)
    # Test sutunlari egitimle ayni olsun
    kuk_test = pd.get_dummies(k_test, dtype=float).reindex(columns=kuk_egt.columns, fill_value=0.0)

    # Hangi ozellik hangi sutunlardan olusuyor
    gruplar = {c: [c] for c in sayisal}
    for c in kategorik:
        gruplar[c] = [k for k in kuk_egt.columns if k.startswith(c + "_")]
    # Tablolari birlestirip ver
    return (pd.concat([s_egt, kuk_egt], axis=1), pd.concat([s_test, kuk_test], axis=1), gruplar)


# Verilen ozelliklerle lojistik regresyon kurar
def logit_kur(Z, y, ozellikler, gruplar):
    # Ozelliklerin sutunlari
    sutunlar = [c for o in ozellikler for c in gruplar[o]]
    # Sabit terim ekle
    tasarim = sm.add_constant(Z[sutunlar], has_constant="add")
    # Modeli kur ve coz
    return sm.Logit(y.values, tasarim).fit(disp=0, maxiter=200, method="bfgs")


# Bir ozelligin p degeri
def p_degeri(sonuc, ozellik, gruplar):
    # Ozelligin sutunlari
    cols = gruplar[ozellik]
    # Tek sutunsa dogrudan al
    if len(cols) == 1:
        return float(sonuc.pvalues[cols[0]])
    # Birden cok sutunsa hepsini birlikte sina (Wald testi)
    kisit = " = 0, ".join(f"`{c}`" if " " in c else c for c in cols) + " = 0"
    try:
        return float(sonuc.wald_test(kisit, scalar=True).pvalue)
    # Yaziyla kurulan test olmazsa matrisle yap
    except Exception:
        R = np.zeros((len(cols), len(sonuc.params)))
        for i, c in enumerate(cols):
            R[i, list(sonuc.params.index).index(c)] = 1
        return float(sonuc.wald_test(R, scalar=True).pvalue)


# ILERIYE DOGRU: bos basla, her adimda en anlamli ozelligi ekle
def ileriye_dogru(Z, y, gruplar):
    # Secilenler, bekleyenler, adimlarin kaydi
    secilen, kalan, adimlar = [], list(gruplar), []
    # Bekleyen ozellik oldukca
    while kalan:
        # Her adayi ekleyip p degerine bak
        p = {o: p_degeri(logit_kur(Z, y, secilen + [o], gruplar), o, gruplar) for o in kalan}
        # p degeri en kucuk olan
        en_iyi = min(p, key=p.get)
        # Anlamli degilse dur
        if p[en_iyi] >= ALFA:
            adimlar.append({"Adim": len(adimlar) + 1, "Islem": "DUR",
                            "Ozellik": en_iyi, "p_degeri": p[en_iyi]})
            break
        # Ozelligi secilenlere tasi
        secilen.append(en_iyi); kalan.remove(en_iyi)
        # Adimi kaydet
        adimlar.append({"Adim": len(adimlar) + 1, "Islem": "Ekle",
                        "Ozellik": en_iyi, "p_degeri": p[en_iyi]})
    # Sonucu ver
    return secilen, pd.DataFrame(adimlar)


# GERIYE DOGRU: hepsiyle basla, her adimda en anlamsiz ozelligi cikar
def geriye_dogru(Z, y, gruplar):
    # Basta hepsi secili
    secilen, adimlar = list(gruplar), []
    # Ozellik kaldikca
    while secilen:
        # Modeli kur
        sonuc = logit_kur(Z, y, secilen, gruplar)
        # p degerleri
        p = {o: p_degeri(sonuc, o, gruplar) for o in secilen}
        # p degeri en buyuk olan
        en_kotu = max(p, key=p.get)
        # O bile anlamliysa dur
        if p[en_kotu] < ALFA:
            adimlar.append({"Adim": len(adimlar) + 1, "Islem": "DUR (hepsi anlamlı)",
                            "Ozellik": en_kotu, "p_degeri": p[en_kotu]})
            break
        # Ozelligi cikar
        secilen.remove(en_kotu)
        # Adimi kaydet
        adimlar.append({"Adim": len(adimlar) + 1, "Islem": "Çıkar",
                        "Ozellik": en_kotu, "p_degeri": p[en_kotu]})
    # Kalanlarin son p degerleri
    son_p = {o: p_degeri(logit_kur(Z, y, secilen, gruplar), o, gruplar) for o in secilen}
    return secilen, pd.DataFrame(adimlar), son_p


# RFECV: ozellikleri tek tek eleyip en iyi sayiyi bulur
def rfecv(Z, y, ad):
    # Her adimda 1 sutun ele, 5 katla puanla
    sec = RFECV(LogisticRegression(max_iter=5000, class_weight="balanced"),
                step=1, cv=StratifiedKFold(5, shuffle=True, random_state=RASTGELE),
                scoring="roc_auc", min_features_to_select=1).fit(Z, y)
    # Her sutun sayisinin ortalama puani
    skor = sec.cv_results_["mean_test_score"]
    # Puanlarin oynakligi
    std = sec.cv_results_["std_test_score"]
    n = np.arange(1, len(skor) + 1)
    # Sutun sayisina gore AUC grafigi
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(n, skor, "o-"); ax.fill_between(n, skor - std, skor + std, alpha=0.2)
    # Secilen sayiyi isaretle
    ax.axvline(sec.n_features_, ls="--", c="red", label=f"Seçilen: {sec.n_features_} sütun")
    ax.set_xlabel("Sütun sayısı (one-hot sonrası)"); ax.set_ylabel("5 kat CV AUC")
    ax.set_title(f"RFECV - {ad}"); ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(SEKIL / f"rfecv_{ad}.png", dpi=150); plt.close(fig)
    # Sutunlarin onem sirasi
    sira = pd.DataFrame({"Sutun": Z.columns, "RFE_sirasi": sec.ranking_}).sort_values("RFE_sirasi")
    # Secilen sutunlari ver
    return list(Z.columns[sec.support_]), sira


# egitim.py sonuclarindan en iyi modeli bulur
def en_iyi_model(ad):
    # 10-kat tablosunu oku
    kf = pd.read_csv(SONUC / f"{ad}_kfold.csv", index_col=0)
    # YSA'yi disarida birak (cok yavas)
    kf = kf.drop(index="Yapay Sinir Agi", errors="ignore")
    # AUC'si en yuksek model
    m_ad = kf["AUC"].idxmax()
    # Bu modelin ayarlari
    with open(SONUC / f"{ad}_ayarlar.json", encoding="utf-8") as f:
        ayar = json.load(f)[m_ad]
    # Yazi halindeki ayarlari gercek degere cevir
    ayar = {k: (None if v == "None" else (v if v in ("balanced", "scale", "uniform", "distance")
                                          else ast.literal_eval(v))) for k, v in ayar.items()}
    # Adi, modeli ve ayarlari ver
    return m_ad, MODELLER[m_ad][0], ayar


# ABLASYON: bir ozelligi cikarinca basari ne kadar dusuyor
def ablasyon(ad, X, y, sayisal, kategorik, ekstra=None):
    # En iyi model
    m_ad, model, ayar = en_iyi_model(ad)
    # 10 kat
    cv = StratifiedKFold(10, shuffle=True, random_state=RASTGELE)

    # Verilen ozelliklerle 10-kat AUC hesaplar
    def puan(s, k, X_=X):
        hat = hat_olustur(clone(model), s, k).set_params(**ayar)
        return cross_val_score(hat, X_[s + k], y, cv=cv, scoring="roc_auc")

    # Butun ozelliklerle puan
    tam = puan(sayisal, kategorik)
    # Karsilastirma satiri
    satirlar = [{"Durum": "Tüm özellikler", "AUC": tam.mean(), "AUC_std": tam.std(), "Fark": 0.0}]
    # Her ozelligi sirayla cikar
    for o in sayisal + kategorik:
        # O ozellik olmadan listeler
        s = [c for c in sayisal if c != o]; k = [c for c in kategorik if c != o]
        # Yeniden puanla
        p = puan(s, k)
        # Farki kaydet (eksi ise ozellik ise yariyordu)
        satirlar.append({"Durum": f"- {o}", "AUC": p.mean(), "AUC_std": p.std(),
                         "Fark": p.mean() - tam.mean()})
    # Ek bir ozellik verildiyse onu ekleyip dene
    if ekstra is not None:
        X2, sutun = ekstra
        p = puan(sayisal + [sutun], kategorik, X2)
        satirlar.append({"Durum": f"+ {sutun} (ek)", "AUC": p.mean(), "AUC_std": p.std(),
                         "Fark": p.mean() - tam.mean()})
    # Tabloyu kaydet
    tablo = pd.DataFrame(satirlar)
    tablo.round(4).to_csv(SONUC / f"ozsec_ablasyon_{ad}.csv", index=False, encoding="utf-8-sig")

    # Farka gore sirala
    t = tablo.iloc[1:].sort_values("Fark")
    fig, ax = plt.subplots(figsize=(7.5, 0.42 * len(t) + 1.2))
    # Kotulesme kirmizi, iyilesme yesil
    renk = ["tab:red" if f < 0 else "tab:green" for f in t["Fark"]]
    # Yatay cubuk grafik
    ax.barh(t["Durum"], t["Fark"], color=renk)
    ax.axvline(0, c="black", lw=0.8)
    ax.set_xlabel("AUC farkı (tüm özelliklere göre)  ←  kötüleşme | iyileşme  →")
    ax.set_title(f"Özellik ablasyonu - {ad} ({m_ad}, 10 kat CV)\nTüm özellikler AUC = {tam.mean():.3f}")
    ax.grid(alpha=0.3, axis="x")
    fig.tight_layout(); fig.savefig(SEKIL / f"ablasyon_{ad}.png", dpi=150); plt.close(fig)
    return m_ad, model, ayar, tablo


# Bir veri setinde butun yontemleri calistirir
def calistir(ad):
    print(f"\n{'=' * 70}\nÖZELLİK SEÇİMİ: {ad}\n{'=' * 70}")
    # Veriyi al
    X, y, sayisal, kategorik = VERI_SETLERI[ad]()
    # Ayni %80/%20 bolme
    X_egt, X_test, y_egt, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RASTGELE)
    # Sayiya cevir
    Z_egt, Z_test, gruplar = kodla(X_egt, X_test, sayisal, kategorik)


    # Ileriye dogru secim
    ileri, ileri_adim = ileriye_dogru(Z_egt, y_egt, gruplar)
    # Geriye dogru secim
    geri, geri_adim, geri_p = geriye_dogru(Z_egt, y_egt, gruplar)
    # Adimlari kaydet
    ileri_adim.round(5).to_csv(SONUC / f"ozsec_ileri_{ad}.csv", index=False, encoding="utf-8-sig")
    geri_adim.round(5).to_csv(SONUC / f"ozsec_geri_{ad}.csv", index=False, encoding="utf-8-sig")
    print(f"\n[1] İleriye doğru seçim (α={ALFA}):")
    print(ileri_adim.round(4).to_string(index=False))
    print(f"\n    Geriye doğru eleme (α={ALFA}):")
    print(geri_adim.round(4).to_string(index=False))
    print(f"    Kalanlar ve p-değerleri: " +
          ", ".join(f"{o} (p={p:.2g})" for o, p in sorted(geri_p.items(), key=lambda x: x[1])))

    # RFECV
    rfe_sutun, rfe_sira = rfecv(Z_egt, y_egt, ad)
    rfe_sira.to_csv(SONUC / f"ozsec_rfe_{ad}.csv", index=False, encoding="utf-8-sig")
    # Sutunlardan ozellik adlarina don
    rfe_oz = [o for o, cols in gruplar.items() if any(c in rfe_sutun for c in cols)]
    print(f"\n[2] RFECV: {len(rfe_sutun)}/{Z_egt.shape[1]} sütun -> özellikler: {rfe_oz}")

 
    # Derin uyku icin ek deneme: uyanma sayisi eklense ne olurdu
    ekstra = None
    if ad == "derin_uyku":
        from veri import VERI
        ham = pd.read_csv(VERI / "Sleep_Efficiency.csv")
        X2 = X.copy(); X2["Awakenings"] = ham["Awakenings"]
        ekstra = (X2, "Awakenings")
    # Ablasyon
    m_ad, model, ayar, abl = ablasyon(ad, X, y, sayisal, kategorik, ekstra)
    print(f"\n[3] Ablasyon ({m_ad}, 10 kat CV AUC):")
    print(abl.round(4).to_string(index=False))

  
    # Dort ozellik setini ayni modelle karsilastir
    adaylar = {"Tüm özellikler": sayisal + kategorik, "İleriye doğru": ileri,
               "Geriye doğru": geri, "RFECV": rfe_oz}
    # 10 kat
    cv = StratifiedKFold(10, shuffle=True, random_state=RASTGELE)
    kars = []
    # Her set icin
    for etiket, ozl in adaylar.items():
        # Setteki sutunlar
        s = [c for c in sayisal if c in ozl]; k = [c for c in kategorik if c in ozl]
        # Hatti kur
        hat = hat_olustur(clone(model), s, k).set_params(**ayar)
        # 10-kat AUC
        cv_auc = cross_val_score(hat, X[s + k], y, cv=cv, scoring="roc_auc")
        # Egitim verisiyle egit
        hat.fit(X_egt[s + k], y_egt)
        # Test AUC
        test_auc = roc_auc_score(y_test, hat.predict_proba(X_test[s + k])[:, 1])
        # Satiri ekle
        kars.append({"Set": etiket, "Ozellik_sayisi": len(ozl), "Test_AUC": test_auc,
                     "CV_AUC": cv_auc.mean(), "CV_AUC_std": cv_auc.std(),
                     "Ozellikler": ", ".join(ozl)})
    # Tabloya cevir, kaydet
    kars = pd.DataFrame(kars)
    kars.round(4).to_csv(SONUC / f"ozsec_karsilastirma_{ad}.csv", index=False, encoding="utf-8-sig")
    print(f"\n[Karşılaştırma] {m_ad}:")
    print(kars.drop(columns="Ozellikler").round(4).to_string(index=False))
    # Sonuclari sozluk olarak ver
    return {"model": m_ad, "ileri": ileri, "geri": geri, "rfecv": rfe_oz,
            "karsilastirma": kars.drop(columns="Ozellikler").round(4).to_dict("records")}


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    # Klasoru olustur
    SEKIL.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200)

    # Ad verildiyse yalnizca ablasyon yap
    if sys.argv[1:]:
        for ad in sys.argv[1:]:
            m_ad, _, _, tablo = ablasyon(ad, *VERI_SETLERI[ad]())
            print(f"\nAblasyon: {ad} ({m_ad}, 10 kat CV AUC)")
            print(tablo.round(4).to_string(index=False))
        sys.exit()

    # Verilmediyse iki veri setinde butun yontemler
    sonuclar = {ad: calistir(ad) for ad in ["derin_uyku", "ogrenci"]}
    # Secilen ozellikleri kaydet, veri.py bunu okur
    with open(SONUC / "secilen_ozellikler.json", "w", encoding="utf-8") as f:
        json.dump(sonuclar, f, ensure_ascii=False, indent=2)
    print("\nGrafikler: figures/ozellik_secimi/   Tablolar: sonuclar/ozsec_*.csv")
