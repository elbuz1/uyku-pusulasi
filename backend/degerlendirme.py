# BU DOSYA: Modelleri puanlar, karisiklik matrisi ve ROC cizer, McNemar testini yapar.
# matplotlib: grafik cizmek icin
import matplotlib
# Pencere acmadan dosyaya ciz
matplotlib.use("Agg")
import matplotlib.pyplot as plt
# Sayi dizileri
import numpy as np
# Tablolar
import pandas as pd
# Hazir basari olculeri
from sklearn.metrics import (ConfusionMatrixDisplay, average_precision_score,
                             confusion_matrix, matthews_corrcoef, roc_auc_score,
                             roc_curve)
# statsmodels: istatistik testleri kutuphanesi, McNemar testi buradan
from statsmodels.stats.contingency_tables import mcnemar


# Bir modelin butun basari puanlarini hesaplar
def metrikler(y_gercek, y_olasilik, esik=0.5):
 
    # Gercek sonuclari diziye cevir
    y_gercek = np.asarray(y_gercek)
    # Olasilik esigi geciyorsa 1, gecmiyorsa 0 de
    y_tahmin = (np.asarray(y_olasilik) >= esik).astype(int)
    # TN, FP, FN, TP: dogru ve yanlis tahminlerin dort turu
    tn, fp, fn, tp = confusion_matrix(y_gercek, y_tahmin, labels=[0, 1]).ravel()

    # Sifira bolme hatasini onleyen kucuk fonksiyon
    def bol(a, b):
        return a / b if b else 0.0

    # Duyarlilik: gercekte 1 olanlarin kacini bulduk
    duyarlilik = bol(tp, tp + fn) 
    # Ozgulluk: gercekte 0 olanlarin kacini bulduk
    ozgulluk = bol(tn, tn + fp)     
    # Kesinlik: 1 dediklerimizin kaci gercekten 1
    kesinlik = bol(tp, tp + fp)     
    # Hepsini sozluk olarak ver
    return {
        # Dogruluk: butun tahminlerin kaci dogru
        "Dogruluk": float(bol(tp + tn, tp + tn + fp + fn)),
        "Duyarlilik": float(duyarlilik),
        "Ozgulluk": float(ozgulluk),
        "Kesinlik": float(kesinlik),
        # F1: kesinlik ve duyarliligin dengeli ortalamasi
        "F1": float(bol(2 * kesinlik * duyarlilik, kesinlik + duyarlilik)),
        # MCC: dort hucreyi de hesaba katar, dengesiz veride guvenilirdir
        "MCC": float(matthews_corrcoef(y_gercek, y_tahmin)),
        # AUC: iki sinifi ayirma gucu (0,5 rastgele, 1 kusursuz)
        "AUC": float(roc_auc_score(y_gercek, y_olasilik)),
        # Kesinlik-duyarlilik egrisinin altindaki alan
        "PR_AUC": float(average_precision_score(y_gercek, y_olasilik)),
        # Ham sayilar
        "TP": int(tp), "TN": int(tn), "FP": int(fp), "FN": int(fn),
    }


# Tek model icin karisiklik matrisi cizer
def karisiklik_cizimi(y_gercek, y_tahmin, sinif_adlari, baslik, dosya_yolu):
    # Bos resim ve cizim alani
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    # Matrisi hazir aracla ciz
    ConfusionMatrixDisplay.from_predictions(
        y_gercek, y_tahmin, labels=[0, 1], display_labels=sinif_adlari,
        cmap="Blues", colorbar=False, ax=ax)
    # Eksen adlari
    ax.set_xlabel("Tahmin"); ax.set_ylabel("Gerçek")
    # Baslik
    ax.set_title(baslik, fontsize=10)
    fig.tight_layout()
    # Kaydet
    fig.savefig(dosya_yolu, dpi=150)
    # Bellegi bosalt
    plt.close(fig)


# Butun modellerin matrislerini tek resimde gosterir
def karisiklik_izgarasi(sonuclar, sinif_adlari, baslik, dosya_yolu):
    # Kac model var
    n = len(sonuclar)
    # Yan yana 4 grafik
    sutun = 4
    # Gereken satir sayisi (yukari yuvarlanir)
    satir = int(np.ceil(n / sutun))
    # Izgara biciminde alanlar
    fig, eksenler = plt.subplots(satir, sutun, figsize=(3.4 * sutun, 3.2 * satir))
    # Alanlari tek listeye cevir
    eksenler = np.atleast_1d(eksenler).ravel()
    # Her modeli bir alana eslestir
    for ax, (ad, (yg, yt)) in zip(eksenler, sonuclar.items()):
        # O modelin matrisini ciz
        ConfusionMatrixDisplay.from_predictions(
            yg, yt, labels=[0, 1], display_labels=sinif_adlari,
            cmap="Blues", colorbar=False, ax=ax)
        ax.set_title(ad, fontsize=10); ax.set_xlabel("Tahmin"); ax.set_ylabel("Gerçek")
    # Bos kalan alanlari gizle
    for ax in eksenler[n:]:
        ax.axis("off")
    # Genel baslik, kaydet, kapat
    fig.suptitle(baslik)
    fig.tight_layout()
    fig.savefig(dosya_yolu, dpi=150)
    plt.close(fig)

# Butun modellerin ROC egrilerini ayni grafige cizer
def roc_cizimi(olasiliklar, y_gercek, baslik, dosya_yolu):
    # Cizim alani
    fig, ax = plt.subplots(figsize=(6, 5.5))
    # Her model icin
    for ad, p in olasiliklar.items():
        # Farkli esiklerdeki yanlis ve dogru pozitif oranlari
        fpr, tpr, _ = roc_curve(y_gercek, p)
        # Egriyi ciz, yanina AUC yaz
        ax.plot(fpr, tpr, label=f"{ad} (AUC={roc_auc_score(y_gercek, p):.3f})")
    # Kesik cizgi: yazi tura atan modelin cizgisi
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="Rastgele (AUC=0.500)")
    # Eksen adlari
    ax.set_xlabel("Yanlış pozitif oranı (1 - özgüllük)")
    ax.set_ylabel("Doğru pozitif oranı (duyarlılık)")
    ax.set_title(baslik)
    # Aciklama kutusu
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    # Kaydet
    fig.savefig(dosya_yolu, dpi=150)
    plt.close(fig)

# Iki model arasindaki fark anlamli mi, rastlanti mi?
def mcnemar_testi(y_gercek, tahmin_a, tahmin_b):
    # Gercek sonuclar
    y = np.asarray(y_gercek)
    # A modelinin dogru bildikleri
    a_dogru = np.asarray(tahmin_a) == y
    # B modelinin dogru bildikleri
    b_dogru = np.asarray(tahmin_b) == y
    # 2x2 tablo: ikisi de dogru, yalniz A, yalniz B, ikisi de yanlis
    tablo = [[int(np.sum(a_dogru & b_dogru)), int(np.sum(a_dogru & ~b_dogru))],
             [int(np.sum(~a_dogru & b_dogru)), int(np.sum(~a_dogru & ~b_dogru))]]
    # Testte yalnizca modellerin ayristigi kisiler onemlidir
    b, c = tablo[0][1], tablo[1][0]
    # Bu kisiler 25'ten azsa kesin hesap kullan
    kesin = (b + c) < 25
    # Testi yap
    sonuc = mcnemar(tablo, exact=kesin, correction=True)
    # Sonucu ver. p degeri 0,05'ten kucukse fark anlamli sayilir
    return {"b (A dogru, B yanlis)": b, "c (A yanlis, B dogru)": c,
            "istatistik": float(sonuc.statistic), "p_degeri": float(sonuc.pvalue),
            "yontem": "kesin (binom)" if kesin else "ki-kare"}


# En iyi modeli diger hepsiyle karsilastirir
def mcnemar_tablosu(y_gercek, tahminler, en_iyi, alfa=0.05):
    # Tablonun satirlari burada birikecek
    satirlar = []
    # Her model icin
    for ad, t in tahminler.items():
        # Modeli kendisiyle karsilastirma
        if ad == en_iyi:
            continue
        # Testi yap
        r = mcnemar_testi(y_gercek, tahminler[en_iyi], t)
        # Karsilastirma adini ve yorumu ekle
        r = {"Karsilastirma": f"{en_iyi} vs {ad}", **r,
             "Sonuc": "Fark anlamlı (H0 red)" if r["p_degeri"] < alfa
                      else "Fark anlamlı değil (H0 reddedilemez)"}
        # Satiri listeye ekle
        satirlar.append(r)
    # Listeyi tabloya cevir
    return pd.DataFrame(satirlar)


# Dosya dogrudan calistirilirsa iki modelle deneme yapar
if __name__ == "__main__":
    from pathlib import Path
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    # Kendi dosyalarimiz
    from veri import derin_uyku_verisi
    from modeller import hat_olustur

    # Veriyi al ve bol
    X, y, s, k = derin_uyku_verisi()
    Xe, Xt, ye, yt = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    # Olasiliklar ve tahminler icin bos sozlukler
    olas, tahm = {}, {}
    # Iki modeli sirayla dene
    for ad, m in [("Lojistik Regresyon", LogisticRegression(max_iter=5000)),
                  ("Random Forest", RandomForestClassifier(300, random_state=42))]:
        # Egit ve test olasiliklarini al
        p = hat_olustur(m, s, k).fit(Xe, ye).predict_proba(Xt)[:, 1]
        # Olasiligi ve 0/1 tahminini sakla
        olas[ad], tahm[ad] = p, (p >= 0.5).astype(int)
        # Puanlari yaz
        print(ad, {a: round(v, 3) if isinstance(v, float) else v
                   for a, v in metrikler(yt, p).items()})

    # Resim klasoru
    klasor = Path(__file__).resolve().parent.parent / "figures"
    klasor.mkdir(exist_ok=True)
    # Grafikleri ciz
    roc_cizimi(olas, yt, "ROC - deneme", klasor / "roc_deneme.png")
    karisiklik_izgarasi({a: (yt, t) for a, t in tahm.items()}, ["Yüksek", "Düşük"],
                        "Karışıklık matrisleri - deneme", klasor / "km_deneme.png")
    # McNemar tablosunu yaz
    print(mcnemar_tablosu(yt, tahm, "Random Forest").to_string(index=False))
