# BU DOSYA: Alti klasik modeli, denenecek ayarlari ve veri on islemeyi tanimlar.
# sklearn = scikit-learn kutuphanesi, modeller buradan hazir geliyor
# ColumnTransformer: farkli sutunlara farkli islem uygular
from sklearn.compose import ColumnTransformer
# Topluluk modelleri: bircok agaci birlestirir
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
# Eksik degerleri doldurur
from sklearn.impute import SimpleImputer
# Lojistik Regresyon modeli
from sklearn.linear_model import LogisticRegression
# KNN modeli (en yakin komsular)
from sklearn.neighbors import KNeighborsClassifier
# Pipeline: islemleri siraya dizer
from sklearn.pipeline import Pipeline
# Yaziyi sayiya ceviren ve sayilari olcekleyen araclar
from sklearn.preprocessing import OneHotEncoder, StandardScaler
# Destek vektor makinesi (SVM)
from sklearn.svm import SVC
# Karar agaci
from sklearn.tree import DecisionTreeClassifier

# Rastgelelik tohumu. Sabit oldugu icin kod her calistiginda ayni sonuc cikar
RASTGELE = 42 

# Veriyi modele hazirlayan adimlari kurar
def on_isleme(sayisal, kategorik):
   
    # Sayisal sutunlar icin adimlar
    sayisal_hat = Pipeline([
        # Eksikleri ortanca (medyan) degerle doldur
        ("doldur", SimpleImputer(strategy="median")),
        # Ortalamayi 0, standart sapmayi 1 yap: yas ile saat ayni olcekte olsun
        ("olcekle", StandardScaler()),
    ])
    # Yazi sutunlari icin adimlar
    kategorik_hat = Pipeline([
        # Eksikleri en sik gorulen degerle doldur
        ("doldur", SimpleImputer(strategy="most_frequent")),
        # Her secenegi ayri 0/1 sutunu yap, bilinmeyen deger gelirse hata verme
        ("kodla", OneHotEncoder(handle_unknown="ignore")),
    ])
    # Iki grubu tek on isleme adiminda birlestir
    return ColumnTransformer([
        ("sayisal", sayisal_hat, sayisal),
        ("kategorik", kategorik_hat, kategorik),
    ])


# On isleme + model = tek hat. On isleme yalnizca egitim verisinden ogrenir, veri sizintisi olmaz
def hat_olustur(model, sayisal, kategorik):
    return Pipeline([
        ("on_isleme", on_isleme(sayisal, kategorik)),
        ("model", model),
    ])

# Model adi -> (model, denenecek ayarlar). GridSearchCV bu ayarlarin hepsini dener
# "model__C" yazimi: hattin "model" adimindaki C ayari demektir
MODELLER = {
    # 1) Lojistik Regresyon: ozellikleri agirliklandirip olasilik hesaplar
    "Lojistik Regresyon": (
        # En fazla 5000 adimda ogren
        LogisticRegression(max_iter=5000, random_state=RASTGELE),
        {
            # C kuculdukce model daha basit kalir
            "model__C": [0.01, 0.1, 1, 10],            
            # balanced: az olan sinifa daha cok onem ver
            "model__class_weight": [None, "balanced"],
        },
    ),
    # 2) KNN: yeni kisiye en cok benzeyen k kisiye bakar
    "KNN": (
        KNeighborsClassifier(),
        {
            # Kac komsuya bakilacak
            "model__n_neighbors": [3, 5, 9, 15, 25],   
            # Komsular esit mi sayilsin, yakin olan daha mi etkili olsun
            "model__weights": ["uniform", "distance"], 
        },
    ),
    # 3) SVM: iki sinifi en genis boslukla ayiran siniri bulur
    "SVM": (
        # probability=True: yalnizca sinif degil, olasilik da versin
        SVC(probability=True, random_state=RASTGELE),  
        {
            # Hataya verilen ceza
            "model__C": [0.1, 1, 10],
            # Sinirin ne kadar kivrimli olacagi
            "model__gamma": ["scale", 0.01, 0.1],    
            # Sinif agirligi
            "model__class_weight": [None, "balanced"],
        },
    ),
    # 4) Karar agaci: art arda evet/hayir sorulari sorar
    "Karar Agaci": (
        DecisionTreeClassifier(random_state=RASTGELE),
        {
            # Agacin en fazla derinligi (None = sinirsiz)
            "model__max_depth": [3, 5, 7, None],      
            # Bir yaprakta en az kac kisi kalmali
            "model__min_samples_leaf": [1, 5, 10],    
            # Sinif agirligi
            "model__class_weight": [None, "balanced"],
        },
    ),
    # 5) Random Forest: 300 farkli agacin ortalamasini alir, n_jobs=-1 tum cekirdekleri kullanir
    "Random Forest": (
        RandomForestClassifier(n_estimators=300, random_state=RASTGELE, n_jobs=-1),
        {
            # Agac derinligi
            "model__max_depth": [None, 6, 10],
            # Yapraktaki en az kisi
            "model__min_samples_leaf": [1, 3, 5],
            # Sinif agirligi
            "model__class_weight": [None, "balanced"],
        },
    ),
    # 6) Gradient Boosting: her yeni agac oncekilerin hatasini duzeltir
    "Gradient Boosting": (
        GradientBoostingClassifier(random_state=RASTGELE),
        {
            # Agac sayisi
            "model__n_estimators": [100, 300],        
            # Her agacin katki miktari
            "model__learning_rate": [0.03, 0.1],       
            # Agac derinligi
            "model__max_depth": [2, 3, 4],
        },
    ),
}

# Sonuc tablolarinda "Topluluk" diye isaretlenecek modeller
TOPLULUK_MODELLERI = ["Random Forest", "Gradient Boosting"]


# Dosya dogrudan calistirilirsa kisa bir deneme yapar
if __name__ == "__main__":
    # Uyarilari kapatmak icin
    import warnings
    # Ayar arama ve verileri katlara bolme araclari
    from sklearn.model_selection import GridSearchCV, StratifiedKFold
    # Kendi veri.py dosyamizdan
    from veri import derin_uyku_verisi

    # Ekrani dolduran uyarilari gizle
    warnings.filterwarnings("ignore")
    # Derin uyku verisini al
    X, y, s, k = derin_uyku_verisi()
    # Veriyi 5 parcaya bol, her parcada sinif orani ayni kalsin
    cv = StratifiedKFold(5, shuffle=True, random_state=RASTGELE)
    # Modelleri tek tek dolas
    for ad, (model, ayarlar) in MODELLER.items():
        # Butun ayarlari dene, olcut AUC
        arama = GridSearchCV(hat_olustur(model, s, k), ayarlar, cv=cv,
                             scoring="roc_auc", n_jobs=-1)
        # Aramayi calistir
        arama.fit(X, y)
        # En iyi sonucu yaz
        print(f"{ad:20s} en iyi AUC={arama.best_score_:.3f}  ayar={arama.best_params_}")
