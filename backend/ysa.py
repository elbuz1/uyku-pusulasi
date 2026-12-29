# BU DOSYA: Yedinci modeli, yani yapay sinir agini (YSA) tanimlar.
# os: ortam degiskenleri ve dosya yollari icin
import os
# tempfile: gecici klasor acmak icin
import tempfile

# TensorFlow'un gereksiz mesajlarini sustur (TensorFlow yuklenmeden once yazilmali)
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2") 

# matplotlib: grafik cizmek icin
import matplotlib
# Agg: pencere acmadan dogrudan dosyaya ciz
matplotlib.use("Agg")  
# Cizim komutlari
import matplotlib.pyplot as plt
# Sayi dizileri
import numpy as np
# Cogu sifir olan (seyrek) tablolari tanimak icin
from scipy import sparse
# Kendi modelimizi sklearn modeli gibi gostermek icin temel siniflar
from sklearn.base import BaseEstimator, ClassifierMixin
# Veriyi egitim ve dogrulama olarak bolmek icin
from sklearn.model_selection import train_test_split
# Dengesiz siniflar icin agirlik hesaplar
from sklearn.utils.class_weight import compute_class_weight

# Rastgelelik tohumu
RASTGELE = 42


# Neden sinif? sklearn'in araclari (GridSearchCV, Pipeline) fit ve predict bilen bir nesne ister.
# Parantez ici mirastir: sklearn'in hazir ozelliklerini aliyoruz
class YSA(ClassifierMixin, BaseEstimator):
    # __init__: nesne olusturulunca ilk calisan fonksiyon. Buradakiler varsayilan ayarlar
    def __init__(self, gizli_katmanlar=(32, 16), dropout=0.3, l2=0.001, ogrenme_orani=0.001,
                 epoch=150, batch_boyutu=32, class_weight="balanced",
                 dogrulama_orani=0.2, random_state=RASTGELE, erken_durdurma=False,
                 sabir=30, en_az_epoch=100, lr_zamanlayici=None):
     
        # self = nesnenin kendisi. Ayari self'e yazinca diger fonksiyonlar da kullanabilir
        # Gizli katmanlardaki noron sayilari: once 32, sonra 16
        self.gizli_katmanlar = gizli_katmanlar
        # Egitimde rastgele kapatilan noron orani (ezberlemeyi azaltir)
        self.dropout = dropout
        # Buyuk agirliklara ceza (ezberlemeyi azaltir)
        self.l2 = l2
        # Her adimda agirliklarin ne kadar degisecegi
        self.ogrenme_orani = ogrenme_orani
        # Verinin uzerinden kac kez gecilecegi
        self.epoch = epoch
        # Bir seferde kac kisiye bakilacagi
        self.batch_boyutu = batch_boyutu
        # Az olan sinifa daha cok onem ver
        self.class_weight = class_weight
        # Egitim verisinin ne kadari dogrulamaya ayrilacak
        self.dogrulama_orani = dogrulama_orani
        # Rastgelelik tohumu
        self.random_state = random_state
        # Gelisme durunca egitim erken bitsin mi
        self.erken_durdurma = erken_durdurma
        # Kac epoch gelisme olmazsa durulsun
        self.sabir = sabir
        # Bu kadar epoch gecmeden durma
        self.en_az_epoch = en_az_epoch
        # Ogrenme oranini egitim sirasinda kucultme yontemi
        self.lr_zamanlayici = lr_zamanlayici

  
    # Agin katmanlarini kurar. Bastaki _ "yalnizca sinif icinde kullanilir" demektir
    def _ag_kur(self, girdi_boyutu):
        # Keras burada yukleniyor, cunku yavas acilir; gerekmedikce yuklenmesin
        import keras
        # Katmanlar ve agirlik cezasi
        from keras import layers, regularizers

        # Ayni sonuc ciksin diye tohumu ayarla
        keras.utils.set_random_seed(self.random_state)
        # Katmanlari sirayla dizilen bir ag; giriste ozellik sayisi kadar deger var
        model = keras.Sequential([keras.Input(shape=(girdi_boyutu,))])
        # Her gizli katman icin
        for noron in self.gizli_katmanlar:
            # Tam bagli katman; relu negatif degerleri sifirlar
            model.add(layers.Dense(noron, activation="relu",
                                   kernel_regularizer=regularizers.l2(self.l2)))
            # Dropout katmani ekle
            model.add(layers.Dropout(self.dropout))
        # Cikis: tek noron, sigmoid sonucu 0-1 arasi olasiliga cevirir
        model.add(layers.Dense(1, activation="sigmoid"))

        # Agin nasil ogrenecegini belirle
        model.compile(
            # Adam: agirliklari guncelleyen yontem
            optimizer=keras.optimizers.Adam(learning_rate=self.ogrenme_orani),
            # Iki sinifli tahmin icin kayip (hata) olcusu
            loss="binary_crossentropy",
            # Egitim sirasinda dogrulugu da izle
            metrics=["accuracy"],
        )
        # Hazir agi geri ver
        return model

    # staticmethod: self kullanmayan yardimci fonksiyon
    @staticmethod
    # Veriyi Keras'in istedigi sayi dizisine cevirir
    def _dizi(X):
        # Seyrek tabloysa normal tabloya ac
        if sparse.issparse(X):
            X = X.toarray()
        # 32 bitlik ondalikli sayilara cevir
        return np.asarray(X, dtype="float32")

  
    # fit: modeli egitir. Adi sklearn'in kurali
    def fit(self, X, y):
        # Girdileri hazirla
        X = self._dizi(X)
        # Sonuclari sayi dizisine cevir
        y = np.asarray(y).astype("float32")
        # Siniflar 0 ve 1. Sondaki _ "egitim sirasinda olustu" demektir (sklearn gelenegi)
        self.classes_ = np.array([0, 1])
        # Ozellik sayisini sakla
        self.n_features_in_ = X.shape[1]

        # Egitim verisinin %20'sini dogrulama icin ayir
        X_egt, X_dog, y_egt, y_dog = train_test_split(
            X, y, test_size=self.dogrulama_orani, stratify=y,
            random_state=self.random_state)

        # Baslangicta sinif agirligi yok
        agirlik = None
        # Dengeleme istendiyse
        if self.class_weight == "balanced":
            # Az olan sinifa daha buyuk agirlik hesapla
            w = compute_class_weight("balanced", classes=np.array([0, 1]), y=y_egt)
            # Keras'in istedigi sozluk bicimi
            agirlik = {0: float(w[0]), 1: float(w[1])}

        # Keras'i yukle
        import keras
        # Egitim sirasinda devreye girecek yardimcilar
        geri_cagrilar = []
        # Erken durdurma istendiyse ekle
        if self.erken_durdurma:
            # Dogrulama kaybini izle, en iyi agirliklara geri don
            geri_cagrilar.append(keras.callbacks.EarlyStopping(
                monitor="val_loss", patience=self.sabir, restore_best_weights=True,
                start_from_epoch=self.en_az_epoch))
        # Ogrenme oranini azaltma istendiyse ekle
        if self.lr_zamanlayici == "plateau":
            # 15 epoch gelisme olmazsa ogrenme oranini yariya indir
            geri_cagrilar.append(keras.callbacks.ReduceLROnPlateau(
                monitor="val_loss", factor=0.5, patience=15, min_lr=1e-5))

        # Agi kur
        self.model_ = self._ag_kur(X.shape[1])
        # Agi egit
        h = self.model_.fit(
            X_egt, y_egt,
            # Ezberleme var mi gormek icin ayrilan veri
            validation_data=(X_dog, y_dog),
            epochs=self.epoch,
            batch_size=self.batch_boyutu,
            class_weight=agirlik,
            callbacks=geri_cagrilar,
            # Ekrana ilerleme yazma
            verbose=0,
        )
        # Kayip ve dogruluk gecmisini grafik icin sakla
        self.gecmis_ = h.history 
        # Kac epoch calistigini sakla
        self.calisan_epoch_ = len(h.history["loss"])
        # Dogrulama kaybinin en dusuk oldugu epoch
        self.en_iyi_epoch_ = int(np.argmin(h.history["val_loss"])) + 1
        # sklearn kurali: fit kendini geri verir
        return self

    # Her kisi icin olasilik verir
    def predict_proba(self, X):
        # Agin ciktisi: 1 sinifinin olasiligi
        p = self.model_.predict(self._dizi(X), verbose=0).ravel()
        # Iki sutun yap: 0 olasiligi, 1 olasiligi
        return np.column_stack([1 - p, p])

    # Sinif tahmini verir
    def predict(self, X):
        # Olasilik 0,5 veya ustuyse 1, degilse 0
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)

   
    # Nesne dosyaya kaydedilirken calisir. Keras agi dogrudan paketlenemedigi icin ceviriyoruz
    def __getstate__(self):
        # Nesnenin butun degerlerinin kopyasi
        durum = self.__dict__.copy()
        # Model egitilmisse
        if "model_" in durum:
            # Gecici klasor ac, is bitince kendiliginden silinir
            with tempfile.TemporaryDirectory() as d:
                # Gecici dosya yolu
                yol = os.path.join(d, "m.keras")
                # Agi dosyaya kaydet
                durum["model_"].save(yol)
                # Dosyayi bayt olarak oku
                with open(yol, "rb") as f:
                    # Agin yerine baytlarini koy
                    durum["model_"] = f.read()
        # Paketlenebilir hali ver
        return durum

    # Nesne dosyadan acilirken calisir, yukaridakinin tersini yapar
    def __setstate__(self, durum):
        # Ag bayt olarak saklanmissa
        if isinstance(durum.get("model_"), bytes):
            import keras
            # Gecici klasor ac
            with tempfile.TemporaryDirectory() as d:
                yol = os.path.join(d, "m.keras")
                # Baytlari dosyaya yaz
                with open(yol, "wb") as f:
                    f.write(durum["model_"])
                # Agi dosyadan geri yukle
                durum["model_"] = keras.models.load_model(yol)
        # Degerleri nesneye geri koy
        self.__dict__.update(durum)


# YSA icin denenebilecek genis ayar listesi
YSA_AYARLARI = {
    "model__gizli_katmanlar": [(16,), (32, 16), (64, 32)],
    "model__dropout": [0.2, 0.4],
    "model__l2": [0.001, 0.01],
    "model__ogrenme_orani": [0.001, 0.005],
}


# Egitim boyunca kayip ve dogruluk grafigini cizer
def kayip_grafigi(gecmis, baslik, dosya_yolu):
    # Yatay eksen: 1'den baslayan epoch numaralari
    epochlar = range(1, len(gecmis["loss"]) + 1)
    # Yan yana iki grafik alani
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))

    # Sol grafik: kayip egrileri
    a1.plot(epochlar, gecmis["loss"], label="Eğitim kaybı")
    a1.plot(epochlar, gecmis["val_loss"], label="Doğrulama kaybı")
    # Eksen adlari
    a1.set_xlabel("Epoch"); a1.set_ylabel("Kayıp (binary cross-entropy)")
    # Baslik, aciklama kutusu, izgara
    a1.set_title("Kayıp"); a1.legend(); a1.grid(alpha=0.3)

    # Sag grafik: dogruluk egrileri
    a2.plot(epochlar, gecmis["accuracy"], label="Eğitim doğruluğu")
    a2.plot(epochlar, gecmis["val_accuracy"], label="Doğrulama doğruluğu")
    # Eksen adlari
    a2.set_xlabel("Epoch"); a2.set_ylabel("Doğruluk")
    a2.set_title("Doğruluk"); a2.legend(); a2.grid(alpha=0.3)

    # Genel baslik
    fig.suptitle(baslik)
    # Yazilar ust uste binmesin
    fig.tight_layout()
    # Resmi dosyaya kaydet
    fig.savefig(dosya_yolu, dpi=150)
    # Bellegi bosalt
    plt.close(fig)


# Dosya dogrudan calistirilirsa kisa deneme
if __name__ == "__main__":
   
    # Yalnizca denemede gereken kutuphaneler
    from pathlib import Path
    from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
    # Kendi dosyalarimiz
    from veri import derin_uyku_verisi
    from modeller import hat_olustur

    # Veriyi al
    X, y, s, k = derin_uyku_verisi()
    # %80 egitim, %20 test
    X_egt, X_test, y_egt, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=RASTGELE)

    # On isleme + YSA hattini kur
    hat = hat_olustur(YSA(), s, k)
    # Egit
    hat.fit(X_egt, y_egt)
    # Test kisilerinin olasiliklari
    p = hat.predict_proba(X_test)[:, 1]
    # Basariyi yaz
    print(f"Test: doğruluk={accuracy_score(y_test, p >= 0.5):.3f} "
          f"F1={f1_score(y_test, p >= 0.5):.3f} AUC={roc_auc_score(y_test, p):.3f}")

    # Resim klasoru
    klasor = Path(__file__).resolve().parent.parent / "figures"
    # Klasor yoksa olustur
    klasor.mkdir(exist_ok=True)
    # Kayip grafigini kaydet
    kayip_grafigi(hat.named_steps["model"].gecmis_, "YSA - Derin uyku (deneme)",
                  klasor / "ysa_deneme.png")
    print("Grafik kaydedildi:", klasor / "ysa_deneme.png")
