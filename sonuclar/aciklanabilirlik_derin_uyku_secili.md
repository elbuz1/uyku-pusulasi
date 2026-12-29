# Açıklanabilirlik raporu - derin_uyku_secili

- Model: **Random Forest** (egitim.py ayarları), %80 eğitim / %20 test, test kişi sayısı: 91
- SHAP değer ölçeği: olasılık

## 1. Sınıf bazlı performans (classification_report)

|              |   precision |   recall |   f1-score |   support |
|:-------------|------------:|---------:|-----------:|----------:|
| Yüksek       |       0.873 |    0.912 |      0.892 |    68     |
| Düşük        |       0.7   |    0.609 |      0.651 |    23     |
| accuracy     |       0.835 |    0.835 |      0.835 |     0.835 |
| macro avg    |       0.787 |    0.76  |      0.772 |    91     |
| weighted avg |       0.829 |    0.835 |      0.831 |    91     |

Karışıklık matrisi [satır = gerçek, sütun = tahmin; sıra: ['Yüksek', 'Düşük']]: [[62, 6], [9, 14]]

## 2. En emin olunan yanlış tahminler

Toplam 15 yanlış tahmin. Model en emin olduğu 5 hata:

|     |   Age |   Alcohol consumption |   Exercise frequency | Smoking status   | Gercek   | Tahmin   |   P(Düşük) |   Eminlik |
|----:|------:|----------------------:|---------------------:|:-----------------|:---------|:---------|-----------:|----------:|
| 279 |    48 |                     2 |                    4 | No               | Düşük    | Yüksek   |      0.111 |     0.778 |
|  42 |    29 |                     0 |                    1 | Yes              | Düşük    | Yüksek   |      0.128 |     0.744 |
| 364 |    37 |                     0 |                    3 | Yes              | Düşük    | Yüksek   |      0.129 |     0.742 |
| 306 |    27 |                     5 |                    2 | Yes              | Yüksek   | Düşük    |      0.849 |     0.698 |
| 354 |    29 |                     5 |                    2 | Yes              | Yüksek   | Düşük    |      0.835 |     0.67  |

## 3. SHAP - küresel özellik önemi

| Ozellik              |   Ortalama_mutlak_SHAP |   Ortalama_SHAP |
|:---------------------|-----------------------:|----------------:|
| Alkol (birim)        |                 0.1571 |          0.0496 |
| Sigara: Hayır        |                 0.0546 |         -0.009  |
| Sigara: Evet         |                 0.051  |         -0.008  |
| Egzersiz (gün/hafta) |                 0.0506 |          0.0003 |
| Yaş                  |                 0.0462 |         -0.0174 |

Yön (ortalama SHAP > 0): özellik ortalamada 'Düşük' sınıfına itiyor.

## 4. Sınıf bazlı yorum

|                      |   Tahmin: Düşük |   Tahmin: Yüksek |
|:---------------------|----------------:|-----------------:|
| Alkol (birim)        |          0.2769 |          -0.0145 |
| Sigara: Hayır        |          0.0453 |          -0.0242 |
| Sigara: Evet         |          0.0446 |          -0.0229 |
| Egzersiz (gün/hafta) |          0.0491 |          -0.0134 |
| Yaş                  |          0.0355 |          -0.0323 |

## 5. Notlar

- SHAP ve LIME, modelin bu veride öğrendiği ilişkileri açıklar; neden-sonuç iddiası taşımaz.
- Yanlış tahminler, modelin hangi profillerde zorlandığını gösterir (sınırlılıklar bölümü için).