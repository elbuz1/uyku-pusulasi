# BU DOSYA: Sonucu yazili rapora cevirir (Gemini veya sablon) ve PDF yapar.
# io: dosyayi bellekte tutmak icin
import io
# os: API anahtarini ortam degiskeninden okumak icin
import os
# re: metinde kalip aramak icin
import re
# Rapora tarih yazmak icin
from datetime import datetime
# Dosya yollari
from pathlib import Path
# <, & gibi isaretler PDF'i bozmasin diye
from xml.sax.saxutils import escape

# requests: internete istek gondermek icin
import requests

# Sureyi "5 saat 50 dk" yazan kendi fonksiyonumuz
from etkiler import sure_yaz

# Kullanilacak yapay zeka modeli; ortam degiskeniyle degistirilebilir
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
# Ilk model yanit vermezse denenecekler
YEDEK_MODELLER = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
# Google Gemini adresi, {} yerine model adi gelir
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"

# Raporun alti bolumu
BOLUMLER = ["ÖZET", "TAHMİN", "SONUCU ETKİLEYEN ETKENLER", "GÜNDELİK HAYATA OLASI ETKİLER",
            "ÖNERİLER", "UYARI VE SINIRLILIKLAR"]
# Her raporda gecen not
NEDENSELLIK_NOTU = ("SHAP katkı analizi: neden-sonuç değil, modelin dayandığı ilişkiler")

# Verideki Ingilizce degerlerin Turkcesi
CEVIRI = {"Yes": "Evet", "No": "Hayır", "Male": "Erkek", "Female": "Kadın",
          "Poor": "Kötü", "Fair": "Orta", "Good": "İyi"}
# Sure olarak yazilacak ozellikler ve ekleri
SURELER = {"Uyku süresi": "", "Ders çalışma süresi": "/gün", "Sosyal medya": "/gün", "Dizi/film": "/gün"}
# Diger ozelliklerin birimleri
BIRIM = {"Kafein": " mg", "Egzersiz": " gün/hafta",
         "Ruh sağlığı": "/10", "Alkol": " birim"}

# Yuzdenin ne anlama geldigi (karar 1 ise ilki, 0 ise ikincisi)
OLCU = {
    "derin_uyku": ("derin uykunuzun düşük olma olasılığı", "derin uykunuzun düşük olmama olasılığı"),
    "ogrenci": ("notunuzun 60'ın altında olma olasılığı", "notunuzun 60 ve üstünde olma olasılığı"),
}


# Bir degeri okunur yaziya cevirir
def okunur(ozellik, deger):
    # Yatis saati: 25.0 -> 01:00
    if ozellik == "Yatış saati":
        # Dakikaya cevir, 24 saati asarsa basa don
        dk = round(float(deger) * 60) % (24 * 60)
        return f"{dk // 60:02d}:{dk % 60:02d}"
    # Yaziysa Turkcesini bul
    if isinstance(deger, str):
        return CEVIRI.get(deger, deger)
    # Sureyse saat ve dakika yaz
    if ozellik in SURELER:
        return sure_yaz(deger) + SURELER[ozellik]
    # Devam oraniysa basina % koy
    if ozellik == "Derse devam":
        return f"%{deger:g}"
    # Digerlerinde sayinin yanina birimini ekle
    return f"{deger:g}{BIRIM.get(ozellik, '')}"


# Ekranda gosterilecek olasiligi secer
def goster(s, p=None):
    # p verilmediyse tahminin kendi olasiligi
    p = s["olasilik"] if p is None else p
    # Karar 0 ise olumlu sonucun olasiligini goster
    return p if s["karar"] == 1 else 1 - p


# 0.82 -> %82. Uc degerlerde kesin konusmamak icin >%99 ve <%1 yazar
def yuzde(p):
    return ">%99" if p > 0.99 else "<%1" if p < 0.01 else f"%{round(p * 100)}"


# Yapay zekaya verilecek bilgi metnini hazirlar
def analiz_metni(veri, s):
    # Yuzdenin anlami
    olcu = OLCU[veri][0 if s["karar"] else 1]
    # Metnin satirlari
    satir = ["[1] MODELİN TAHMİNİ", f"Sonuç: {s['mesaj']}",
             f"Gösterilen yüzdenin anlamı: {olcu}"]
    # Olasilik %50'den kucuk ama uyari sinirinin ustundeyse acikla
    if s["karar"] == 1 and s["olasilik"] < 0.5:
        satir.append(f"Not: Olasılık %50'nin altında, ancak modelin uyarı sınırı olan "
                     f"%{s['esik'] * 100:.0f} değerinin üstünde olduğu için uyarı verildi.")
    # Uyarilari ekle
    satir += [f"Uyarı: {u}" for u in s["uyarilar"]]
    # SHAP bolumunun basligi
    satir += ["", f"[2] NEDENSELLİK ANALİZİ ({NEDENSELLIK_NOTU})", "Etkenler (güçlüden zayıfa):"]
    # Her etkeni yonuyle yaz
    for e in s["etkenler"]:
        # SHAP artiysa risk yukselir
        yon = "olumsuz yönde" if e["shap"] > 0 else "olumlu yönde"
        satir.append(f"- {e['ozellik']} = {okunur(e['ozellik'], e['deger'])}: {yon} (katkı {e['shap']:+.3f})")
    # Senaryolar bolumu
    satir.append("Tek bir alışkanlık değişseydi aynı olasılık:")
    # Iyilestiren senaryolari al
    iyi = iyilestiren(s)
    satir += [f"- {x['senaryo']}: {yuzde(goster(s))} -> {yuzde(goster(s, x['yeni_olasilik']))}"
              for x in iyi] or ["- Belirgin iyileşme öngören bir değişiklik bulunmadı."]
    # Olasi etkiler bolumu
    satir += ["", "[EK] Literatüre dayalı olası gündelik etkiler:"]
    satir += [f"- {e['baslik']}: {e['aciklama']}" for e in s["etkiler"]]
    # Satirlari alt alta birlestir
    return "\n".join(satir)


# Olasiligi 1 puandan fazla dusuren ilk 5 senaryo
def iyilestiren(s):
    return [x for x in s["senaryolar"] if x["fark"] < -0.01][:5]


# Yapay zekaya verilen kurallar. Sayi uydurmamasi ve tani koymamasi burada istenir
TALIMAT = f"""Sen uyku ve yaşam tarzı konusunda sade dille yazan bir rapor yazarısın.
Sana bir makine öğrenmesi modelinin tahmini ve nedensellik analizi (SHAP + senaryolar) verilecek.
Bunları yorumlayarak kullanıcıya "siz" diye hitap eden Türkçe bir rapor yaz.

Kurallar:
- Tam olarak şu numaralı başlıkları, büyük harfle ve tek başına satırda kullan:
{chr(10).join(f"{i}. {b}" for i, b in enumerate(BOLUMLER, 1))}
- Yalnızca verilen bilgileri ve sayıları kullan. Yeni sayı, yüzde, kaynak veya çalışma uydurma.
- SHAP katkı sayılarını yazma; etkinin yönünü ve göreli gücünü günlük dille anlat.
- Neden-sonuç iddia etme: "ilişkili", "etkili görünüyor", "olabilir" de.
- ÖZET bölümünün ilk cümlesinde tahmini ve olasılığını yaz.
- Olumsuz ve olumlu yönde etkileyen etkenleri birbirine karıştırma, yönü verildiği gibi aktar.
- ÖNERİLER bölümünde yalnızca verilen senaryolarda olasılığı iyileştiren değişiklikleri öner.
- Tanı koyma, ilaç veya tedavi önerme. Son bölümde bunun tıbbi tanı olmadığını belirt.
- Markdown kullanma. Listelerde satır başına "- " koy. Toplam 300-450 kelime yaz."""


# Gemini'ye istek gonderip rapor metnini alir
def gemini_rapor(analiz, grup, anahtar, model=GEMINI_MODEL):
    # Kullanici grubu ve analiz metni
    kullanici = f"Kullanıcı grubu: {grup}\n\n{analiz}"
    # Istegi gonder
    r = requests.post(
        GEMINI_URL.format(model),
        # Anahtar kodda yazmaz, disaridan gelir
        headers={"x-goog-api-key": anahtar},
        # Kurallar, soru ve en uzun yanit siniri
        json={"systemInstruction": {"parts": [{"text": TALIMAT}]},
              "contents": [{"role": "user", "parts": [{"text": kullanici}]}],
              "generationConfig": {"maxOutputTokens": 8192}},
        # 35 saniyede yanit gelmezse vazgec
        timeout=35)
    # Hata kodu geldiyse hata firlat
    r.raise_for_status()
    # Ilk yaniti al, yoksa bos sozluk
    aday = (r.json().get("candidates") or [{}])[0]
    # Yanit parcalarini birlestir, modelin dusunme notlarini atla
    metin = "".join(p.get("text", "") for p in aday.get("content", {}).get("parts", [])
                    if not p.get("thought"))
    # Kalin yazi ve baslik isaretlerini temizle
    metin = re.sub(r"\*\*|^#+\s*", "", metin, flags=re.M).strip()
    # Yanit yarim kaldiysa veya bolum eksikse kabul etme
    if aday.get("finishReason") != "STOP" or not all(b in metin for b in BOLUMLER):
        raise ValueError("eksik yanıt")
    # Temiz metni ver
    return metin


# Internet veya anahtar yoksa raporu hazir cumlelerle yazar
def sablon_rapor(veri, s):
    # Sonuc olumsuz mu
    kotu = s["karar"] == 1
    # Ilk alti etkenden olumsuz olanlar
    olumsuz = [e for e in s["etkenler"][:6] if e["shap"] > 0]
    # Olumlu olanlar
    olumlu = [e for e in s["etkenler"][:6] if e["shap"] < 0]

    # Etkenleri madde madde yazar
    def liste(etkenler):
        return [f"- {e['ozellik']} ({okunur(e['ozellik'], e['deger'])})" for e in etkenler]

    # Her bolum icin bos liste
    b = {ad: [] for ad in BOLUMLER}
    # Ozet bolumu
    b["ÖZET"] = [f"Verdiğiniz bilgilere göre {s['mesaj']}. " +
                 ("Alışkanlıklarınız bu sonucun daha sık görüldüğü bir profile benziyor."
                  if kotu else "Alışkanlıklarınız genel olarak olumlu bir profile benziyor.")]
    # Tahmin bolumu
    b["TAHMİN"] = [f"Yüzde, {OLCU[veri][0 if kotu else 1]} anlamına gelir."]
    # %50'nin altindaki uyariyi acikla
    if kotu and s["olasilik"] < 0.5:
        b["TAHMİN"].append(f"Olasılık %50'nin altında olsa da modelin uyarı sınırı olan "
                           f"%{s['esik'] * 100:.0f} değerinin üstünde olduğu için uyarı verilmiştir.")
    # Aralik disi deger uyarilari
    b["TAHMİN"] += s["uyarilar"]
    # Etkenler bolumune kisa ad ver
    e = b["SONUCU ETKİLEYEN ETKENLER"]
    e.append(f"Nedensellik analizi ({NEDENSELLIK_NOTU}):")
    # Olumsuz etkenler varsa yaz
    if olumsuz:
        e += ["Sonucu olumsuz yönde etkileyenler:"] + liste(olumsuz)
    # Olumlu etkenler varsa yaz
    if olumlu:
        e += ["Sonucu olumlu yönde etkileyenler:"] + liste(olumlu)
    # Gunluk hayat bolumu
    b["GÜNDELİK HAYATA OLASI ETKİLER"] = [f"- {x['baslik']}: {x['aciklama']}" for x in s["etkiler"]]
    # Iyilestiren senaryolar
    iyi = iyilestiren(s)
    # Varsa oneri olarak yaz
    if iyi:
        b["ÖNERİLER"] = [f"Tek bir alışkanlığınız değişseydi {OLCU[veri][0 if kotu else 1]} "
                         "şöyle değişirdi:"]
        b["ÖNERİLER"] += [f"- {x['senaryo']}: {yuzde(goster(s))} yerine "
                          f"{yuzde(goster(s, x['yeni_olasilik']))}" for x in iyi]
    # Yoksa bunu soyle
    else:
        b["ÖNERİLER"] = ["Belirgin bir iyileşme öngören tek bir değişiklik bulunmadı. "
                         "Mevcut düzeninizi koruyabilirsiniz."]
    # Uyari bolumu
    b["UYARI VE SINIRLILIKLAR"] = [
        "Bu rapor tıbbi tanı değildir. Sonuçlar veride görülen ilişkileri gösterir, kesin neden-sonuç "
        "anlamına gelmez. Modelin eğitildiği veri büyük olasılıkla sentetiktir. Şikâyetleriniz "
        "sürüyorsa bir uzmana danışın."]
    # Bolumleri numaralandirip birlestir
    return "\n\n".join(f"{i}. {ad}\n" + "\n".join(b[ad]) for i, ad in enumerate(BOLUMLER, 1))


# Once yapay zekayi dener, olmazsa sablona gecer
def rapor_uret(veri, s, grup):
    # Anahtari ortam degiskeninden oku
    anahtar = os.environ.get("GEMINI_API_KEY", "").strip()
    # Anahtar yoksa nedenini not et
    if not anahtar:
        neden = "yapay zekâ anahtarı tanımlı değil"
    # Bilgi metnini hazirla
    analiz = analiz_metni(veri, s)
    # Anahtar varsa modelleri sirayla dene
    for model in [GEMINI_MODEL] + YEDEK_MODELLER if anahtar else []:
        # try: hata cikarsa program durmasin, asagidaki except calissin
        try:
            return {"metin": gemini_rapor(analiz, grup, anahtar, model), "kaynak": "ai",
                    "aciklama": f"Yapay zekâ ile üretildi (Google {model})"}
        # Sunucu hata kodu verdiyse
        except requests.HTTPError as h:
            kod = h.response.status_code
            # Hata kodunu anlasilir yaziya cevir
            neden = {429: "ücretsiz kullanım kotası doldu", 400: "yapay zekâ isteği veya anahtarı geçersiz",
                     401: "yapay zekâ anahtarı geçersiz", 403: "yapay zekâ anahtarı geçersiz"
                     }.get(kod, f"yapay zekâ servisi hata verdi ({kod})")
        # Internet yoksa veya sure dolduysa
        except requests.RequestException:
            neden = "yapay zekâ servisine ulaşılamadı"
        # Yanit eksikse
        except ValueError:
            neden = "yapay zekâ yanıtı eksik geldi"
    # Hicbiri olmadiysa sablon raporu ver
    return {"metin": sablon_rapor(veri, s), "kaynak": "sablon",
            "aciklama": f"Şablonla üretildi ({neden})"}


# "1. OZET" gibi baslik satirlarini taniyan kalip
BASLIK_DESENI = re.compile(r"^\d+\.\s+[A-ZÇĞİÖŞÜ ,]+$")


# Rapor metninden PDF uretir
def pdf_olustur(baslik, mesaj, girdiler, metin, aciklama):
    # matplotlib'i yalnizca yazi tipi dosyasi icin kullaniyoruz
    import matplotlib
    # reportlab: PDF olusturma kutuphanesi
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    # matplotlib ile gelen yazi tiplerinin klasoru
    ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    # DejaVu yazi tipi: Turkce harfler dogru ciksin
    pdfmetrics.registerFont(TTFont("DejaVu", str(ttf / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(ttf / "DejaVuSans-Bold.ttf")))
    # Renkler
    koyu, soluk = colors.HexColor("#1d2440"), colors.HexColor("#5b6480")
    # Yazi bicimleri: normal metin
    govde = ParagraphStyle("govde", fontName="DejaVu", fontSize=9.5, leading=14.5, textColor=koyu)
    # parent: normal metnin ayarlarini devral, farklari yaz
    kucuk = ParagraphStyle("kucuk", parent=govde, fontSize=8, leading=11, textColor=soluk)
    # Buyuk baslik
    h1 = ParagraphStyle("h1", parent=govde, fontName="DejaVu-Bold", fontSize=17, leading=22)
    # Ara baslik
    h2 = ParagraphStyle("h2", parent=govde, fontName="DejaVu-Bold", fontSize=11, leading=15,
                        spaceBefore=10, spaceAfter=3, keepWithNext=1)
    # Sonuc cumlesi
    vurgu = ParagraphStyle("vurgu", parent=h2, fontSize=12.5, leading=17,
                           textColor=colors.HexColor("#5b4bd6"))
    # Madde isaretli satir
    madde = ParagraphStyle("madde", parent=govde, leftIndent=12, bulletIndent=2)

    # PDF'in icindekiler sirayla bu listeye konur
    icerik = [Paragraph("Uyku Pusulası", h1), Paragraph(escape(baslik), govde),
              Paragraph(datetime.now().strftime("%d.%m.%Y %H:%M") + "  ·  " + escape(aciklama), kucuk),
              Spacer(1, 6), Paragraph(escape(mesaj), vurgu), Paragraph("Girdiğiniz bilgiler", h2)]
    # Girilen her bilgi bir hucre
    hucre = [Paragraph(f"{escape(str(a))}: <font name='DejaVu-Bold'>{escape(str(d))}</font>", govde)
             for a, d in girdiler]
    # Sayi tekse iki sutun dolsun diye bos hucre ekle
    if len(hucre) % 2:
        hucre.append("")
    # Iki sutunlu tablo
    tablo = Table([hucre[i:i + 2] for i in range(0, len(hucre), 2)], colWidths=[8.4 * cm] * 2)
    # Tablonun arka plani ve bosluklari
    tablo.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3f4fa")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 3),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    # Tabloyu ekle
    icerik += [tablo, Spacer(1, 6)]
    # Rapor metnini satir satir dolas
    for satir in metin.splitlines():
        # Bastaki ve sondaki bosluklari sil
        satir = satir.strip()
        # Bos satiri atla
        if not satir:
            continue
        # Basliksa baslik bicimiyle ekle
        if BASLIK_DESENI.match(satir):
            icerik.append(Paragraph(escape(satir), h2))
        # Maddeyse madde isaretiyle ekle
        elif satir.startswith(("- ", "• ")):
            icerik.append(Paragraph(escape(satir[2:]), madde, bulletText="•"))
        # Degilse normal paragraf
        else:
            icerik.append(Paragraph(escape(satir), govde))

    # Her sayfanin altina not ve sayfa numarasi yazar
    def alt_bilgi(tuval, belge):
        tuval.setFont("DejaVu", 7.5)
        tuval.setFillColor(soluk)
        tuval.drawString(2 * cm, 1.2 * cm, "Bu rapor tıbbi tanı değildir; ilişkileri gösterir, neden-sonuç kanıtı sunmaz.")
        tuval.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(belge.page))

    # PDF'i diske degil bellege yaz
    tampon = io.BytesIO()
    # Sayfa boyutu ve kenar bosluklariyla PDF'i olustur
    SimpleDocTemplate(tampon, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=2 * cm, title="Uyku Pusulası Raporu"
                      ).build(icerik, onFirstPage=alt_bilgi, onLaterPages=alt_bilgi)
    # PDF'in baytlarini ver
    return tampon.getvalue()
