# BU DOSYA: Modelin neden o karari verdigini SHAP ve LIME ile aciklar.
# Yazi halindeki ayarlari degere cevirmek icin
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
# SHAP: her ozelligin tahmine katkisini hesaplar
import shap
# LIME: tek bir kisinin tahminini basit bir modelle aciklar
from lime.lime_tabular import LimeTabularExplainer
# Temiz kopya
from sklearn.base import clone
# Sinif bazli basari raporu ve karisiklik matrisi
from sklearn.metrics import classification_report, confusion_matrix
# Veriyi bolme
from sklearn.model_selection import train_test_split

# Kendi dosyalarimiz
from modeller import MODELLER, RASTGELE, hat_olustur
from veri import VERI_SETLERI

# Uyarilari gizle
warnings.filterwarnings("ignore")

# Klasorler
PROJE = Path(__file__).resolve().parent.parent
SONUC = PROJE / "sonuclar"

# Sinif adlari (once 0, sonra 1)
SINIF = {"derin_uyku": ["Yüksek", "Düşük"], "ogrenci": ["60 ve üstü", "60 altı"]}
# Diger surumler ayni adlari kullanir
SINIF["derin_uyku_secili"] = SINIF["derin_uyku"]
SINIF["ogrenci_secili"] = SINIF["ogrenci"]
SINIF["ogrenci_tum"] = SINIF["ogrenci"]
# Sutun adlarinin Turkcesi
TR = {
    "Age": "Yaş", "Sleep duration": "Uyku süresi (saat)", "Yatis saati": "Yatış saati",
    "Caffeine consumption": "Kafein (mg)", "Alcohol consumption": "Alkol (birim)",
    "Exercise frequency": "Egzersiz (gün/hafta)", "Gender_Female": "Cinsiyet: Kadın",
    "Gender_Male": "Cinsiyet: Erkek", "Smoking status_No": "Sigara: Hayır",
    "Smoking status_Yes": "Sigara: Evet",
    "age": "Yaş", "study_hours_per_day": "Ders çalışma (saat/gün)",
    "social_media_hours": "Sosyal medya (saat)", "netflix_hours": "Dizi/film (saat)",
    "attendance_percentage": "Derse devam (%)", "sleep_hours": "Uyku (saat)",
    "exercise_frequency": "Egzersiz (gün/hafta)", "mental_health_rating": "Ruh sağlığı (1-10)",
}


# Bir sutun adini Turkceye cevirir
def tr_ad(sutun):
    # Sozlukte varsa dogrudan al
    if sutun in TR:
        return TR[sutun]
    # Yoksa baslangicina bak: gender_Male -> Cinsiyet: Male
    for on, yeni in [("gender_", "Cinsiyet: "), ("part_time_job_", "Yarı zamanlı iş: "),
                     ("diet_quality_", "Beslenme: "), ("parental_education_level_", "Ebeveyn eğitimi: "),
                     ("internet_quality_", "İnternet: "), ("extracurricular_participation_", "Kulüp: ")]:
        if sutun.startswith(on):
            return yeni + sutun[len(on):]
    # Hicbiri degilse oldugu gibi birak
    return sutun


# egitim.py sonuclarindan en iyi modeli ve ayarlarini bulur
def en_iyi_model(ad):
    # 10-kat tablosu
    kf = pd.read_csv(SONUC / f"{ad}_kfold.csv", index_col=0)
    # YSA'yi disarida birak
    kf = kf.drop(index="Yapay Sinir Agi", errors="ignore")
    # AUC'si en yuksek model
    m_ad = kf["AUC"].idxmax()
    # Kaydedilen ayarlar
    with open(SONUC / f"{ad}_ayarlar.json", encoding="utf-8") as f:
        ham = json.load(f)[m_ad]
    # "None", "0.1" gibi yazilari gercek degere cevirir
    def cevir(v):
        if v == "None":
            return None
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return v
    # Adi, modeli ve ayarlari ver
    return m_ad, MODELLER[m_ad][0], {k: cevir(v) for k, v in ham.items()}


# Grafikte olceklenmis degil gercek degerleri gostermek icin (or. yas 25)
def okunur_veri(hat, X):
    # On isleme adimi
    on = hat.named_steps["on_isleme"]
    # Sayisal kismi
    sayisal_hat = on.named_transformers_["sayisal"]
    # Sayisal sutun adlari
    sayisal_sutun = on.transformers_[0][2]
    # Yalnizca eksikleri doldur, olcekleme
    s = sayisal_hat.named_steps["doldur"].transform(X[sayisal_sutun])
    # Kategorileri 0/1 yap
    k = on.named_transformers_["kategorik"].transform(X[on.transformers_[1][2]])
    # Seyrekse normal tabloya ac
    k = k.toarray() if hasattr(k, "toarray") else k
    # Yan yana birlestir
    return np.hstack([s, k])


# Modelin turune uygun SHAP yontemini secer
def shap_degerleri(model_ad, model, Z_egt, Z_test):
    # Agac modelleri
    if model_ad in ("Random Forest", "Karar Agaci"):
        # Agaclar icin hizli ve kesin yontem
        acik = shap.TreeExplainer(model)
        # Katkilari hesapla
        sv = acik.shap_values(Z_test)
        # Baslangic degeri: ortalama tahmin
        temel = acik.expected_value
        # SHAP surumune gore sonuc farkli bicimde gelir; 1 sinifini al
        if isinstance(sv, list):                
            sv = sv[1]
        elif sv.ndim == 3:                   
            sv = sv[:, :, 1]
        temel = np.ravel(temel)[-1]
        # Katkilarin birimi
        olcek = "olasılık"
    # Gradient Boosting: katkilar log-odds biriminde
    elif model_ad == "Gradient Boosting":
        acik = shap.TreeExplainer(model)
        sv, temel, olcek = acik.shap_values(Z_test), float(np.ravel(acik.expected_value)[0]), "log-odds"
    # Lojistik regresyon icin dogrusal yontem
    elif model_ad == "Lojistik Regresyon":
        acik = shap.LinearExplainer(model, Z_egt)
        sv, temel, olcek = acik.shap_values(Z_test), float(np.ravel(acik.expected_value)[0]), "log-odds"
    # KNN ve SVM: her modelde calisan ama yavas yontem
    else:  
        # Hiz icin veriyi 20 ornekle ozetle
        arka = shap.kmeans(Z_egt, 20)
        acik = shap.KernelExplainer(lambda z: model.predict_proba(z)[:, 1], arka)
        sv, temel, olcek = acik.shap_values(Z_test, nsamples=200), float(acik.expected_value), "olasılık"
    # Katkilar, baslangic degeri ve birim
    return np.asarray(sv), float(temel), olcek


# Bir veri setinin butun aciklama islerini yapar
def calistir(ad):
    print(f"\n{'=' * 70}\nAÇIKLANABİLİRLİK: {ad}\n{'=' * 70}")
    # Resim klasoru
    sekil = PROJE / "figures" / "aciklanabilirlik" / ad
    sekil.mkdir(parents=True, exist_ok=True)
    # "_tum" ekini at, asil veri setinin adini bul
    kaynak = ad.removesuffix("_tum")
    # Veriyi al
    X, y, sayisal, kategorik = VERI_SETLERI[kaynak]()
    # Sinif adlari
    siniflar = SINIF[ad]

    # Ozellik secimi sonucu
    secim_yolu = SONUC / "secilen_ozellikler.json"
    # Arayuzdeki ogrenci modeli gibi yalnizca secilmis ozellikleri kullan
    if ad == "ogrenci" and secim_yolu.exists():
        with open(secim_yolu, encoding="utf-8") as f:
            sec = json.load(f)[ad]["geri"]
        sayisal = [c for c in sayisal if c in sec]; kategorik = [c for c in kategorik if c in sec]
        print(f"Seçilmiş {len(sec)} özellik kullanılıyor: {sec}")

    # %80/%20 bolme
    X_egt, X_test, y_egt, y_test = train_test_split(
        X[sayisal + kategorik], y, test_size=0.2, stratify=y, random_state=RASTGELE)
    # En iyi model
    m_ad, model, ayar = en_iyi_model(kaynak)
    # Hatti kur ve egit
    hat = hat_olustur(clone(model), sayisal, kategorik).set_params(**ayar).fit(X_egt, y_egt)
    # Test olasiliklari
    p = hat.predict_proba(X_test)[:, 1]
    # 0/1 tahminleri
    t = (p >= 0.5).astype(int)
    print(f"Model: {m_ad}   test kişi sayısı: {len(y_test)}")

    # Her sinif icin kesinlik, duyarlilik, F1
    rapor = classification_report(y_test, t, target_names=siniflar, digits=3, output_dict=True)
    # Tabloya cevirip kaydet
    rapor_df = pd.DataFrame(rapor).T.round(3)
    rapor_df.to_csv(SONUC / f"aciklanabilirlik_siniflandirma_raporu_{ad}.csv", encoding="utf-8-sig")
    print("\n[1] classification_report (test)")
    print(classification_report(y_test, t, target_names=siniflar, digits=3))
    # Karisiklik matrisi
    km = confusion_matrix(y_test, t, labels=[0, 1])

    # Yanlis tahminlerin tablosu
    hata = X_test.copy()
    # Gercek ve tahmin edilen sinif adlari
    hata["Gercek"] = [siniflar[v] for v in y_test]
    hata["Tahmin"] = [siniflar[v] for v in t]
    # Olasilik
    hata[f"P({siniflar[1]})"] = p.round(3)
    # 0,5'ten ne kadar uzaksa model o kadar emin
    hata["Eminlik"] = np.abs(p - 0.5).round(3) * 2
    # Yalnizca yanlislar, en emin olunandan basla
    yanlis = hata[y_test.values != t].sort_values("Eminlik", ascending=False)
    yanlis.to_csv(SONUC / f"aciklanabilirlik_yanlis_tahminler_{ad}.csv", encoding="utf-8-sig")
    print(f"[2] Yanlış tahmin sayısı: {len(yanlis)} / {len(y_test)}.  En emin olunan 5 hata:")
    print(yanlis.head(5).to_string())

    # Hattin iki adimini ayri ayri al
    on = hat.named_steps["on_isleme"]
    mdl = hat.named_steps["model"]
    # Veriyi modelin gordugu hale getir
    Z_egt = on.transform(X_egt); Z_test = on.transform(X_test)
    # Seyrekse ac
    Z_egt = Z_egt.toarray() if hasattr(Z_egt, "toarray") else Z_egt
    Z_test = Z_test.toarray() if hasattr(Z_test, "toarray") else Z_test
    # Olusan sutunlarin adlari
    ham_ad = [n.split("__", 1)[1] for n in on.get_feature_names_out()]
    # Turkce adlar
    ozellik_ad = [tr_ad(n) for n in ham_ad]
    # Grafikte gorunecek gercek degerler
    gorunen = okunur_veri(hat, X_test)

    # SHAP katkilarini hesapla
    sv, temel, olcek = shap_degerleri(m_ad, mdl, Z_egt, Z_test)
    # SHAP grafiklerinin istedigi paket
    aciklama = shap.Explanation(values=sv, base_values=np.full(len(sv), temel),
                                data=gorunen, feature_names=ozellik_ad)

    # 1. grafik: herkesin katkilari (ozet)
    plt.figure()
    shap.plots.beeswarm(aciklama, max_display=15, show=False)
    plt.title(f"SHAP özet grafiği - {ad} ({m_ad})\n"
              f"sağa = '{siniflar[1]}' sınıfına iter;  renk = özelliğin değeri", fontsize=10)
    plt.tight_layout(); plt.savefig(sekil / "shap_ozet.png", dpi=150, bbox_inches="tight"); plt.close()


    # Ortalama mutlak katki = ozelligin onemi
    onem = pd.DataFrame({"Ozellik": ozellik_ad, "Ortalama_mutlak_SHAP": np.abs(sv).mean(0),
                         "Ortalama_SHAP": sv.mean(0)}).sort_values("Ortalama_mutlak_SHAP", ascending=False)
    # Kaydet
    onem.round(4).to_csv(SONUC / f"aciklanabilirlik_shap_onem_{ad}.csv", index=False, encoding="utf-8-sig")
    # 2. grafik: onem sirasi
    plt.figure()
    shap.plots.bar(aciklama, max_display=15, show=False)
    plt.title(f"SHAP özellik önemi (ortalama |SHAP|) - {ad}", fontsize=10)
    plt.tight_layout(); plt.savefig(sekil / "shap_onem.png", dpi=150, bbox_inches="tight"); plt.close()
    print("\n[3] SHAP özellik önemi:")
    print(onem.head(8).round(4).to_string(index=False))

    # 3. grafik: tahmin edilen sinifa gore ortalama katki
    sinif_ort = pd.DataFrame({f"Tahmin: {siniflar[1]}": sv[t == 1].mean(0),
                              f"Tahmin: {siniflar[0]}": sv[t == 0].mean(0)}, index=ozellik_ad)
    # En onemli 10 ozellik
    sinif_ort = sinif_ort.loc[onem["Ozellik"].head(10)]
    ax = sinif_ort.iloc[::-1].plot.barh(figsize=(8, 5), color=["tab:red", "tab:blue"])
    ax.axvline(0, c="black", lw=0.8)
    ax.set_xlabel(f"Ortalama SHAP ({olcek})  ←  '{siniflar[0]}' | '{siniflar[1]}'  →")
    ax.set_title(f"Sınıf bazlı ortalama katkılar - {ad}")
    ax.grid(alpha=0.3, axis="x"); plt.tight_layout()
    plt.savefig(sekil / "shap_sinif_bazli.png", dpi=150); plt.close()

    # Kisi numarasi -> siradaki yeri
    konum = {i: k for k, i in enumerate(X_test.index)}
    # Ayrintili aciklanacak kisiler
    secilenler = {}
    # En emin olunan yanlis
    if len(yanlis):
        secilenler["en_emin_hata"] = konum[yanlis.index[0]]
    # Dogru bilinen 1'ler
    dogru_pozitif = np.where((t == 1) & (y_test.values == 1))[0]
    # Iclerinden en yuksek olasilikli olan
    if len(dogru_pozitif):
        secilenler["dogru_pozitif"] = dogru_pozitif[np.argmax(p[dogru_pozitif])]
    # 4. grafik: bu kisilerin tahmini adim adim
    for etiket, i in secilenler.items():
        plt.figure()
        shap.plots.waterfall(aciklama[i], max_display=10, show=False)
        plt.title(f"{etiket.replace('_', ' ').title()} - gerçek: {siniflar[y_test.values[i]]}, "
                  f"tahmin: {siniflar[t[i]]}, P({siniflar[1]}) = {p[i]:.2f}", fontsize=10)
        plt.tight_layout()
        plt.savefig(sekil / f"shap_waterfall_{etiket}.png", dpi=150, bbox_inches="tight"); plt.close()


    # LIME aciklayicisini egitim verisiyle kur
    lime_acik = LimeTabularExplainer(Z_egt, feature_names=ozellik_ad, class_names=siniflar,
                                     mode="classification", random_state=RASTGELE,
                                     discretize_continuous=True)
    # LIME sonuclari
    lime_satir = []
    # Ayni kisiler icin
    for etiket, i in secilenler.items():
        # En etkili 8 kurali bul
        exp = lime_acik.explain_instance(Z_test[i], mdl.predict_proba, num_features=8, labels=(1,))
        # Grafigini ciz
        fig = exp.as_pyplot_figure(label=1)
        fig.set_size_inches(8, 4.5)
        plt.title(f"LIME - {etiket.replace('_', ' ')} (P({siniflar[1]}) = {p[i]:.2f})", fontsize=10)
        plt.tight_layout(); plt.savefig(sekil / f"lime_{etiket}.png", dpi=150); plt.close()
        # Kurallari tabloya ekle
        for kural, agirlik in exp.as_list(label=1):
            lime_satir.append({"Kisi": etiket, "Kural (ölçeklenmiş değerler)": kural,
                               "Agirlik": round(agirlik, 4)})
    # LIME tablosunu kaydet
    pd.DataFrame(lime_satir).to_csv(SONUC / f"aciklanabilirlik_lime_{ad}.csv", index=False,
                                    encoding="utf-8-sig")


    # En onemli 5 ozellik
    en_onemli = onem.head(5)
    # Sonuclari okunur bir .md raporunda topla
    satirlar = [
        f"# Açıklanabilirlik raporu - {ad}", "",
        f"- Model: **{m_ad}** (egitim.py ayarları), %80 eğitim / %20 test, test kişi sayısı: {len(y_test)}",
        f"- SHAP değer ölçeği: {olcek}", "",
        "## 1. Sınıf bazlı performans (classification_report)", "",
        rapor_df.to_markdown(), "",
        f"Karışıklık matrisi [satır = gerçek, sütun = tahmin; sıra: {siniflar}]: {km.tolist()}", "",
        "## 2. En emin olunan yanlış tahminler", "",
        f"Toplam {len(yanlis)} yanlış tahmin. Model en emin olduğu 5 hata:", "",
        yanlis.head(5).to_markdown(), "",
        "## 3. SHAP - küresel özellik önemi", "",
        en_onemli.round(4).to_markdown(index=False), "",
        "Yön (ortalama SHAP > 0): özellik ortalamada '" + siniflar[1] + "' sınıfına itiyor.", "",
        "## 4. Sınıf bazlı yorum", "",
        sinif_ort.round(4).to_markdown(), "",
        "## 5. Notlar", "",
        "- SHAP ve LIME, modelin bu veride öğrendiği ilişkileri açıklar; neden-sonuç iddiası taşımaz.",
        "- Yanlış tahminler, modelin hangi profillerde zorlandığını gösterir (sınırlılıklar bölümü için).",
    ]
    # Raporu kaydet
    (SONUC / f"aciklanabilirlik_{ad}.md").write_text("\n".join(satirlar), encoding="utf-8")
    print(f"\nRapor: sonuclar/aciklanabilirlik_{ad}.md   Grafikler: figures/aciklanabilirlik/{ad}/")


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    pd.set_option("display.width", 220)
    # Ad verildiyse onlar, verilmediyse iki ana veri seti
    for ad in sys.argv[1:] or ["derin_uyku", "ogrenci"]:
        calistir(ad)
