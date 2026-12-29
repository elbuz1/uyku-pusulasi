# Uyku Pusulası

Günlük alışkanlıklardan derin uyku düzeyini ve ders başarısını tahmin eden masaüstü uygulaması. Makine Öğrenmesinin Temelleri dersinin dönem projesi olarak geliştirildi.

![Tahmin sonucu](ekran_goruntuleri/sonuc.png)

## Ne yapıyor?

- Yaş, uyku saatleri, kafein, alkol, sigara ve egzersiz bilgilerinden derin uykunun düşük olma olasılığını hesaplar.
- Çalışma, uyku ve ekran süresi gibi bilgilerden sınav notunun 60'ın altında olma olasılığını hesaplar.
- Sonucu en çok hangi bilgilerin etkilediğini SHAP ile gösterir.
- "Şu alışkanlığım değişseydi" denemesi yaptırır.
- Sonucu PDF rapor olarak kaydeder.

![Grafikler sekmesi](ekran_goruntuleri/grafikler.png)

## Kurulum

Windows ve Python 3.11 ile denendi.

```
py -3.11 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

`Sleep_Efficiency.csv` depoda yok, çünkü lisansı yeniden paylaşım için açık bir izin vermiyor. [Kaggle sayfasından](https://www.kaggle.com/datasets/equilibriumm/sleep-efficiency) indirip `data/` klasörüne koyun.

Uygulamayı açmak için `baslat.bat` dosyasına çift tıklayın ya da:

```
.venv\Scripts\python frontend\masaustu.py
```

### Yapay zekâ raporu (isteğe bağlı)

Rapor metni Google Gemini ile yazdırılabilir. Bunun için kendi anahtarınızı ortam değişkeni olarak tanımlayın:

```
setx GEMINI_API_KEY "anahtariniz"
```

Anahtar yoksa rapor hazır şablonla oluşturulur. Anahtar varsa rapor istendiğinde formdaki bilgiler ve tahmin Google'a gönderilir.

## Modeller ve sonuçlar

5 sınıflandırıcı (Lojistik Regresyon, KNN, SVM, Karar Ağacı, Yapay Sinir Ağı) ve 2 topluluk yöntemi (Random Forest, Gradient Boosting) hem %80/%20 hold-out hem 10 katlı çapraz doğrulama ile karşılaştırıldı.

10 katlı çapraz doğrulamada AUC değeri en yüksek modeller:

| Veri | Model | Özellik sayısı | AUC |
|---|---|---|---|
| Derin uyku | Random Forest | 8 (tümü) | 0,864 |
| Derin uyku | Random Forest | 4 (seçilen) | 0,862 |
| Ders başarısı | Lojistik Regresyon | 14 (tümü) | 0,974 |
| Ders başarısı | Lojistik Regresyon | 8 (seçilen) | 0,975 |

Öznitelik seçimi, McNemar testi, ablasyon, SHAP ve LIME sonuçları `sonuclar/` ve `figures/` klasörlerinde.

## Klasörler

```
backend/    veri hazırlama, modeller, deneyler, tahmin servisi (FastAPI)
frontend/   masaüstü arayüzü (PySide6)
data/       veri setleri
models/     eğitilmiş modeller
sonuclar/   sonuç tabloları
figures/    grafikler
```

Deneyleri yeniden çalıştırmak için (uzun sürer, `sonuclar/` ve `figures/` üzerine yazar):

```
.venv\Scripts\python backend\egitim.py
.venv\Scripts\python backend\ozellik_secimi.py
.venv\Scripts\python backend\egitim.py derin_uyku_secili ogrenci_secili
```

## Sınırlılıklar

- İlk iki veri seti büyük olasılıkla sentetik, bu yüzden başarı gerçek hayatta daha düşük olabilir.
- Sonuçlar ilişki gösterir, neden-sonuç kanıtı değildir.
- Uygulama tıbbi tanı veya tavsiye vermez.

## Veri kaynakları

- [Sleep Efficiency Dataset](https://www.kaggle.com/datasets/equilibriumm/sleep-efficiency) (Kaggle, Equilibriumm)
- [Student Habits vs Academic Performance](https://www.kaggle.com/datasets/jayaantanaath/student-habits-vs-academic-performance) (Kaggle, Jayaantanaath, Apache 2.0)
- [Student Insomnia and Educational Outcomes Dataset, v2](https://doi.org/10.17632/5mvrx4v62z.2) (Mendeley Data, A. Abdullah, CC BY 4.0)
