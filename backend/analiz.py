# BU DOSYA: Veriyi tanimak icin uc analiz yapar: korelasyon, kumeleme, birliktelik kurallari.
# Uyarilari gizlemek icin
import warnings
# Dosya yollari
from pathlib import Path

# Grafik cizimi
import matplotlib
# Pencere acmadan dosyaya ciz
matplotlib.use("Agg")
import matplotlib.pyplot as plt
# Sayi dizileri
import numpy as np
# Tablolar
import pandas as pd
# mlxtend: birlikte gorulen aliskanliklari bulan Apriori yontemi
from mlxtend.frequent_patterns import apriori, association_rules
# scipy: hiyerarsik kumeleme ve agac grafigi
from scipy.cluster.hierarchy import dendrogram, linkage
# KMeans kumeleme
from sklearn.cluster import KMeans
# Eksik deger doldurma
from sklearn.impute import SimpleImputer
# Kumelerin ne kadar iyi ayrildigini olcer
from sklearn.metrics import silhouette_score
# Olcekleme
from sklearn.preprocessing import StandardScaler
# VIF: bir ozelligin digerleriyle ne kadar ayni bilgiyi tasidigi
from statsmodels.stats.outliers_influence import variance_inflation_factor

# Kendi veri.py dosyamizdan
from veri import DERIN_UYKU_ESIK, VERI, derin_uyku_verisi, ogrenci_verisi, saat_donustur

# Uyarilari gizle
warnings.filterwarnings("ignore")

# Klasor yollari
PROJE = Path(__file__).resolve().parent.parent
SEKIL = PROJE / "figures" / "analiz"
SONUC = PROJE / "sonuclar"
# Rastgelelik tohumu
RASTGELE = 42

# Ingilizce sutun adlarinin Turkcesi, grafiklerde kullanilir
TR = {
    "Age": "Yaş", "Sleep duration": "Uyku süresi", "Yatis saati": "Yatış saati",
    "Caffeine consumption": "Kafein", "Alcohol consumption": "Alkol",
    "Exercise frequency": "Egzersiz", "Awakenings": "Uyanma sayısı",
    "Sleep efficiency": "Uyku verimliliği", "REM sleep percentage": "REM %",
    "Light sleep percentage": "Hafif uyku %", "Deep sleep percentage": "Derin uyku %",
    "Erkek": "Erkek", "Sigara": "Sigara",
}


# Korelasyon tablosunu renkli kareler olarak cizer
def isi_haritasi(df, baslik, dosya, boyut=(9, 7.5)):
    # Her sutun cifti icin korelasyon (-1 ile +1 arasi)
    kor = df.corr()
    # Cizim alani
    fig, ax = plt.subplots(figsize=boyut)
    # Kirmizi: birlikte artar, mavi: biri artarken digeri azalir
    im = ax.imshow(kor, cmap="RdBu_r", vmin=-1, vmax=1)
    # Yatay eksendeki adlar
    ax.set_xticks(range(len(kor))); ax.set_xticklabels(kor.columns, rotation=45, ha="right")
    # Dikey eksendeki adlar
    ax.set_yticks(range(len(kor))); ax.set_yticklabels(kor.columns)
    # Butun kareleri dolas
    for i in range(len(kor)):
        for j in range(len(kor)):
            # Karenin degeri
            v = kor.iloc[i, j]
            # Degeri karenin icine yaz, koyu karede beyaz yazi kullan
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7.5,
                    color="white" if abs(v) > 0.6 else "black")
    # Renk cubugu
    fig.colorbar(im, ax=ax, fraction=0.046, label="Pearson r")
    ax.set_title(baslik)
    # Kaydet ve kapat
    fig.tight_layout(); fig.savefig(dosya, dpi=150); plt.close(fig)
    # Tabloyu da ver
    return kor


# Birbirinin aynisi gibi davranan ozellik var mi bakar
def coklu_baglanti(X, ad):
    # Korelasyonlarin mutlak degeri
    kor = X.corr().abs()
    # 0,85'ten yuksek iliskili ciftler
    ciftler = [(a, b, round(kor.loc[a, b], 3)) for i, a in enumerate(kor.columns)
               for b in kor.columns[i + 1:] if kor.loc[a, b] > 0.85]
    # Olcekle
    Xs = StandardScaler().fit_transform(X)
    # Her ozellik icin VIF hesapla
    vif = pd.DataFrame({"Ozellik": X.columns,
                        "VIF": [variance_inflation_factor(Xs, i) for i in range(X.shape[1])]})
    vif["VIF"] = vif["VIF"].round(2)
    # Kaydet
    vif.to_csv(SONUC / f"analiz_vif_{ad}.csv", index=False, encoding="utf-8-sig")
    return ciftler, vif


# 1. analiz: korelasyon
def korelasyon():
    print("\n[1] KORELASYON ANALİZİ")
 
    # Ham veriyi oku
    ham = pd.read_csv(VERI / "Sleep_Efficiency.csv")
    # Yatis saatini sayiya cevir
    ham["Yatis saati"] = saat_donustur(ham["Bedtime"])
    # Yazi sutunlarini 0/1 yap ki korelasyon hesaplanabilsin
    ham["Erkek"] = (ham["Gender"] == "Male").astype(int)
    ham["Sigara"] = (ham["Smoking status"] == "Yes").astype(int)
    # Bakilacak sutunlar
    sutunlar = ["Deep sleep percentage", "REM sleep percentage", "Light sleep percentage",
                "Sleep efficiency", "Awakenings", "Age", "Erkek", "Sleep duration",
                "Yatis saati", "Caffeine consumption", "Alcohol consumption", "Sigara",
                "Exercise frequency"]
    # Isi haritasini ciz
    kor = isi_haritasi(ham[sutunlar].rename(columns=TR),
                       "Korelasyon matrisi - Sleep Efficiency (tüm sayısal sütunlar)",
                       SEKIL / "korelasyon_derin_uyku.png", (10, 8.5))
    # Derin uyku ile iliskileri buyukten kucuge sirala
    hedef = kor["Derin uyku %"].drop("Derin uyku %").sort_values(key=abs, ascending=False)
    print("  Derin uyku % ile korelasyon (mutlak değere göre):")
    # Hepsini yaz
    for k, v in hedef.items():
        print(f"    {k:18s} {v:+.2f}")

    # Modele giren verinin coklu baglanti kontrolu
    X, _, s, k = derin_uyku_verisi()
    # Kategorileri 0/1 yap
    Xn = X[s].copy(); Xn["Erkek"] = (X["Gender"] == "Male").astype(int)
    Xn["Sigara"] = (X["Smoking status"] == "Yes").astype(int)
    # Eksikleri doldur
    Xn = pd.DataFrame(SimpleImputer(strategy="median").fit_transform(Xn), columns=Xn.columns)
    # VIF ve yuksek iliskili ciftleri bul
    ciftler, vif = coklu_baglanti(Xn, "derin_uyku")
    print(f"  Çoklu bağlantı (|r|>0.85) çifti: {ciftler or 'yok'};  en yüksek VIF = {vif.VIF.max()}")

    
    # Ayni islemler ogrenci verisi icin
    Xo, yo, so, _ = ogrenci_verisi()
    od = pd.read_csv(VERI / "student_habits_performance.csv")
    # Ogrenci sutunlarinin Turkcesi
    tr_o = {"exam_score": "Sınav notu", "study_hours_per_day": "Çalışma saati",
            "mental_health_rating": "Ruh sağlığı", "exercise_frequency": "Egzersiz",
            "sleep_hours": "Uyku saati", "attendance_percentage": "Devam %",
            "social_media_hours": "Sosyal medya", "netflix_hours": "Dizi/film", "age": "Yaş"}
    isi_haritasi(od[list(tr_o)].rename(columns=tr_o),
                 "Korelasyon matrisi - Student Habits", SEKIL / "korelasyon_ogrenci.png")
    ciftler_o, vif_o = coklu_baglanti(Xo[so], "ogrenci")
    print(f"  Öğrenci: çoklu bağlantı çifti: {ciftler_o or 'yok'};  en yüksek VIF = {vif_o.VIF.max()}")


# Kumelemede kullanilan aliskanliklar
KUME_OZELLIK = ["Age", "Sleep duration", "Yatis saati", "Caffeine consumption",
                "Alcohol consumption", "Exercise frequency", "Sigara"]

# 2. analiz: benzer kisileri gruplar
def kumeleme():
    print("\n[2] KÜMELEME (yalnızca alışkanlıklar; derin uyku bilgisi kullanılmadı)")
    # Veriyi al
    X, y, _, _ = derin_uyku_verisi()
    # Sigarayi 0/1 yap
    D = X.copy(); D["Sigara"] = (D["Smoking status"] == "Yes").astype(int)
    # Eksikleri doldur
    D = pd.DataFrame(SimpleImputer(strategy="median").fit_transform(D[KUME_OZELLIK]),
                     columns=KUME_OZELLIK)
    # Olcekle: kafein (mg) buyuk sayi diye baskin olmasin
    Z = StandardScaler().fit_transform(D)  
  
    # Denenecek kume sayilari: 2'den 10'a
    ks = range(2, 11)
    # Hata ve siluet puanlari
    sse, sil = [], []
    # Her kume sayisi icin
    for kk in ks:
        # Kumele; 20 farkli baslangictan en iyisini al
        km = KMeans(kk, n_init=20, random_state=RASTGELE).fit(Z)
        # Kisilerin kume merkezine uzakligi (kucuk iyi)
        sse.append(km.inertia_)
        # Kumelerin ayrismasi (buyuk iyi)
        sil.append(silhouette_score(Z, km.labels_))
    # Iki grafik: dirsek ve siluet
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    a1.plot(ks, sse, "o-"); a1.set_xlabel("Küme sayısı (k)"); a1.set_ylabel("SSE")
    a1.set_title("Dirsek yöntemi"); a1.grid(alpha=0.3)
    a2.plot(ks, sil, "o-", color="tab:orange"); a2.set_xlabel("Küme sayısı (k)")
    a2.set_ylabel("Siluet skoru"); a2.set_title("Siluet skoru (yüksek = iyi ayrışma)")
    a2.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(SEKIL / "kmeans_dirsek.png", dpi=150); plt.close(fig)

   
    # Yorumlanabilir olsun diye 3-6 arasi adaylar
    aday = [kk for kk in ks if 3 <= kk <= 6]
    # Adaylarin siluet puanlari
    sil_aday = [round(sil[list(ks).index(kk)], 3) for kk in aday]
    # En yuksek puanli kume sayisi
    k_secilen = aday[int(np.argmax(sil_aday))]
    print("  Siluet skorları: " + ", ".join(f"k={kk}:{s:.3f}" for kk, s in zip(ks, sil)))
    print(f"  Seçilen k = {k_secilen} (3-6 aralığında en yüksek siluet)")

   
    # Secilen sayiyla son kumeleme
    km = KMeans(k_secilen, n_init=20, random_state=RASTGELE).fit(Z)
    # Her kisiye kume numarasini ve derin uyku durumunu ekle
    P = D.copy(); P["Kume"] = km.labels_; P["Derin uyku dusuk"] = y.values
    # Her kumenin ortalama aliskanliklari
    profil = P.groupby("Kume").agg(["mean"]).round(2)
    # Sutun adlarini sadelestir
    profil.columns = [c[0] for c in profil.columns]
    # Kumedeki kisi sayisini basa ekle
    profil.insert(0, "Kisi sayisi", P.groupby("Kume").size())
    # Turkce adlar
    profil = profil.rename(columns={**TR, "Derin uyku dusuk": "Derin uyku düşük oranı"})
    # Kaydet
    profil.to_csv(SONUC / "analiz_kume_profilleri.csv", encoding="utf-8-sig")
    print(profil.to_string())

   
    # Hiyerarsik kumeleme: en benzerleri adim adim birlestir
    L = linkage(Z, method="ward")
    fig, ax = plt.subplots(figsize=(11, 4.5))
    # Birlesmeleri agac olarak ciz
    dendrogram(L, truncate_mode="lastp", p=30, ax=ax, color_threshold=L[-k_secilen + 1, 2])
    ax.set_title(f"Hiyerarşik kümeleme dendrogramı (Ward, son 30 birleşme; renk eşiği k={k_secilen})")
    ax.set_xlabel("Küme (parantez içi: kişi sayısı)"); ax.set_ylabel("Uzaklık")
    fig.tight_layout(); fig.savefig(SEKIL / "dendrogram.png", dpi=150); plt.close(fig)


# Sayilari "Kafein: yok" gibi evet/hayir maddelerine cevirir (Apriori bunu ister)
def ogelere_cevir():
    # Veriyi al
    X, y, _, _ = derin_uyku_verisi()
    d = X.copy()
    # Bos alkol ve kafeini 0 say
    d["Alcohol consumption"] = d["Alcohol consumption"].fillna(0)
    d["Caffeine consumption"] = d["Caffeine consumption"].fillna(0)
    # Bos egzersizi ortanca ile doldur
    d["Exercise frequency"] = d["Exercise frequency"].fillna(d["Exercise frequency"].median())
    # Her sutun bir madde: kisi bu kosula uyuyor mu
    sepet = pd.DataFrame({
        "Alkol: var": d["Alcohol consumption"] > 0,
        "Alkol: yok": d["Alcohol consumption"] == 0,
        "Kafein: 50mg+": d["Caffeine consumption"] >= 50,
        "Kafein: yok": d["Caffeine consumption"] == 0,
        "Sigara: evet": d["Smoking status"] == "Yes",
        "Sigara: hayır": d["Smoking status"] == "No",
        "Egzersiz: haftada 0-1": d["Exercise frequency"] <= 1,
        "Egzersiz: haftada 3+": d["Exercise frequency"] >= 3,
        "Uyku: 7 saatten az": d["Sleep duration"] < 7,
        "Uyku: 8 saat+": d["Sleep duration"] >= 8,
        # 25 = 01:00
        "Yatış: gece 01:00 sonrası": d["Yatis saati"] >= 25,
        "Yatış: 23:00 öncesi": d["Yatis saati"] < 23,
        "Yaş: 30 altı": d["Age"] < 30,
        "Yaş: 50+": d["Age"] >= 50,
        f"Derin uyku: düşük (<%{DERIN_UYKU_ESIK})": y == 1,
        "Derin uyku: yüksek": y == 0,
    })
    # Dogru/Yanlis turune cevir
    return sepet.astype(bool)


# 3. analiz: "su aliskanliklar varsa derin uyku dusuk" gibi kurallar bulur
def birliktelik():
    print("\n[3] BİRLİKTELİK KURALLARI (Apriori)")
    # Evet/hayir tablosu
    sepet = ogelere_cevir()
    # Kisilerin en az %5'inde birlikte gorulen madde gruplari
    sik = apriori(sepet, min_support=0.05, use_colnames=True, max_len=4)
    # Guveni en az %50 olan kurallar
    kurallar = association_rules(sik, metric="confidence", min_threshold=0.5)
    print(f"  Sık öğe kümesi: {len(sik)},  kural (güven ≥ 0.5): {len(kurallar)}")

    # Madde grubunu yaziya cevirir
    def yaz(on):
        return ", ".join(sorted(on))

    # Ilgilendigimiz iki sonuc ve dosya adlari
    sonuc_ad = {"Derin uyku: düşük (<%45)": "dusuk", "Derin uyku: yüksek": "yuksek"}
    # Her sonuc icin
    for sonuc, kisa in sonuc_ad.items():
        # Yalnizca bu sonuca goturen kurallar
        r = kurallar[kurallar["consequents"] == frozenset([sonuc])].copy()
        # Lift 1'den buyukse iliski rastlantidan gucludur
        r = r[r["lift"] > 1].sort_values(["lift", "confidence"], ascending=False)
        # Okunur tablo
        tablo = pd.DataFrame({
            "Kural (EĞER ...)": r["antecedents"].map(yaz),
            "SONUÇ": sonuc,
            "Destek": r["support"].round(3),
            "Güven": r["confidence"].round(3),
            "Lift": r["lift"].round(2),
        })
        # Kaydet ve ilk 8 kurali yaz
        tablo.to_csv(SONUC / f"analiz_kurallar_{kisa}.csv", index=False, encoding="utf-8-sig")
        print(f"\n  En güçlü 8 kural  ->  {sonuc}   (toplam {len(tablo)})")
        print(tablo.head(8).to_string(index=False))

    # Grafik icin "derin uyku dusuk" kurallari
    r = kurallar[kurallar["consequents"] == frozenset(["Derin uyku: düşük (<%45)"])]
    fig, ax = plt.subplots(figsize=(6.5, 5))
    # Her nokta bir kural, rengi lift degeri
    sc = ax.scatter(r["support"], r["confidence"], c=r["lift"], cmap="viridis", s=40)
    fig.colorbar(sc, label="Lift")
    # Genel orani gosteren cizgi
    ax.axhline(sepet["Derin uyku: düşük (<%45)"].mean(), ls="--", c="gray",
               label="Taban oran (lift = 1)")
    ax.set_xlabel("Destek"); ax.set_ylabel("Güven")
    ax.set_title("'Derin uyku düşük' sonuçlu kurallar"); ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(SEKIL / "kurallar_dusuk.png", dpi=150); plt.close(fig)


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    # Klasorleri olustur
    SEKIL.mkdir(parents=True, exist_ok=True)
    SONUC.mkdir(parents=True, exist_ok=True)
    # Ekranda genis tablo goster
    pd.set_option("display.width", 200)
    # Uc analizi sirayla yap
    korelasyon()
    kumeleme()
    birliktelik()
    print("\nGrafikler: figures/analiz/   Tablolar: sonuclar/analiz_*.csv")
