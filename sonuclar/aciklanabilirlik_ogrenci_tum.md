# Açıklanabilirlik raporu - ogrenci_tum

- Model: **Lojistik Regresyon** (egitim.py ayarları), %80 eğitim / %20 test, test kişi sayısı: 200
- SHAP değer ölçeği: log-odds

## 1. Sınıf bazlı performans (classification_report)

|              |   precision |   recall |   f1-score |   support |
|:-------------|------------:|---------:|-----------:|----------:|
| 60 ve üstü   |       0.938 |    0.951 |      0.945 |    144    |
| 60 altı      |       0.87  |    0.839 |      0.855 |     56    |
| accuracy     |       0.92  |    0.92  |      0.92  |      0.92 |
| macro avg    |       0.904 |    0.895 |      0.9   |    200    |
| weighted avg |       0.919 |    0.92  |      0.92  |    200    |

Karışıklık matrisi [satır = gerçek, sütun = tahmin; sıra: ['60 ve üstü', '60 altı']]: [[137, 7], [9, 47]]

## 2. En emin olunan yanlış tahminler

Toplam 16 yanlış tahmin. Model en emin olduğu 5 hata:

|     |   age |   study_hours_per_day |   social_media_hours |   netflix_hours |   attendance_percentage |   sleep_hours |   exercise_frequency |   mental_health_rating | gender   | part_time_job   | diet_quality   | parental_education_level   | internet_quality   | extracurricular_participation   | Gercek     | Tahmin     |   P(60 altı) |   Eminlik |
|----:|------:|----------------------:|---------------------:|----------------:|------------------------:|--------------:|---------------------:|-----------------------:|:---------|:----------------|:---------------|:---------------------------|:-------------------|:--------------------------------|:-----------|:-----------|-------------:|----------:|
| 926 |    21 |                   2.7 |                  2.4 |             2.7 |                    81.7 |           8.8 |                    5 |                      4 | Male     | No              | Fair           | High School                | Good               | Yes                             | 60 altı    | 60 ve üstü |        0.264 |     0.472 |
| 618 |    23 |                   2.9 |                  2.4 |             0   |                    84.4 |           6.2 |                    0 |                      1 | Male     | No              | Good           | Bachelor                   | Average            | Yes                             | 60 ve üstü | 60 altı    |        0.725 |     0.45  |
| 730 |    19 |                   4.3 |                  2.7 |             2.6 |                    91.9 |           5   |                    3 |                      1 | Female   | Yes             | Good           | Bachelor                   | Good               | No                              | 60 altı    | 60 ve üstü |        0.275 |     0.45  |
| 607 |    24 |                   3.2 |                  3   |             3.2 |                    83   |           6.3 |                    3 |                      8 | Female   | No              | Poor           | Bachelor                   | Average            | Yes                             | 60 altı    | 60 ve üstü |        0.278 |     0.444 |
| 179 |    19 |                   3.8 |                  1.7 |             3.8 |                    90.2 |           5.3 |                    2 |                      4 | Female   | No              | Good           | High School                | Average            | No                              | 60 altı    | 60 ve üstü |        0.295 |     0.41  |

## 3. SHAP - küresel özellik önemi

| Ozellik                 |   Ortalama_mutlak_SHAP |   Ortalama_SHAP |
|:------------------------|-----------------------:|----------------:|
| Ders çalışma (saat/gün) |                 2.0034 |          0.1732 |
| Ruh sağlığı (1-10)      |                 0.8065 |          0.0514 |
| Sosyal medya (saat)     |                 0.4536 |          0.0739 |
| Egzersiz (gün/hafta)    |                 0.4457 |          0.0516 |
| Dizi/film (saat)        |                 0.3479 |          0.0159 |

Yön (ortalama SHAP > 0): özellik ortalamada '60 altı' sınıfına itiyor.

## 4. Sınıf bazlı yorum

|                         |   Tahmin: 60 altı |   Tahmin: 60 ve üstü |
|:------------------------|------------------:|---------------------:|
| Ders çalışma (saat/gün) |            3.0182 |              -0.8791 |
| Ruh sağlığı (1-10)      |            0.3984 |              -0.077  |
| Sosyal medya (saat)     |            0.1292 |               0.0534 |
| Egzersiz (gün/hafta)    |            0.1508 |               0.0149 |
| Dizi/film (saat)        |            0.0501 |               0.0033 |
| Uyku (saat)             |            0.0709 |              -0.0231 |
| Derse devam (%)         |            0.0072 |               0.0078 |
| Beslenme: Fair          |            0.0136 |               0.0209 |
| Beslenme: Good          |            0.0102 |               0.0157 |
| Kulüp: No               |            0.0064 |               0.001  |

## 5. Notlar

- SHAP ve LIME, modelin bu veride öğrendiği ilişkileri açıklar; neden-sonuç iddiası taşımaz.
- Yanlış tahminler, modelin hangi profillerde zorlandığını gösterir (sınırlılıklar bölümü için).