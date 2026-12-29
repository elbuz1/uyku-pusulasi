# BU DOSYA: Tahmin servisi. Arayuz bilgileri buraya gonderir, sonuc buradan doner.
# json dosyasi okumak icin
import json
# Python'un modul arama yolunu degistirmek icin
import sys
# Dosya yollari
from pathlib import Path
# Literal: "yalnizca su secenekler kabul" demek icin
from typing import Literal

# Kaydedilmis modeli acar
import joblib
# Sayi dizileri
import numpy as np
# Tablolar
import pandas as pd
# Tahminin nedenini hesaplar
import shap
# FastAPI: Python fonksiyonlarini web adresine baglar
from fastapi import FastAPI, HTTPException, Response
# pydantic: gelen bilgileri denetler
from pydantic import BaseModel, Field

# Bu dosyanin klasoru
BACKEND = Path(__file__).resolve().parent
# Kendi dosyalarimiz her yerden bulunabilsin
sys.path.insert(0, str(BACKEND))           
# Gunluk hayat etkileri
from etkiler import LITERATUR, etkiler_ogrenci, etkiler_uyku, sure_yaz
# Rapor ve PDF
from rapor import okunur, pdf_olustur, rapor_uret
# Veri setleri
from veri import VERI_SETLERI

# Ana klasor
PROJE = BACKEND.parent
# Modellerin klasoru
MODEL = PROJE / "models"

# Arayuz bu numaraya bakarak dogru servise baglandigini anlar
SURUM = "2.1"

# Servisin kendisi. Asagidaki @app satirlari adresleri buna ekler
app = FastAPI(title="Derin Uyku ve Akademik Performans Tahmin API",
              description="Makine Öğrenmesinin Temelleri dersi projesi",
              version=SURUM)


# Neden sinif? Model, bilgileri ve aciklayicisi bir arada dursun;
# iki model icin ayni kodu iki kez yazmayalim
class Kayit:
    # Nesne olusurken bir kez calisir: dosyalar her tahminde yeniden okunmaz
    def __init__(self, ad):
        # Egitilmis hatti dosyadan ac ve nesnede sakla
        self.hat = joblib.load(MODEL / f"{ad}.joblib")
        # Modelin bilgi dosyasini oku
        with open(MODEL / f"{ad}_bilgi.json", encoding="utf-8") as f:
            self.bilgi = json.load(f)
        # Modelin bekledigi sutunlar
        self.ozellikler = self.bilgi["sayisal"] + self.bilgi["kategorik"]
        # Uyari siniri
        self.esik = self.bilgi["esik"]
        # On isleme adimi
        on = self.hat.named_steps["on_isleme"]
        # Modelin kendisi
        mdl = self.hat.named_steps["model"]
        # On islemeden cikan sutun adlari
        self.sutunlar = [n.split("__", 1)[1] for n in on.get_feature_names_out()]
        # Agac modeliyse hizli SHAP yontemi
        if self.bilgi["model"] in ("Random Forest", "Karar Agaci", "Gradient Boosting"):
            self.aciklayici = shap.TreeExplainer(mdl)
            self.shap_olcek = "olasılık" if self.bilgi["model"] != "Gradient Boosting" else "log-odds"
        # Degilse dogrusal yontem, bunun icin ornek veri de gerekir
        else:
            X, _, _, _ = VERI_SETLERI[ad]()
            arka = on.transform(X[self.ozellikler])
            arka = arka.toarray() if hasattr(arka, "toarray") else arka
            self.aciklayici = shap.LinearExplainer(mdl, arka)
            self.shap_olcek = "log-odds"

    # Verilen kisi icin 1 sinifinin olasiligi
    def olasilik(self, df):
        return self.hat.predict_proba(df[self.ozellikler])[:, 1]

    # Her ozelligin tahmine katkisini hesaplar
    def shap_katki(self, df):
       
        # Veriyi modelin gordugu hale getir
        Z = self.hat.named_steps["on_isleme"].transform(df[self.ozellikler])
        # Seyrekse ac
        Z = Z.toarray() if hasattr(Z, "toarray") else Z
        # SHAP katkilari
        sv = self.aciklayici.shap_values(Z)
        # Surume gore farkli gelen bicimlerden 1 sinifini al
        if isinstance(sv, list):
            sv = sv[1]
        sv = np.asarray(sv)
        if sv.ndim == 3:
            sv = sv[:, :, 1]
        # Ozellik -> katki sozlugu
        katki = {}
        # Her sutunun katkisi
        for sutun, deger in zip(self.sutunlar, sv[0]):
            # "Gender_Male" gibi sutunun ait oldugu ozelligi bul
            ana = next((o for o in self.ozellikler if sutun == o or sutun.startswith(o + "_")), sutun)
            # Ayni ozelligin sutunlarini topla
            katki[ana] = katki.get(ana, 0.0) + float(deger)
        # Sonucu ver
        return katki


# Iki modeli servis acilirken bir kez yukle
MODELLER = {ad: Kayit(ad) for ad in ("derin_uyku", "ogrenci")}

# Sutun adlarinin ekranda gorunen Turkcesi
ETIKET = { 
    "Age": "Yaş", "Gender": "Cinsiyet", "Sleep duration": "Uyku süresi",
    "Yatis saati": "Yatış saati", "Caffeine consumption": "Kafein",
    "Alcohol consumption": "Alkol", "Exercise frequency": "Egzersiz",
    "Smoking status": "Sigara",
    "study_hours_per_day": "Ders çalışma süresi", "social_media_hours": "Sosyal medya",
    "netflix_hours": "Dizi/film", "attendance_percentage": "Derse devam",
    "sleep_hours": "Uyku süresi", "exercise_frequency": "Egzersiz",
    "mental_health_rating": "Ruh sağlığı", "diet_quality": "Beslenme kalitesi",
}


# "23:30" yazisini 23.5 sayisina cevirir
def saat_sayiya(hhmm: str) -> float:
    # Hatali yazi gelirse program cokmesin
    try:
        # Iki noktadan ayir
        s, d = hhmm.strip().split(":")
        # Dakikayi saate cevir
        x = int(s) + int(d) / 60
    except ValueError:
        # 422 = "gonderilen bilgi hatali" kodu
        raise HTTPException(422, f"Saat 'SS:DD' biçiminde olmalı, gelen: {hhmm}")
    # Gece yarisindan sonrasina 24 ekle (veri.py ile ayni kural)
    return x + 24 if x < 12 else x


# Kabul edilen gruplar
Grup = Literal["Lise öğrencisi", "Üniversite öğrencisi", "Çalışan", "Diğer"]


# Uyku formunun kurallari. BaseModel'den miras aldigi icin denetim kendiliginden yapilir
class DerinUykuGirdi(BaseModel):
    # ge = en az, le = en cok. Uymayan bilgi reddedilir
    yas: int = Field(..., ge=5, le=100, description="Yaş")
    # Yalnizca bu iki secenek
    cinsiyet: Literal["Kadın", "Erkek"]
    # ... = zorunlu alan
    yatis_saati: str = Field(..., description="Yatış saati, ör. '23:30'", examples=["23:30"])
    kalkis_saati: str = Field(..., description="Kalkış saati, ör. '07:00'", examples=["07:00"])
    kafein_mg: float = Field(0, ge=0, le=1000, description="Son 24 saatte kafein (mg)")
    alkol_birim: float = Field(0, ge=0, le=20, description="Son 24 saatte alkol (birim)")
    sigara: bool = False
    egzersiz_gun: float = Field(..., ge=0, le=7, description="Haftada kaç gün egzersiz")


# Ders formunun kurallari
class OgrenciGirdi(BaseModel):
    ders_calisma_saat: float = Field(..., ge=0, le=16, description="Günlük ders çalışma (saat)")
    sosyal_medya_saat: float = Field(..., ge=0, le=16)
    dizi_film_saat: float = Field(..., ge=0, le=16)
    derse_devam_yuzde: float = Field(..., ge=0, le=100)
    uyku_saat: float = Field(..., ge=0, le=16)
    egzersiz_gun: float = Field(..., ge=0, le=7)
    ruh_sagligi: int = Field(..., ge=1, le=10, description="1 (çok kötü) - 10 (çok iyi)")
    beslenme: Literal["Poor", "Fair", "Good"] = Field(..., description="Poor / Fair / Good")


# Uyku formunu modelin bekledigi tek satirlik tabloya cevirir
def derin_uyku_tablo(g: DerinUykuGirdi) -> pd.DataFrame:
    # Yatis saati
    yat = saat_sayiya(g.yatis_saati)
    # Kalkis saati
    kalk = saat_sayiya(g.kalkis_saati)
    # Kalkis ertesi gundeyse 24 ekle
    kalk = kalk + 24 if kalk <= yat else kalk        
    # Uyku suresi = kalkis - yatis
    sure = round(kalk - yat, 2)
    # Anlamsiz sureyi reddet
    if not 0 < sure < 16:
        raise HTTPException(422, f"Uyku süresi anlamsız: {sure_yaz(sure)}")
    # Sutun adlari egitim verisindekiyle ayni olmali
    return pd.DataFrame([{
        "Age": g.yas, "Sleep duration": sure, "Yatis saati": yat,
        "Caffeine consumption": g.kafein_mg, "Alcohol consumption": g.alkol_birim,
        "Exercise frequency": g.egzersiz_gun,
        "Gender": "Female" if g.cinsiyet == "Kadın" else "Male",
        "Smoking status": "Yes" if g.sigara else "No",
    }])


# Ders formunu tabloya cevirir
def ogrenci_tablo(g: OgrenciGirdi) -> pd.DataFrame:
    return pd.DataFrame([{
        "study_hours_per_day": g.ders_calisma_saat, "social_media_hours": g.sosyal_medya_saat,
        "netflix_hours": g.dizi_film_saat, "attendance_percentage": g.derse_devam_yuzde,
        "sleep_hours": g.uyku_saat, "exercise_frequency": g.egzersiz_gun,
        "mental_health_rating": g.ruh_sagligi, "diet_quality": g.beslenme,
    }])


# Uyku icin "sunu degistirseydiniz" denemeleri
def senaryolar_derin_uyku(df):
    # Kisinin bilgileri
    r = df.iloc[0]
    # Denemeler: (aciklama, degisecek deger)
    s = []
    # Yalnizca kisiye uyan oneriler eklenir
    if r["Alcohol consumption"] > 0:
        s.append(("Alkolü bırakırsanız", {"Alcohol consumption": 0}))
    if r["Smoking status"] == "Yes":
        s.append(("Sigarayı bırakırsanız", {"Smoking status": "No"}))
    if r["Exercise frequency"] < 3:
        s.append(("Haftada 3 gün egzersiz yaparsanız", {"Exercise frequency": 3}))
    if r["Caffeine consumption"] > 0:
        s.append(("Kafeini bırakırsanız", {"Caffeine consumption": 0}))
    if r["Yatis saati"] > 23:
        yeni = 23.0
        s.append(("23:00'te yatarsanız (aynı uyku süresiyle)", {"Yatis saati": yeni}))
    if r["Sleep duration"] < 8:
        s.append(("8 saat uyursanız", {"Sleep duration": 8.0}))
    return s


# Ders basarisi icin denemeler
def senaryolar_ogrenci(df):
    r = df.iloc[0]
    s = []
    if r["sleep_hours"] < 8:
        s.append(("8 saat uyursanız", {"sleep_hours": 8.0}))
    # Verideki en yuksek calisma suresini asma
    s.append(("Günde 1 saat daha ders çalışırsanız",
              {"study_hours_per_day": min(r["study_hours_per_day"] + 1, 8.3)}))
    if r["social_media_hours"] >= 1:
        s.append(("Sosyal medyayı 1 saat azaltırsanız",
                  {"social_media_hours": r["social_media_hours"] - 1}))
    if r["netflix_hours"] >= 1:
        s.append(("Dizi/filmi 1 saat azaltırsanız", {"netflix_hours": r["netflix_hours"] - 1}))
    if r["exercise_frequency"] < 3:
        s.append(("Haftada 3 gün egzersiz yaparsanız", {"exercise_frequency": 3}))
    return s


# Sonuc cumleleri: once olumsuz, sonra olumlu
METIN = {
    "derin_uyku": ("derin uykunuz düşük", "derin uykunuz düşük değil"),
    "ogrenci": ("sınav notunuz 60'ın altında olabilir", "sınav notunuz 60 ve üstünde olabilir"),
}


# Asil is burada: tahmin, nedenler, oneriler ve uyarilar tek yanitta toplanir
def tahmin_et(ad, df, senaryo_fonk, etki_fonk, grup):
    # Ilgili modeli al
    k = MODELLER[ad]
    # Olasiligi hesapla
    p = float(k.olasilik(df)[0])
    # Uyari sinirini gectiyse karar 1
    karar = int(p >= k.esik)
    # Bu tahminin cumleleri
    pozitif, negatif = METIN[ad]
    # Verilen kararin olasiligi
    oran = p if karar else 1 - p
    # Asiri kesin konusmamak icin ust sinir
    yuzde = "%99'dan yüksek" if oran > 0.99 else f"%{round(oran * 100)}" 
    # Ekrandaki sonuc cumlesi
    mesaj = f"{yuzde} olasılıkla {pozitif if karar else negatif}"


    # Egitim verisinde gorulmemis degerler icin uyarilar
    uyarilar = []
    # Her sayisal bilgi
    for c in k.bilgi["sayisal"]:
        # Verideki en kucuk ve en buyuk deger
        a = k.bilgi["aralik"][c]
        # Kisinin degeri
        v = float(df.iloc[0][c])
        # Araligin disindaysa uyar
        if v < a["min"] or v > a["max"]:
            ad_tr = ETIKET.get(c, c)
            uyarilar.append(f"{ad_tr}: {okunur(ad_tr, v)}. Bu değer modelin eğitim verisindeki aralığın "
                            f"({okunur(ad_tr, a['min'])} - {okunur(ad_tr, a['max'])}) dışında; sonuç daha az güvenilir.")

    # SHAP katkilari
    katki = k.shap_katki(df)
    # Etkenleri en gucluden zayifa sirala
    etkenler = sorted(
        [{"ozellik": ETIKET.get(o, o), "deger": df.iloc[0][o].item() if hasattr(df.iloc[0][o], "item")
          else df.iloc[0][o], "shap": round(v, 4),
          "yon": "riski artırıyor" if v > 0 else "riski azaltıyor"} for o, v in katki.items()],
        key=lambda e: abs(e["shap"]), reverse=True)

    # Senaryolari dene
    senaryolar = []
    # Her oneri icin
    for etiket, degisim in senaryo_fonk(df):
        # Kisinin kopyasini al, asil bilgi degismesin
        d2 = df.copy()
        # Degisikligi uygula
        for c, v in degisim.items():
            d2[c] = v
        # Yeni olasilik
        p2 = float(k.olasilik(d2)[0])
        # Farkiyla birlikte sakla
        senaryolar.append({"senaryo": etiket, "yeni_olasilik": round(p2, 4),
                           "fark": round(p2 - p, 4)})
    # En cok iyilestiren basta
    senaryolar.sort(key=lambda s: s["fark"])

    # numpy sayilarini normal sayiya cevir (json boyle ister)
    girdi = {c: (v.item() if hasattr(v, "item") else v) for c, v in df.iloc[0].items()}
    # Arayuze gidecek yanit
    return {
        "olasilik": round(p, 4),
        # 0,5 esigine gore tahmin (karsilastirma icin)
        "tahmin_05": int(k.hat.predict(df[k.ozellikler])[0]),
        "esik": k.esik,
        "karar": karar,
        "sinif": k.bilgi["siniflar"][karar],
        "mesaj": mesaj,
        "etkenler": etkenler,
        "shap_olcek": k.shap_olcek,
        "senaryolar": senaryolar,
        "uyarilar": uyarilar,
        "girdi": girdi,
        "girdi_okunur": [[ETIKET.get(c, c), okunur(ETIKET.get(c, c), v)] for c, v in girdi.items()],
        "etkiler": etki_fonk(karar, girdi, grup),
        "literatur": [{"baslik": b, "metin": m, "kaynak": k_} for b, m, k_ in LITERATUR[grup]],
    }


# @app.get: bu adrese istek gelince alttaki fonksiyon calisir
@app.get("/saglik")
# Servis ayakta mi? Arayuz acilirken bunu sorar
def saglik():
    return {"durum": "çalışıyor", "surum": SURUM, "modeller": {a: k.bilgi["model"] for a, k in MODELLER.items()}}


# Modelin bilgilerini verir ("Proje hakkinda" sekmesi icin)
@app.get("/bilgi/{veri}")
def bilgi(veri: Literal["derin_uyku", "ogrenci"]):
    b = MODELLER[veri].bilgi
    return {"model": b["model"], "esik": b["esik"], "ozellikler": MODELLER[veri].ozellikler,
            "aralik": b["aralik"], "siniflar": b["siniflar"], "satir_sayisi": b["satir_sayisi"],
            "metrikler_10kat": b["kfold_tum_ozellikler"], "metrikler_secilen_esik": b["oof_secilen_esik"]}


# post: bilgi gonderilen istek. Uyku tahmini
@app.post("/tahmin/derin_uyku")
# g: denetlenmis form bilgisi, grup: kullanici grubu
def tahmin_derin_uyku(g: DerinUykuGirdi, grup: Grup = "Diğer"):
    return tahmin_et("derin_uyku", derin_uyku_tablo(g), senaryolar_derin_uyku, etkiler_uyku, grup)


# Ders basarisi tahmini
@app.post("/tahmin/ogrenci")
def tahmin_ogrenci(g: OgrenciGirdi, grup: Grup = "Üniversite öğrencisi"):
    return tahmin_et("ogrenci", ogrenci_tablo(g), senaryolar_ogrenci, etkiler_ogrenci, grup)


# Bir ozelligi bastan sona degistirip olasiligin egrisini cikarir
def egri_noktalari(k, df, ozellik, adet=40):
    # Ozelligin veri araligi
    aralik = k.bilgi["aralik"][ozellik]
    # Aralikta 40 esit nokta
    x = np.linspace(aralik["min"], aralik["max"], adet)
    # Kisiyi 40 kez kopyala
    tablo = pd.concat([df] * adet, ignore_index=True)
    # Yalnizca bu ozelligi degistir
    tablo[ozellik] = x
    # Egrinin noktalari
    return {
        "ozellik": ETIKET.get(ozellik, ozellik),
        "deger": float(df.iloc[0][ozellik]),
        "x": x.round(3).tolist(),
        "olasilik": k.olasilik(tablo).round(4).tolist(),
    }


# Grafikler sekmesinin verisi
def grafik_verisi(ad, df):
    # Modeli al
    k = MODELLER[ad]
    # SHAP katkilari
    katki = k.shap_katki(df)
    # Ozellikleri etkisine gore sirala
    sayisal = sorted(k.bilgi["sayisal"], key=lambda c: abs(katki[c]), reverse=True)
    # Egitim verisini al
    X, y, _, _ = VERI_SETLERI[ad]()
    # Kisinin degeri ile iki grubun ortalamalari
    karsilastirma = []
    for c in k.bilgi["sayisal"]:
        karsilastirma.append({
            "ozellik": ETIKET.get(c, c),
            "min": k.bilgi["aralik"][c]["min"],
            "max": k.bilgi["aralik"][c]["max"],
            "siz": float(df.iloc[0][c]),
            "ortalama": [float(X.loc[y == 0, c].mean()), float(X.loc[y == 1, c].mean())],
        })
    return {
        # En etkili uc ozelligin egrisi
        "egriler": [egri_noktalari(k, df, c) for c in sayisal[:3]],
        "karsilastirma": karsilastirma,
    }


# Uyku grafikleri
@app.post("/grafik/derin_uyku")
def grafik_derin_uyku(g: DerinUykuGirdi):
    return grafik_verisi("derin_uyku", derin_uyku_tablo(g))


# Ders grafikleri
@app.post("/grafik/ogrenci")
def grafik_ogrenci(g: OgrenciGirdi):
    return grafik_verisi("ogrenci", ogrenci_tablo(g))


# Uyku raporu: once tahmin, sonra yazi
@app.post("/rapor/derin_uyku")
def rapor_derin_uyku(g: DerinUykuGirdi, grup: Grup = "Diğer"):
    return rapor_uret("derin_uyku", tahmin_derin_uyku(g, grup), grup)


# Ders raporu
@app.post("/rapor/ogrenci")
def rapor_ogrenci(g: OgrenciGirdi, grup: Grup = "Üniversite öğrencisi"):
    return rapor_uret("ogrenci", tahmin_ogrenci(g, grup), grup)


# PDF isteginin kurallari, uzunluk sinirlari asiri buyuk metni onler
class PdfGirdi(BaseModel):
    baslik: str = Field(..., max_length=200)
    mesaj: str = Field(..., max_length=300)
    girdiler: list[tuple[str, str]] = Field(..., max_length=30)
    metin: str = Field(..., max_length=20000, description="Kullanıcının düzenlemiş olabileceği rapor metni")
    aciklama: str = Field("", max_length=300)


# PDF olusturma adresi
@app.post("/pdf")
def pdf(g: PdfGirdi):
    # PDF'i hazirla
    icerik = pdf_olustur(g.baslik, g.mesaj, g.girdiler, g.metin, g.aciklama)
    # PDF dosyasi olarak gonder
    return Response(icerik, media_type="application/pdf")


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    # uvicorn: FastAPI'yi calistiran sunucu
    import uvicorn
    # 127.0.0.1 = yalnizca bu bilgisayar, disaridan erisilemez
    uvicorn.run(app, host="127.0.0.1", port=8000)
