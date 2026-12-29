# BU DOSYA: CSV dosyalarini okur, sutunlari modele uygun hale getirir.
# Her fonksiyon X (girdiler), y (tahmin edilecek sonuc) ve sutun adlarini verir.
# json: Python ile hazir gelir, .json dosyasi okumak icin
import json
# Path: Python ile hazir gelir, dosya yollarini kurmak icin
from pathlib import Path

# numpy: sayi dizileriyle toplu islem yapmak icin (np kisaltmasi gelenektir)
import numpy as np
# pandas: CSV'yi satir ve sutunlu tablo olarak okumak icin
import pandas as pd

# Bu dosyanin iki ust klasoru, yani projenin ana klasoru
PROJE = Path(__file__).resolve().parent.parent
# Veri dosyalarinin bulundugu klasor
VERI = PROJE / "data"

# Yatis saatini metinden sayiya cevirir (23:30 -> 23.5)
def saat_donustur(saat_serisi):
    # Metni tarih/saat turune cevir
    t = pd.to_datetime(saat_serisi)
    # Dakikayi 60'a bolup saate ekle
    saat = t.dt.hour + t.dt.minute /60
    # Gece yarisindan sonrasina 24 ekle: 01:00 -> 25. Yoksa 01:00, 23:00'ten erken sanilirdi
    return np.where(saat < 12, saat + 24,saat)

# Derin uyku yuzdesi bunun altindaysa "dusuk" sayilir. Tek yerde dursun diye sabit yaptik
DERIN_UYKU_ESIK = 45

# 1. veri seti: derin uyku dusuk mu?
def derin_uyku_verisi():
    # CSV dosyasini tabloya oku
    df = pd.read_csv(VERI / "Sleep_Efficiency.csv")

    # Hedef: derin uyku 45'in altindaysa 1 (dusuk), degilse 0 (yuksek)
    y= (df["Deep sleep percentage"] < DERIN_UYKU_ESIK).astype(int)

    # Yatis saatini sayi olarak yeni bir sutuna yaz
    df["Yatis saati"] = saat_donustur(df["Bedtime"])

    # Sayi iceren sutunlar
    sayisal = ["Age", "Sleep duration", "Yatis saati",
               "Caffeine consumption", "Alcohol consumption", "Exercise frequency"]
    # Yazi iceren sutunlar (kategoriler)
    kategorik = ["Gender", "Smoking status"]

    # Modele verilecek girdiler. Uyku verimliligi gibi ancak olcumle bilinen sutunlari almadik
    X = df[sayisal + kategorik]
    # Dort degeri birden geri ver
    return X, y, sayisal, kategorik


# Sinav notu 60'in altindaysa "dusuk" sayilir
SINAV_ESIK = 60

# 2. veri seti: ogrencinin notu 60'in altinda mi?
def ogrenci_verisi():
   
    # "None" yazisi eksik deger sanilmasin, yalnizca bos hucreler eksik sayilsin
    df = pd.read_csv(VERI / "student_habits_performance.csv",
                     keep_default_na=False, na_values=[""])

  
    # Hedef: not 60'in altindaysa 1, degilse 0
    y = (df["exam_score"] < SINAV_ESIK).astype(int)

    # Sayi iceren sutunlar
    sayisal = ["age", "study_hours_per_day", "social_media_hours", "netflix_hours",
               "attendance_percentage", "sleep_hours", "exercise_frequency",
               "mental_health_rating"]
    # Yazi iceren sutunlar
    kategorik = ["gender", "part_time_job", "diet_quality", "parental_education_level",
                 "internet_quality", "extracurricular_participation"]

    # Girdi tablosunu olustur (sinav notu burada yok, yoksa model cevabi gorurdu)
    X = df[sayisal + kategorik]
    return X, y, sayisal, kategorik

# Anketteki siklik cevaplarinin sayi karsiliklari (hic = 0, her gun = 4)
SIKLIK = {"Never": 0, "Rarely (1-2 times a week)": 1, "Sometimes (3-4 times a week)": 2,
          "Often (5-6 times a week)": 3, "Every night": 4, "Every day": 4}

# 3. veri seti: uykusuzluk anketi
def insomnia_verisi():
    # Dosyayi oku
    df = pd.read_csv(VERI / "Student_Insomnia_and_Educational_Outcomes_Dataset_version-2.csv")
    # Uzun Ingilizce soru basliklarini kisa Turkce adlarla degistir
    df.columns = ["zaman", "sinif", "cinsiyet", "uykuya_dalma_zorlugu", "uyku_suresi",
                  "gece_uyanma", "uyku_kalitesi", "konsantrasyon", "yorgunluk",
                  "ders_kacirma", "odev_etkisi", "ekran_kullanimi", "kafein",
                  "egzersiz", "stres", "performans"]
    # Siklik sorularini yukaridaki tabloyla sayiya cevir
    for c in ["uykuya_dalma_zorlugu", "gece_uyanma", "ekran_kullanimi", "kafein", "egzersiz"]:
        df[c] = df[c].map(SIKLIK)
    # Uyku suresi araliklarini sirali sayiya cevir
    df["uyku_suresi"] = df["uyku_suresi"].map({"Less than 4 hours": 0, "4-5 hours": 1,
        "6-7 hours": 2, "7-8 hours": 3, "More than 8 hours": 4})
    # Uyku kalitesini 0-4 arasina cevir
    df["uyku_kalitesi"] = df["uyku_kalitesi"].map({"Very poor": 0, "Poor": 1,
        "Average": 2, "Good": 3, "Very good": 4})
    # Stresi 0-3 arasina cevir
    df["stres"] = df["stres"].map({"No stress": 0, "Low stress": 1,
        "High stress": 2, "Extremely high stress": 3})
    # Sinifi 1-4 arasina cevir
    df["sinif"] = df["sinif"].map({"First year": 1, "Second year": 2,
        "Third year": 3, "Graduate student": 4})
    # Hedef: performansina "Poor" (kotu) diyen 1, digerleri 0
    y = (df["performans"] == "Poor").astype(int)

    # Sayiya cevrilmis sutunlar
    sayisal = ["sinif", "uykuya_dalma_zorlugu", "uyku_suresi", "gece_uyanma",
               "uyku_kalitesi", "ekran_kullanimi", "kafein", "egzersiz", "stres"]
    # Yazi olarak kalan tek sutun
    kategorik = ["cinsiyet"]
    
    # Girdi tablosu
    X = df[sayisal + kategorik]
    return X, y, sayisal, kategorik

# Ozellik seciminin sonucunun yazildigi dosya
SECIM_DOSYASI = PROJE / "sonuclar" / "secilen_ozellikler.json"


# Ayni veriyi yalnizca secilmis ozelliklerle verir
def secili_verisi(ad):
    # Secim henuz yapilmadiysa anlasilir bir hata goster
    if not SECIM_DOSYASI.exists():
        raise FileNotFoundError(f"{SECIM_DOSYASI} yok. Önce: python backend/ozellik_secimi.py")
    # Dosyayi ac, bu veri setinin "geriye dogru" secim listesini al
    with open(SECIM_DOSYASI, encoding="utf-8") as f:
        secilen = json.load(f)[ad]["geri"]
    # Verinin tamamini ilgili fonksiyondan al
    X, y, sayisal, kategorik = TEMEL_SETLER[ad]()
    # Yalnizca secilen sayisal sutunlari tut
    sayisal = [c for c in sayisal if c in secilen]
    # Yalnizca secilen kategorik sutunlari tut
    kategorik = [c for c in kategorik if c in secilen]
    # Secilmis tabloyu geri ver
    return X[sayisal + kategorik], y, sayisal, kategorik


# Isim -> fonksiyon sozlugu. Boylece veri setini adiyla cagirabiliyoruz
TEMEL_SETLER = {
    "derin_uyku": derin_uyku_verisi,
    "ogrenci": ogrenci_verisi,
    "insomnia": insomnia_verisi,
}

# Secilmis ozellikli surumler. lambda: fonksiyon hemen degil, cagrilinca calissin diye
SECILI_SETLER = {
    "derin_uyku_secili": lambda: secili_verisi("derin_uyku"),
    "ogrenci_secili": lambda: secili_verisi("ogrenci"),
}

# Iki sozlugu birlestir
VERI_SETLERI = {**TEMEL_SETLER, **SECILI_SETLER}

# Bu kisim yalnizca dosya dogrudan calistirilirsa calisir (python backend/veri.py)
if __name__ == "__main__":
    # Her veri setini ac
    for ad, fonk in VERI_SETLERI.items():
        # Veriyi al
        X, y, s, k = fonk()
        # Satir sayisi, ozellik sayisi, 1'lerin orani ve eksik deger sayisini yaz
        print(f"{ad:18s} satır={len(X):4d}  özellik={X.shape[1]:2d}  "
              f"pozitif sınıf oranı={y.mean():.2f}  eksik değer={int(X.isna().sum().sum())}")
