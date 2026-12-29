# BU DOSYA: Yedi modeli egitir, iki yontemle sinar, sonuclari kaydeder ve
# arayuzde kullanilacak modeli dosyaya yazar. Calistirma: python backend/egitim.py
# Sonuclari json olarak yazmak icin
import json
# Komut satirinda verilen adlari okumak icin
import sys
# Sure olcmek icin
import time
# Uyarilari gizlemek icin
import warnings
# Dosya yollari
from pathlib import Path

# joblib: egitilmis modeli dosyaya kaydeder
import joblib
# Sayi dizileri
import numpy as np
# Tablolar
import pandas as pd
# clone: modelin ayni ayarli, egitilmemis kopyasini cikarir
from sklearn.base import clone
# F1 puani
from sklearn.metrics import f1_score
# Ayar arama, katlara bolme ve veri ayirma araclari
from sklearn.model_selection import (GridSearchCV, StratifiedKFold, cross_val_predict,
                                     train_test_split)

# Buradan sonrasi kendi dosyalarimiz: puanlama ve cizim
from degerlendirme import (karisiklik_izgarasi, mcnemar_tablosu, metrikler,
                           roc_cizimi)
# Modeller ve on isleme hatti
from modeller import MODELLER, RASTGELE, TOPLULUK_MODELLERI, hat_olustur
# Veri setleri
from veri import TEMEL_SETLER, VERI_SETLERI
# Yapay sinir agi
from ysa import YSA, kayip_grafigi

# Uyarilari gizle
warnings.filterwarnings("ignore")

# Projenin ana klasoru
PROJE = Path(__file__).resolve().parent.parent
# Tablolarin klasoru
SONUC = PROJE / "sonuclar"
# Resimlerin klasoru
SEKIL = PROJE / "figures"
# Kaydedilen modellerin klasoru
MODEL = PROJE / "models"

# Hold-out: verinin %20'si teste ayrilir
TEST_ORANI = 0.20
# Capraz dogrulamada kat sayisi
K_KAT = 10


# Grafiklerde gorunecek sinif adlari (once 0, sonra 1)
SINIF_ADLARI = {
    "derin_uyku": ["Yüksek", "Düşük"],
    "ogrenci": ["60 ve üstü", "60 altı"],
    "insomnia": ["Poor değil", "Poor"],
}
# Secilmis ozellikli surumler ayni adlari kullanir
SINIF_ADLARI["derin_uyku_secili"] = SINIF_ADLARI["derin_uyku"]
SINIF_ADLARI["ogrenci_secili"] = SINIF_ADLARI["ogrenci"]

# Arayuz icin model kaydedilecek veri setleri
KAYDEDILECEK = ["derin_uyku", "ogrenci"]

# YSA yavas egitildigi icin daha kucuk bir ayar listesi
YSA_IZGARA = {
    "model__gizli_katmanlar": [(16,), (32, 16)],
    "model__dropout": [0.4],
    "model__l2": [0.01],
    "model__ogrenme_orani": [0.001, 0.005],
}


# Alti klasik model + YSA
def tum_modeller():
    # Asil sozluk bozulmasin diye kopyasini al
    m = dict(MODELLER)
    # YSA'yi ekle
    m["Yapay Sinir Agi"] = (YSA(), YSA_IZGARA)
    return m


# Sonuclari CSV olarak kaydeder
def tablo_yaz(satirlar, yol):
    # Listeyi tabloya cevir
    df = pd.DataFrame(satirlar).set_index("Model")
    # Basa modelin turunu ekle
    df.insert(0, "Tur", ["Topluluk" if a in TOPLULUK_MODELLERI else "Siniflandirici"
                         for a in df.index])
    # utf-8-sig: Excel Turkce harfleri dogru gostersin
    df.round(4).to_csv(yol, encoding="utf-8-sig")  
    return df


# Bir veri seti icin butun deneyi yapar
def deney(ad):
    # Hangi veri setinde oldugumuzu yaz
    print(f"\n{'=' * 70}\nVERİ SETİ: {ad}\n{'=' * 70}")
    # Veriyi adiyla cagir
    X, y, sayisal, kategorik = VERI_SETLERI[ad]()
    # Sinif adlari
    siniflar = SINIF_ADLARI[ad]
    # Bu veri setinin resim klasoru
    sekil = SEKIL / ad
    # Klasorler yoksa olustur
    for k in (SONUC, sekil, MODEL):
        k.mkdir(parents=True, exist_ok=True)
    # Yedi modeli al
    modeller = tum_modeller()

    # 1. YONTEM, hold-out: %80 egitim, %20 test. stratify sinif oranini korur
    X_egt, X_test, y_egt, y_test = train_test_split(
        X, y, test_size=TEST_ORANI, stratify=y, random_state=RASTGELE)
    print(f"Hold-out: eğitim={len(X_egt)}  test={len(X_test)}  "
          f"(test pozitif={int(y_test.sum())})")

    # Ayar ararken egitim verisini kendi icinde 5'e bol
    ic_cv = StratifiedKFold(5, shuffle=True, random_state=RASTGELE)
    # Sonuclarin birikecegi bos kutular
    en_iyi_ayar, satirlar, olas, tahm, egitilmis = {}, [], {}, {}, {}

    # Her model icin
    for m_ad, (model, izgara) in modeller.items():
        # Sureyi baslat
        t0 = time.time()
        # Bu model YSA mi
        ysa_mi = isinstance(model, YSA)
        # Listedeki butun ayarlari dene, AUC'si en yuksek olani sec
        arama = GridSearchCV(
            hat_olustur(model, sayisal, kategorik), izgara,
            # YSA yavas oldugundan 3 kat, digerleri 5 kat
            cv=StratifiedKFold(3, shuffle=True, random_state=RASTGELE) if ysa_mi else ic_cv,
            scoring="roc_auc",
            # YSA tek islemde, digerleri butun cekirdeklerde calisir
            n_jobs=1 if ysa_mi else -1,  
        )
        # Yalnizca egitim verisiyle ogren
        arama.fit(X_egt, y_egt)
        # En iyi ayarlari sakla
        en_iyi_ayar[m_ad] = arama.best_params_
        # Egitilmis modeli sakla
        egitilmis[m_ad] = arama.best_estimator_

        # Hic gormedigi test verisinde olasilik al
        p = arama.predict_proba(X_test)[:, 1]
        # Olasiligi ve 0/1 tahminini sakla
        olas[m_ad], tahm[m_ad] = p, (p >= 0.5).astype(int)
        # Puanlari tabloya ekle
        satirlar.append({"Model": m_ad, **metrikler(y_test, p)})
        # Sonucu ve sureyi yaz
        print(f"  {m_ad:20s} AUC={satirlar[-1]['AUC']:.3f}  F1={satirlar[-1]['F1']:.3f}  "
              f"({time.time() - t0:.0f} sn)")

    # Hold-out tablosunu kaydet
    holdout = tablo_yaz(satirlar, SONUC / f"{ad}_holdout.csv")
    # AUC'si en yuksek model
    en_iyi = holdout["AUC"].idxmax()
    print(f"  -> En iyi model (hold-out AUC): {en_iyi}")

    # Karisiklik matrislerini ciz
    karisiklik_izgarasi({a: (y_test, t) for a, t in tahm.items()}, siniflar,
                        f"Karışıklık matrisleri - {ad} - dışarıda tutma (%80/%20)",
                        sekil / "karisiklik_holdout.png")
    # ROC egrilerini ciz
    roc_cizimi(olas, y_test, f"ROC - {ad} - dışarıda tutma", sekil / "roc_holdout.png")
    # YSA'nin kayip grafigini ciz
    kayip_grafigi(egitilmis["Yapay Sinir Agi"].named_steps["model"].gecmis_,
                  f"YSA eğitim ve kayıp grafiği - {ad}", sekil / "ysa_kayip.png")
    # En iyi modeli digerleriyle karsilastir
    mcnemar_tablosu(y_test, tahm, en_iyi).round(4).to_csv(
        SONUC / f"{ad}_mcnemar_holdout.csv", index=False, encoding="utf-8-sig")


    print(f"{K_KAT}-kat çapraz doğrulama...")
    # 2. YONTEM, 10-kat: veri 10 parcaya bolunur, her parca bir kez test olur
    dis_cv = StratifiedKFold(K_KAT, shuffle=True, random_state=RASTGELE)
    # Parcalari bir kez belirle ki butun modeller ayni parcalarla sinansin
    kat_listesi = list(dis_cv.split(X, y))
    # Sonuc kutulari
    kf_satirlar, kf_olas = [], {}

    # Her model icin
    for m_ad, (model, _) in modeller.items():
        t0 = time.time()
        # Hatti kur ve hold-out'ta bulunan en iyi ayarlari ver
        hat = hat_olustur(model, sayisal, kategorik).set_params(**en_iyi_ayar[m_ad])
        # Her kisinin test olasiligi buraya yazilacak
        birlesik = np.zeros(len(y))
        # Her katin puanlari
        kat_metrik = []
        # 10 kati sirayla dolas
        for egt_i, test_i in kat_listesi:
            # Modelin temiz kopyasini 9 parcayla egit
            h = clone(hat).fit(X.iloc[egt_i], y.iloc[egt_i])
            # Kalan parcada sina
            p = h.predict_proba(X.iloc[test_i])[:, 1]
            # Olasiliklari kisilerin kendi yerine yaz
            birlesik[test_i] = p
            # Bu katin puanlarini ekle
            kat_metrik.append(metrikler(y.iloc[test_i], p))
        # Birlesik olasiliklari sakla
        kf_olas[m_ad] = birlesik

        # 10 katin puanlari
        km = pd.DataFrame(kat_metrik)
        # Tablonun yeni satiri
        satir = {"Model": m_ad}
        # Her olcu icin
        for c in ["Dogruluk", "Duyarlilik", "Ozgulluk", "Kesinlik", "F1", "MCC", "AUC", "PR_AUC"]:
            # 10 katin ortalamasi
            satir[c] = km[c].mean()
            # 10 katin standart sapmasi (ne kadar oynadigi)
            satir[c + "_std"] = km[c].std()
        kf_satirlar.append(satir)
        print(f"  {m_ad:20s} AUC={satir['AUC']:.3f}±{satir['AUC_std']:.3f}  "
              f"F1={satir['F1']:.3f}±{satir['F1_std']:.3f}  ({time.time() - t0:.0f} sn)")

    # 10-kat tablosunu kaydet
    kfold = tablo_yaz(kf_satirlar, SONUC / f"{ad}_kfold.csv")
    # En iyi model
    kf_en_iyi = kfold["AUC"].idxmax()
    # Olasiliklari 0/1 tahminine cevir
    kf_tahm = {a: (p >= 0.5).astype(int) for a, p in kf_olas.items()}

    # 10-kat grafiklerini ciz
    karisiklik_izgarasi({a: (y, t) for a, t in kf_tahm.items()}, siniflar,
                        f"Karışıklık matrisleri - {ad} - {K_KAT}-kat çapraz doğrulama",
                        sekil / "karisiklik_kfold.png")
    roc_cizimi(kf_olas, y, f"ROC - {ad} - {K_KAT}-kat çapraz doğrulama",
               sekil / "roc_kfold.png")
    # 10-kat McNemar tablosu
    mcnemar_tablosu(y, kf_tahm, kf_en_iyi).round(4).to_csv(
        SONUC / f"{ad}_mcnemar_kfold.csv", index=False, encoding="utf-8-sig")

    # En iyi ayarlari kaydet, diger dosyalar bunu okur
    with open(SONUC / f"{ad}_ayarlar.json", "w", encoding="utf-8") as f:
        json.dump({a: {k: str(v) for k, v in d.items()} for a, d in en_iyi_ayar.items()},
                  f, ensure_ascii=False, indent=2)


    # Gerekliyse arayuz modelini hazirla
    if ad in KAYDEDILECEK:
        arayuz_modeli(ad, X, y, sayisal, kategorik, kfold, holdout, siniflar)

    # Iki tabloyu ver
    return holdout, kfold


# Arayuzun kullanacagi son modeli egitir ve kaydeder
def arayuz_modeli(ad, X, y, sayisal, kategorik, kfold, holdout, siniflar):
    # Ozellik secimi sonucu
    secim = SONUC / "secilen_ozellikler.json"
    # Ogrenci modelinde yalnizca secilen ozellikler sorulur, form kisa kalir
    if ad == "ogrenci" and secim.exists():
        with open(secim, encoding="utf-8") as f:
            sec = json.load(f)[ad]["geri"]
        sayisal = [c for c in sayisal if c in sec]
        kategorik = [c for c in kategorik if c in sec]
   
    # YSA disindaki en iyi model: aciklamasi (SHAP) hizli ve kesin hesaplaniyor
    m_ad = kfold.drop(index="Yapay Sinir Agi", errors="ignore")["AUC"].idxmax()
    # Modeli ve ayar listesini al
    model, izgara = MODELLER[m_ad]
    # 5 kat
    cv = StratifiedKFold(5, shuffle=True, random_state=RASTGELE)
    # Bu kez verinin tamamiyla en iyi ayari bul
    arama = GridSearchCV(hat_olustur(model, sayisal, kategorik), izgara, cv=cv,
                         scoring="roc_auc", n_jobs=-1).fit(X[sayisal + kategorik], y)
    # En iyi ayarla egitilmis hat
    hat = arama.best_estimator_

    # Her kisi icin, o kisiyi gormemis modelin olasiligini al (OOF)
    oof = cross_val_predict(clone(hat), X[sayisal + kategorik], y, method="predict_proba",
                            cv=StratifiedKFold(K_KAT, shuffle=True, random_state=RASTGELE))[:, 1]
    # 0,10'dan 0,90'a kadar denenecek uyari sinirlari
    esikler = np.round(np.arange(0.10, 0.91, 0.01), 2)
    # Her sinir icin F1
    f1 = [f1_score(y, oof >= e) for e in esikler]
    # F1'i en yuksek yapan siniri sec
    esik = float(esikler[int(np.argmax(f1))])
    # Hem 0,5 hem secilen sinir icin puanlar
    m05, mes = metrikler(y, oof, 0.5), metrikler(y, oof, esik)

    # Modeli dosyaya kaydet
    joblib.dump(hat, MODEL / f"{ad}.joblib")
    # Her ozelligin gorulen araligi
    aralik = {}
    # Sayisal sutunlar
    for c in sayisal:
        # Bosluklari at
        s = X[c].dropna()
        # En kucuk, en buyuk ve ortanca deger
        aralik[c] = {"min": float(s.min()), "max": float(s.max()), "medyan": float(s.median())}
    # Kategorik sutunlar
    for c in kategorik:
        # Secenekler ve en sik gorulen deger
        aralik[c] = {"secenekler": sorted(X[c].dropna().astype(str).unique().tolist()),
                     "en_sik": str(X[c].mode().iloc[0])}
    # API'nin ihtiyac duydugu bilgiler
    bilgi = {
        "veri_seti": ad, "model": m_ad,
        "ayarlar": {k: str(v) for k, v in arama.best_params_.items()},
        "sayisal": sayisal, "kategorik": kategorik, "siniflar": siniflar,
        "esik": esik, "aralik": aralik, "satir_sayisi": int(len(y)),
        "oof_esik_0.5": {k: round(v, 4) for k, v in m05.items()},
        "oof_secilen_esik": {k: round(v, 4) for k, v in mes.items()},
        "kfold_tum_ozellikler": kfold.loc[m_ad].drop("Tur").round(4).to_dict(),
    }
    # Bilgileri json olarak kaydet
    with open(MODEL / f"{ad}_bilgi.json", "w", encoding="utf-8") as f:
        json.dump(bilgi, f, ensure_ascii=False, indent=2)
    # Ozet yaz
    print(f"  -> Arayüz modeli: {m_ad}, {len(sayisal + kategorik)} özellik, eşik={esik:.2f}")
    print(f"     OOF eşik 0.50: F1={m05['F1']:.3f} Duyarlılık={m05['Duyarlilik']:.3f} MCC={m05['MCC']:.3f}")
    print(f"     OOF eşik {esik:.2f}: F1={mes['F1']:.3f} Duyarlılık={mes['Duyarlilik']:.3f} MCC={mes['MCC']:.3f}")
    print(f"     Kaydedildi: models/{ad}.joblib")


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    # Ad verildiyse yalnizca onlar, verilmediyse uc temel veri seti
    secilen = sys.argv[1:] or list(TEMEL_SETLER)
    # Sureyi baslat
    baslangic = time.time()
    # Her veri seti icin deneyi yap
    for ad in secilen:
        deney(ad)
    # Toplam sureyi yaz
    print(f"\nToplam süre: {(time.time() - baslangic) / 60:.1f} dakika")
