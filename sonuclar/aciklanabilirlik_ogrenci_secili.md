# Açıklanabilirlik raporu - ogrenci_secili

- Model: **Lojistik Regresyon** (egitim.py ayarları), %80 eğitim / %20 test, test kişi sayısı: 200
- SHAP değer ölçeği: log-odds

## 1. Sınıf bazlı performans (classification_report)

|              |   precision |   recall |   f1-score |   support |
|:-------------|------------:|---------:|-----------:|----------:|
| 60 ve üstü   |       0.932 |    0.951 |      0.942 |   144     |
| 60 altı      |       0.868 |    0.821 |      0.844 |    56     |
| accuracy     |       0.915 |    0.915 |      0.915 |     0.915 |
| macro avg    |       0.9   |    0.886 |      0.893 |   200     |
| weighted avg |       0.914 |    0.915 |      0.914 |   200     |

Karışıklık matrisi [satır = gerçek, sütun = tahmin; sıra: ['60 ve üstü', '60 altı']]: [[137, 7], [10, 46]]

## 2. En emin olunan yanlış tahminler

Toplam 17 yanlış tahmin. Model en emin olduğu 5 hata:

|     |   study_hours_per_day |   social_media_hours |   netflix_hours |   attendance_percentage |   sleep_hours |   exercise_frequency |   mental_health_rating | diet_quality   | Gercek     | Tahmin     |   P(60 altı) |   Eminlik |
|----:|----------------------:|---------------------:|----------------:|------------------------:|--------------:|---------------------:|-----------------------:|:---------------|:-----------|:-----------|-------------:|----------:|
| 607 |                   3.2 |                  3   |             3.2 |                    83   |           6.3 |                    3 |                      8 | Poor           | 60 altı    | 60 ve üstü |        0.222 |     0.556 |
| 926 |                   2.7 |                  2.4 |             2.7 |                    81.7 |           8.8 |                    5 |                      4 | Fair           | 60 altı    | 60 ve üstü |        0.237 |     0.526 |
| 730 |                   4.3 |                  2.7 |             2.6 |                    91.9 |           5   |                    3 |                      1 | Good           | 60 altı    | 60 ve üstü |        0.273 |     0.454 |
| 618 |                   2.9 |                  2.4 |             0   |                    84.4 |           6.2 |                    0 |                      1 | Good           | 60 ve üstü | 60 altı    |        0.694 |     0.388 |
| 179 |                   3.8 |                  1.7 |             3.8 |                    90.2 |           5.3 |                    2 |                      4 | Good           | 60 altı    | 60 ve üstü |        0.308 |     0.384 |

## 3. SHAP - küresel özellik önemi

| Ozellik                 |   Ortalama_mutlak_SHAP |   Ortalama_SHAP |
|:------------------------|-----------------------:|----------------:|
| Ders çalışma (saat/gün) |                 2.0039 |          0.1732 |
| Ruh sağlığı (1-10)      |                 0.8033 |          0.0512 |
| Egzersiz (gün/hafta)    |                 0.4513 |          0.0523 |
| Sosyal medya (saat)     |                 0.4478 |          0.0729 |
| Dizi/film (saat)        |                 0.3503 |          0.016  |

Yön (ortalama SHAP > 0): özellik ortalamada '60 altı' sınıfına itiyor.

## 4. Sınıf bazlı yorum

|                         |   Tahmin: 60 altı |   Tahmin: 60 ve üstü |
|:------------------------|------------------:|---------------------:|
| Ders çalışma (saat/gün) |            3.0131 |              -0.8506 |
| Ruh sağlığı (1-10)      |            0.4608 |              -0.0965 |
| Egzersiz (gün/hafta)    |            0.1545 |               0.0154 |
| Sosyal medya (saat)     |            0.1205 |               0.0558 |
| Dizi/film (saat)        |            0.0287 |               0.0114 |
| Uyku (saat)             |            0.0523 |              -0.0158 |
| Derse devam (%)         |            0.0184 |               0.0037 |
| Beslenme: Fair          |            0.019  |               0.019  |
| Beslenme: Good          |            0.015  |               0.0141 |
| Beslenme: Poor          |            0.0001 |               0.0001 |

## 5. Notlar

- SHAP ve LIME, modelin bu veride öğrendiği ilişkileri açıklar; neden-sonuç iddiası taşımaz.
- Yanlış tahminler, modelin hangi profillerde zorlandığını gösterir (sınırlılıklar bölümü için).