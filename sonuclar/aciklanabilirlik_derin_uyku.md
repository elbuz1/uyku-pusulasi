# Açıklanabilirlik raporu - derin_uyku

- Model: **Random Forest** (egitim.py ayarları), %80 eğitim / %20 test, test kişi sayısı: 91
- SHAP değer ölçeği: olasılık

## 1. Sınıf bazlı performans (classification_report)

|              |   precision |   recall |   f1-score |   support |
|:-------------|------------:|---------:|-----------:|----------:|
| Yüksek       |       0.903 |    0.824 |      0.862 |    68     |
| Düşük        |       0.586 |    0.739 |      0.654 |    23     |
| accuracy     |       0.802 |    0.802 |      0.802 |     0.802 |
| macro avg    |       0.745 |    0.781 |      0.758 |    91     |
| weighted avg |       0.823 |    0.802 |      0.809 |    91     |

Karışıklık matrisi [satır = gerçek, sütun = tahmin; sıra: ['Yüksek', 'Düşük']]: [[56, 12], [6, 17]]

## 2. En emin olunan yanlış tahminler

Toplam 18 yanlış tahmin. Model en emin olduğu 5 hata:

|     |   Age |   Sleep duration |   Yatis saati |   Caffeine consumption |   Alcohol consumption |   Exercise frequency | Gender   | Smoking status   | Gercek   | Tahmin   |   P(Düşük) |   Eminlik |
|----:|------:|-----------------:|--------------:|-----------------------:|----------------------:|---------------------:|:---------|:-----------------|:---------|:---------|-----------:|----------:|
| 306 |    27 |              6   |          21   |                      0 |                     5 |                    2 | Male     | Yes              | Yüksek   | Düşük    |      0.924 |     0.848 |
| 354 |    29 |              7   |          22   |                      0 |                     5 |                    2 | Female   | Yes              | Yüksek   | Düşük    |      0.915 |     0.83  |
| 279 |    48 |              7   |          22   |                      0 |                     2 |                    4 | Female   | No               | Düşük    | Yüksek   |      0.106 |     0.788 |
|  21 |    32 |              7.5 |          26.5 |                     50 |                     4 |                    1 | Male     | No               | Yüksek   | Düşük    |      0.73  |     0.46  |
|  42 |    29 |             10   |          24   |                     50 |                     0 |                    1 | Female   | Yes              | Düşük    | Yüksek   |      0.275 |     0.45  |

## 3. SHAP - küresel özellik önemi

| Ozellik              |   Ortalama_mutlak_SHAP |   Ortalama_SHAP |
|:---------------------|-----------------------:|----------------:|
| Alkol (birim)        |                 0.1527 |          0.0045 |
| Sigara: Hayır        |                 0.0687 |         -0.0275 |
| Sigara: Evet         |                 0.0617 |         -0.0257 |
| Egzersiz (gün/hafta) |                 0.0532 |         -0.0166 |
| Yaş                  |                 0.0517 |         -0.0414 |

Yön (ortalama SHAP > 0): özellik ortalamada 'Düşük' sınıfına itiyor.

## 4. Sınıf bazlı yorum

|                      |   Tahmin: Düşük |   Tahmin: Yüksek |
|:---------------------|----------------:|-----------------:|
| Alkol (birim)        |          0.1455 |          -0.0614 |
| Sigara: Hayır        |          0.0298 |          -0.0543 |
| Sigara: Evet         |          0.0247 |          -0.0493 |
| Egzersiz (gün/hafta) |          0.0243 |          -0.0358 |
| Yaş                  |         -0.0119 |          -0.0552 |
| Yatış saati          |          0.0125 |          -0.0215 |
| Uyku süresi (saat)   |          0.0021 |          -0.0132 |
| Kafein (mg)          |          0.0073 |          -0.0104 |
| Cinsiyet: Erkek      |          0.0021 |          -0.0017 |
| Cinsiyet: Kadın      |          0.0012 |          -0.0018 |

## 5. Notlar

- SHAP ve LIME, modelin bu veride öğrendiği ilişkileri açıklar; neden-sonuç iddiası taşımaz.
- Yanlış tahminler, modelin hangi profillerde zorlandığını gösterir (sınırlılıklar bölümü için).