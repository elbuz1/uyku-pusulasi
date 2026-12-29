# BU DOSYA: Tahmine gore kullaniciya gosterilecek "gunluk hayata etki" metinlerini secer.
# Buradaki kurallar elle yazilmistir, makine ogrenmesi degildir. Dis kutuphane kullanmaz.
# Kullanicinin secebilecegi gruplar
GRUPLAR = ("Lise öğrencisi", "Üniversite öğrencisi", "Çalışan", "Diğer")

# Her grup icin (konu, bulgu, kaynak) bilgisi
LITERATUR = {
    "Lise öğrencisi": [
        ("Okul başarısı", "Çocuk ve ergenlerde uyku kalitesi, uyku süresi ve gün içi uykululuk okul "
         "başarısıyla ilişkili bulunmuştur; en belirgin ilişki gün içi uykululuktadır.",
         "Dewald vd., 2010"),
    ],
    "Üniversite öğrencisi": [
        ("Stres", "Üniversite öğrencilerinde kötü uyku kalitesi ile stres arasında orta düzeyde "
         "bir ilişki gözlenmiştir.", "Gardani vd., 2022"),
        ("Ders başarısı", "Bu projenin öğrenci modelinde uyku süresi anlamlı bir etken çıkmıştır; "
         "ancak sınav notunu en çok belirleyen etken ders çalışma süresidir.", "Bu proje"),
    ],
    "Çalışan": [
        ("İş performansı", "Uyku ile iş performansı arasında pozitif bir ilişki vardır; ilişkinin "
         "gücü performansın türüne ve uykunun nasıl ölçüldüğüne göre değişir.",
         "Henderson ve Horan, 2021"),
    ],
    "Diğer": [
        ("Derin uyku", "Derin (yavaş dalga) uyku; bellek pekiştirme ve vücudun toparlanmasıyla "
         "ilişkilendirilen uyku evresidir.", "Genel bilgi"),
    ],
}


# 5.83 gibi bir sayiyi "5 saat 50 dk" yazisina cevirir
def sure_yaz(saat):
    # Saati dakikaya cevir
    dakika = round(float(saat) * 60)
    # // tam bolum (saat), % kalan (dakika)
    s, dk = dakika // 60, dakika % 60
    # Dakika yoksa yalnizca saat
    if dk == 0:
        return f"{s} saat"
    # Saat yoksa yalnizca dakika
    if s == 0:
        return f"{dk} dk"
    # Ikisi de varsa
    return f"{s} saat {dk} dk"


# Tek bir etkiyi sozluk yapar, ayni uc anahtari tekrar tekrar yazmayalim diye
def _etki(seviye, baslik, aciklama):
    return {"seviye": seviye, "baslik": baslik, "aciklama": aciklama}


# Derin uyku tahmini icin etkileri secer
def etkiler_uyku(karar, girdi, grup):
    # Uyku suresi ve yatis saati
    sure, yatis = girdi["Sleep duration"], girdi["Yatis saati"]
    # Kafein miktari
    kafein = girdi["Caffeine consumption"]
    # Secilen etkiler bu listede birikir
    m = []
    # karar 1 ise derin uyku dusuk cikmistir
    if karar == 1:
        # Listeye yorgunluk etkisini ekle
        m.append(_etki("risk", "Gün içi uyku hali ve yorgunluk",
                       "Derin uyku vücudun toparlandığı evredir. Yetersiz kaldığında sabah dinlenmemiş "
                       "uyanma, gün içinde esneme ve halsizlik görülebilir."))
        # Kullanicinin grubuna uygun cumleyi sec
        odak = {"Lise öğrencisi": "Derste ve sınavlarda",
                "Üniversite öğrencisi": "Derste ve ders çalışırken",
                "Çalışan": "İş yerinde, özellikle uzun toplantı ve ekran başında",
                "Diğer": "Gün içinde"}[grup]
        # Dikkat etkisi
        m.append(_etki("risk", "Dikkat ve odaklanma güçlüğü",
                       f"{odak} dikkatinizi uzun süre toplamakta zorlanabilirsiniz."))
        # Hafiza etkisi
        m.append(_etki("risk", "Hafıza ve öğrenme",
                       "Derin uyku, gün içinde öğrenilenlerin pekiştirilmesiyle ilişkilendirilir. "
                       "Yeni bilgileri hatırlamakta zorlanabilirsiniz."))
        # Ruh hali etkisi
        m.append(_etki("risk", "Ruh hali ve stres",
                       "Kötü uyku; sinirlilik, sabırsızlık ve stresin artmasıyla ilişkilidir."))
        # Calisanlara veya 6 saatten az uyuyanlara tepki suresi uyarisi
        if grup == "Çalışan" or sure < 6:
            m.append(_etki("risk", "Tepki süresinde yavaşlama",
                           "Uykusuzluk tepki süresini uzatabilir. Araç kullanırken ekstra dikkatli olun."))
    # 7 saatten az uyuduysa
    if sure < 7:
        m.append(_etki("hafif", "Az uyku",
                       f"{sure_yaz(sure)} uyumuşsunuz. Yetişkinler için genellikle en az 7 saat önerilir; "
                       "daha az uyumak gün içi uykululukla ilişkilidir."))
    # Alkol 2 ve ustuyse
    if girdi["Alcohol consumption"] >= 2:
        m.append(_etki("hafif", "Bölünmüş uyku",
                       "Alkol uykuya dalmayı kolaylaştırsa da gecenin ikinci yarısında uykuyu bölebilir; "
                       "sabah yorgun uyanmanıza yol açabilir."))
    # Kafein 200 mg ve ustuyse
    if kafein >= 200:
        m.append(_etki("hafif", "Uykuya dalma güçlüğü",
                       f"Yaklaşık {kafein:.0f} mg kafein almışsınız. Özellikle öğleden sonra alınan "
                       "kafein uykuya dalmayı geciktirebilir."))
    # Sigara iciyorsa
    if girdi["Smoking status"] == "Yes":
        m.append(_etki("hafif", "Nikotinin uyarıcı etkisi",
                       "Nikotin uyarıcı bir maddedir; uykuya dalmayı zorlaştırabilir ve uykuyu hafifletebilir."))
    # Yatis 01:00 veya sonrasiysa (25 = 01:00)
    if yatis >= 25:
        m.append(_etki("hafif", "Geç yatma",
                       "Gece 01:00'den sonra yatmak, erken kalkmanız gereken günlerde uykunuzu kısaltabilir "
                       "ve sabahları zorlanmanıza neden olabilir."))
    # Haftada en fazla 1 gun egzersiz yapiyorsa
    if girdi["Exercise frequency"] <= 1:
        m.append(_etki("hafif", "Az hareket",
                       "Düzenli fiziksel aktivite daha derin ve dinlendirici uykuyla ilişkilendirilir."))
    # Liste bossa olumlu mesaj ver
    return m or [_etki("iyi", "Gün boyu enerjik kalmanız muhtemel",
                       "Uyku düzeniniz ve alışkanlıklarınız, gün içinde dinlenmiş ve odaklı "
                       "olmanızı destekleyen bir profile benziyor.")]


# Ders basarisi tahmini icin etkileri secer
def etkiler_ogrenci(karar, girdi, grup=None):
    # Uyku suresi
    uyku = girdi["sleep_hours"]
    # Bos liste
    m = []
    # 7 saatten az uyuyorsa
    if uyku < 7:
        # 6 saatten azsa "risk", degilse "hafif"
        m.append(_etki("risk" if uyku < 6 else "hafif", "Gün içi uyku hali",
                       f"Günde {sure_yaz(uyku)} uyuyorsunuz. Bu, derslerde uykululuk ve "
                       "dikkat dağınıklığıyla ilişkilendirilir."))
        # Ogrenme etkisi
        m.append(_etki("hafif", "Öğrendiklerinizi hatırlama",
                       "Uyku, öğrenilen bilginin pekişmesinde rol oynar. Az uyku sınav performansını "
                       "zorlaştırabilir."))
    # Sosyal medya + dizi toplami 5 saat ve ustuyse
    if girdi["social_media_hours"] + girdi["netflix_hours"] >= 5:
        m.append(_etki("hafif", "Uzun ekran süresi",
                       "Günde 5 saati bulan ekran süresi hem ders çalışmaya ayrılan zamanı hem de "
                       "uykuyu azaltabilir."))
    # Ruh sagligi puani 4 veya altindaysa
    if girdi["mental_health_rating"] <= 4:
        m.append(_etki("risk", "Stres ve motivasyon",
                       "Ruh sağlığınızı düşük değerlendirdiniz. Bu durum uyku kalitesini ve derse "
                       "odaklanmayı olumsuz etkileyebilir; okulunuzun psikolojik danışmanlık birimine "
                       "başvurabilirsiniz."))
    # Model not 60'in altinda dediyse
    if karar == 1:
        m.append(_etki("risk", "Ders başarısı",
                       "Alışkanlıklarınız, notların daha düşük olduğu bir profile benziyor. Önerilerdeki "
                       "değişiklikler fark yaratabilir."))
    # Liste bossa olumlu mesaj ver
    return m or [_etki("iyi", "Derslerde dinç kalmanız muhtemel",
                       "Uyku ve çalışma düzeniniz derslerde dinç ve odaklı olmanızı destekliyor görünüyor.")]
