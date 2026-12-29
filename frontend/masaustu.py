# BU DOSYA: Kullanicinin gordugu pencere: formlar, dugmeler, sonuc kartlari, sekmeler.
# Hesap yapmaz; bilgileri API'ye gonderir, gelen yaniti gosterir.
# Programi kapatmak icin
import os
# Bos bir baglanti noktasi (port) bulmak icin
import socket
# Tahmin servisini ayri program olarak baslatmak icin
import subprocess
# Python'un kendi bilgileri
import sys
# Gecici klasorun yeri
import tempfile
# Bekleme ve sure
import time
# PDF adina tarih yazmak icin
from datetime import datetime
# Dosya yollari
from pathlib import Path

# API'ye istek gondermek icin
import requests
# matplotlib grafigini Qt penceresine yerlestirir
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
# PySide6 = Qt arayuz kutuphanesi. QtCore: sinyal, zamanlayici, is parcacigi
from PySide6.QtCore import QEvent, QObject, QRectF, Qt, QThread, QTime, QTimer, Signal
# QtGui: cizim, renk, yazi tipi
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
# QtWidgets: dugme, kutu, liste gibi hazir parcalar
from PySide6.QtWidgets import (QAbstractSpinBox, QApplication, QButtonGroup, QComboBox, QFileDialog, QFrame,
                               QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                               QPlainTextEdit, QPushButton, QScrollArea, QSlider, QSpinBox,
                               QStackedWidget, QTabWidget, QTimeEdit, QVBoxLayout, QWidget)

# Kendi grafikler.py dosyamiz
import grafikler

# Ana klasor
PROJE = Path(__file__).resolve().parent.parent
# api.py'deki SURUM ile ayni olmali
API_SURUM = "2.1"
# Ilk bakilacak port
VARSAYILAN_PORT = 8000
# Servisin mesajlarinin yazildigi dosya
GUNLUK = Path(tempfile.gettempdir()) / "uyku_pusulasi_gunluk.txt"

# Butun renkler tek yerde, ad vererek kullaniyoruz
RENK = {
    "zemin": "#0b1020", "kart": "#131a2e", "kenar": "#222b47", "girdi": "#1b2440",
    "metin": "#e8ebf7", "ikincil": "#a3abc6", "soluk": "#8790b0", "vurgu": "#8b7cf6",
    "vurgu2": "#5ec8f2", "buton2": "#5b6ef0", "oneri": "#1a2342", "halka": "#232c4a",
    "iyi": "#34d399", "kotu": "#f87171",
}

# Gorunum kurallari (web'deki CSS'e benzer). %(metin)s gibi yerlere RENK degerleri gelir
# # ile baslayan adlar, parcaya verdigimiz objectName'dir
STIL = """
* { font-family: 'Segoe UI'; font-size: 14px; color: %(metin)s; }
QMainWindow, QWidget#sayfa, QWidget#govde, QScrollArea, QStackedWidget { background: %(zemin)s; border: none; }
QLabel { background: transparent; }
QFrame#kart { background: %(kart)s; border: 1px solid %(kenar)s; border-radius: 16px; }
QLabel#uygulama { font-size: 28px; font-weight: 800; color: %(vurgu)s; }
QLabel#kartBaslik { font-size: 16px; font-weight: 650; }
QLabel#kartAlt, QLabel#not { color: %(soluk)s; font-size: 13px; }
QLabel#etiket, QLabel#aciklama { color: %(ikincil)s; }
QLabel#mesaj { font-size: 22px; font-weight: 700; }
QLabel#buyuk { font-size: 26px; font-weight: 700; }
QTabWidget::pane { border: none; }
QTabBar { background: %(zemin)s; }
QTabBar::tab { background: transparent; color: %(ikincil)s; padding: 10px 18px; border-bottom: 3px solid transparent; }
QTabBar::tab:selected { color: %(metin)s; border-bottom: 3px solid %(vurgu)s; }
QTabBar::tab:hover { color: %(metin)s; }
QSpinBox, QTimeEdit, QComboBox { background: %(girdi)s; border: 1px solid %(kenar)s; border-radius: 10px;
  padding: 7px 10px; min-height: 22px; }
QSpinBox:focus, QTimeEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border: 1px solid %(vurgu)s; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow, QSpinBox::down-arrow, QTimeEdit::down-arrow { image: url(%(simge)s/ok_asagi.png); width: 14px; height: 14px; }
QSpinBox::up-arrow, QTimeEdit::up-arrow { image: url(%(simge)s/ok_yukari.png); width: 14px; height: 14px; }
QSpinBox::up-button, QTimeEdit::up-button { subcontrol-position: top right; border: none; background: transparent; width: 26px; margin-top: 3px; }
QSpinBox::down-button, QTimeEdit::down-button { subcontrol-position: bottom right; border: none; background: transparent; width: 26px; margin-bottom: 3px; }
QSpinBox::up-button:hover, QSpinBox::down-button:hover, QTimeEdit::up-button:hover, QTimeEdit::down-button:hover { background: %(halka)s; border-radius: 5px; }
QComboBox QAbstractItemView { background: %(girdi)s; border: 1px solid %(kenar)s; selection-background-color: %(vurgu)s; }
QPushButton { background: %(girdi)s; border: 1px solid %(kenar)s; border-radius: 10px; padding: 8px 16px; }
QPushButton:hover { border-color: %(vurgu)s; }
QPushButton:focus { border-color: %(vurgu2)s; }
QPushButton:checked { background: %(vurgu)s; border-color: %(vurgu)s; color: #0b1020; font-weight: 650; }
QPushButton:disabled { color: %(soluk)s; }
QPushButton#ana { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7565ee, stop:1 %(buton2)s);
  border: 1px solid transparent; border-radius: 13px; padding: 13px 22px; font-weight: 650; color: white; }
QPushButton#ana:hover, QPushButton#ana:focus { border-color: %(metin)s; }
QPushButton#ana:disabled { background: %(girdi)s; color: %(soluk)s; }
QPushButton#acilir { background: transparent; border: none; text-align: left; color: %(ikincil)s; padding: 4px 0; }
QPushButton#acilir:hover, QPushButton#acilir:focus { color: %(metin)s; text-decoration: underline; }
QPushButton#acilir:checked { background: transparent; color: %(metin)s; font-weight: 400; }
QPlainTextEdit { background: %(girdi)s; border: 1px solid %(kenar)s; border-radius: 12px; padding: 10px;
  selection-background-color: %(vurgu)s; }
QSlider { min-height: 24px; }
QSlider::groove:horizontal { height: 6px; background: %(halka)s; border-radius: 3px; }
QSlider::sub-page:horizontal { background: %(vurgu)s; border-radius: 3px; }
QSlider::handle:horizontal { width: 18px; height: 18px; margin: -6px 0; border-radius: 9px; background: %(metin)s; }
QSlider::handle:horizontal:focus { background: %(vurgu2)s; }
QScrollBar:vertical { background: %(zemin)s; width: 12px; }
QScrollBar::handle:vertical { background: %(halka)s; border-radius: 5px; min-height: 40px; margin: 2px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QMessageBox { background: %(kart)s; }
""" % {**RENK, "simge": (Path(__file__).resolve().parent / "simgeler").as_posix()}

# Bir bardaktaki yaklasik kafein (mg)
KAFEIN = {"Türk kahvesi": 60, "Filtre kahve": 95, "Çay (bardak)": 35, "Enerji içeceği": 80}
# Alkol surgusundeki 0-5 degerlerinin yazilari
ALKOL = ["Hiç", "Çok az", "Az", "Orta", "Fazla", "Çok fazla"]
# Kullanici gruplari
GRUPLAR = ["Lise öğrencisi", "Üniversite öğrencisi", "Çalışan", "Diğer"]
# Ekrandaki Turkce ad -> modelin bekledigi deger
BESLENME = {"Kötü": "Poor", "Orta": "Fair", "İyi": "Good"}


# Arka plandaki tahmin servisini (API) yoneten sinif
class Servis:
    # Nesne olusunca ilk calisan fonksiyon
    def __init__(self):
        # self: bu nesneye ait bilgiler. Adres, calisan program ve gunluk dosyasi basta bos
        self.adres, self.surec, self.gunluk = None, None, None

    # Bu adreste bizim servisimiz calisiyor mu
    def _hazir(self, adres):
        try:
            # Surum numarasi ayniysa evet
            return requests.get(adres + "/saglik", timeout=2).json().get("surum") == API_SURUM
        # Yanit yoksa veya anlamsizsa hayir
        except (requests.RequestException, ValueError, AttributeError):
            return False

    # Servisi baslatir
    def baslat(self):
        # Once bilinen adrese bak
        adres = f"http://127.0.0.1:{VARSAYILAN_PORT}"
        # Zaten calisiyorsa onu kullan
        if self._hazir(adres):
            self.adres = adres
            return
        # Port 0 istenince Windows bos bir port verir
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        # Yeni adres
        adres = f"http://127.0.0.1:{port}"
        # Gunluk dosyasini ac
        self.gunluk = open(GUNLUK, "w", encoding="utf-8")
        # frozen: program .exe olarak mi calisiyor
        if getattr(sys, "frozen", False):
            # .exe ise kendini --servis ile bir kez daha ac
            komut = [sys.executable, "--servis", str(port)]
        else:
            # Degilse Python ile uvicorn'u baslat
            komut = [sys.executable, "-m", "uvicorn", "api:app", "--app-dir", str(PROJE / "backend"),
                     "--port", str(port)]
        # Ayri program olarak calistir, siyah konsol penceresi acma
        self.surec = subprocess.Popen(
            komut, cwd=PROJE, stdout=self.gunluk, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        # En fazla 90 saniye bekle
        son = time.time() + 90
        while time.time() < son:
            # Program kapandiysa bekleme
            if self.surec.poll() is not None:
                break
            # Hazirsa adresi sakla ve cik
            if self._hazir(adres):
                self.adres = adres
                return
            # Kisa bir ara verip yeniden sor
            time.sleep(0.4)
        # Olmadiysa anlasilir hata ver
        raise RuntimeError(f"Tahmin servisi başlatılamadı. Ayrıntı: {GUNLUK}")

    # API'ye istek gonderir, yaniti verir
    def iste(self, yol, govde=None, params=None, sure=30):
        # Gonderilecek bilgi yoksa GET
        if govde is None:
            r = requests.get(self.adres + yol, timeout=sure)
        # Varsa POST
        else:
            r = requests.post(self.adres + yol, json=govde, params=params, timeout=sure)
        # 422: form bilgisi kurala uymuyor
        if r.status_code == 422:
            raise ValueError("Girdiğiniz bilgilerden biri geçersiz görünüyor. Lütfen kontrol edin.")
        # Diger hatalar
        r.raise_for_status()
        # PDF ise bayt, degilse json yaniti
        return r.content if r.headers.get("content-type") == "application/pdf" else r.json()

    # Program kapaninca servisi de kapat
    def kapat(self):
        # Calisiyorsa durdur
        if self.surec and self.surec.poll() is None:
            self.surec.terminate()
        # Gunluk dosyasini kapat
        if self.gunluk:
            self.gunluk.close()


# Programda tek bir servis nesnesi var, herkes bunu kullanir
SERVIS = Servis()


# Istekleri arka planda yapar. QThread'den miras alir; boylece beklerken pencere donmaz
class Is(QThread):
    # Signal: "is bitti" haberi
    bitti = Signal(object)
    # "Hata oldu" haberi
    hata = Signal(str)
    # Calisan isler. Burada tutmazsak Python nesneyi is bitmeden silebilir
    _calisan = set()

    # fonk: yapilacak is, bitti ve hata: sonrasinda cagrilacak fonksiyonlar
    def __init__(self, fonk, bitti, hata):
        # QThread'in kendi kurulumunu calistir
        super().__init__()
        # Isi sakla
        self.fonk = fonk
        # Haberleri fonksiyonlara bagla
        self.bitti.connect(bitti)
        self.hata.connect(hata)
        # Listeye ekle
        Is._calisan.add(self)
        # Bitince listeden cikar
        self.finished.connect(lambda: Is._calisan.discard(self))
        # Baslat (Qt, run fonksiyonunu ayri is parcaciginda calistirir)
        self.start()

    # Arka planda calisan kisim
    def run(self):
        try:
            # Isi yap, sonucu haber ver
            self.bitti.emit(self.fonk())
        # Baglanti hatasi
        except requests.RequestException:
            self.hata.emit("Tahmin servisine şu anda ulaşılamıyor. Uygulamayı kapatıp yeniden açın.")
        # Diger beklenen hatalar
        except (ValueError, RuntimeError) as e:
            self.hata.emit(str(e))


# Yazi etiketi olusturur; ayni ayarlari her yerde tekrar yazmayalim diye
def yazi(metin, ad=None, renk=None, secilir=False):
    # Qt'nin yazi parcasi
    e = QLabel(metin)
    # Gelen metni duz yazi say
    e.setTextFormat(Qt.TextFormat.PlainText)
    # Uzun metin alt satira gecsin
    e.setWordWrap(True)
    # Ad verildiyse STIL'deki gorunumu alir
    if ad:
        e.setObjectName(ad)
    # Ozel renk
    if renk:
        e.setStyleSheet(f"color: {renk};")
    # Fareyle secilip kopyalanabilsin
    if secilir:
        e.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return e


# Yuvarlak koseli kutu. QFrame'in ozelliklerini miras alir, ustune baslik ekleriz
class Kart(QFrame):
    def __init__(self, baslik=None, alt=None):
        # QFrame'i kur ve ona "kart" adini ver
        super().__init__(objectName="kart")
        # Icine konanlar alt alta dizilsin
        self.ic = QVBoxLayout(self)
        # Ic bosluklar
        self.ic.setContentsMargins(22, 18, 22, 18)
        self.ic.setSpacing(10)
        # Baslik verildiyse ekle
        if baslik:
            self.ic.addWidget(yazi(baslik, "kartBaslik"))
        # Alt yazi verildiyse ekle
        if alt:
            self.ic.addWidget(yazi(alt, "kartAlt"))


# Sonuc yuzdesini gosteren halka. Qt'de haziri olmadigi icin kendimiz ciziyoruz
class Halka(QWidget):
    def __init__(self, oran, renk):
        super().__init__()
        # Orani ve rengi sakla, cizerken lazim olacak
        self.oran, self.renk = oran, renk
        # Sabit boyut
        self.setFixedSize(140, 140)
        # Ekran okuyucular icin aciklama
        self.setAccessibleName(f"Yüzde {round(oran * 100)}")

    # Qt, parca cizilecegi zaman bu fonksiyonu kendisi cagirir
    def paintEvent(self, _):
        # Cizim fircasi
        c = QPainter(self)
        # Kenarlar puruzsuz olsun
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Cizim alani
        alan = QRectF(10, 10, 120, 120)
        # Once soluk tam halka
        c.setPen(QPen(QColor(RENK["halka"]), 14))
        c.drawEllipse(alan)
        # Sonra renkli kisim
        c.setPen(QPen(QColor(self.renk), 14, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        # Qt aciyi 1/16 derece ile olcer; 90: tepeden basla, eksi: saat yonunde
        c.drawArc(alan, 90 * 16, -round(self.oran * 360 * 16))
        # Ortaya yuzdeyi yaz
        c.setPen(QColor(RENK["metin"]))
        f = QFont("Segoe UI"); f.setPixelSize(30); f.setBold(True); c.setFont(f)
        c.drawText(alan.adjusted(0, -8, 0, -8), Qt.AlignmentFlag.AlignCenter, yuzde(self.oran))
        # Altina "olasilik" yaz
        c.setPen(QColor(RENK["soluk"]))
        f.setPixelSize(12); f.setBold(False); c.setFont(f)
        c.drawText(alan.adjusted(0, 36, 0, 36), Qt.AlignmentFlag.AlignCenter, "olasılık")


# Etkenlerin yanindaki kucuk cubuk
class Cubuk(QWidget):
    def __init__(self, oran, renk):
        super().__init__()
        # Doluluk orani ve renk
        self.oran, self.renk = oran, renk
        self.setFixedSize(130, 10)

    # Cizim
    def paintEvent(self, _):
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        c.setPen(Qt.PenStyle.NoPen)
        # Once soluk zemin, ustune renkli kisim (en az 8 piksel)
        for renk, en in ((RENK["halka"], 130), (self.renk, max(8, 130 * self.oran))):
            c.setBrush(QColor(renk))
            c.drawRoundedRect(QRectF(0, 1, en, 8), 4, 4)


# Sayfa kaydirilirken fare tekerlegi surgulerin degerini degistirmesin
class TekerlekSuzgeci(QObject):
    # Butun olaylar once buradan gecer
    def eventFilter(self, nesne, olay):
        # Tekerlek bir surgu veya kutunun uzerindeyse
        if olay.type() == QEvent.Type.Wheel and isinstance(nesne, (QSlider, QAbstractSpinBox, QComboBox)):
            # Parcaya verme, sayfa kaysin
            olay.ignore()
            return True
        # Diger olaylara karisma
        return False


# 0.82 -> %82
def yuzde(p):
    return ">%99" if p > 0.99 else "<%1" if p < 0.01 else f"%{round(p * 100)}"


# Etiketi ve degeri olan surgu
class Kaydirici(QWidget):
    # Deger degisince haber verir
    degisti = Signal()

    def __init__(self, etiket, en_az, en_cok, deger, adim=1.0, bicim=None):
        # Temel parcayi kur
        super().__init__()
        # Qt surgusu yalnizca tam sayi bilir; gercek degeri hesaplamak icin bunlari sakliyoruz
        self.en_az, self.adim = en_az, adim
        # Degerin nasil yazilacagi
        self.bicim = bicim or (lambda v: f"{v:g}")
        # Dis duzen: alt alta
        d = QVBoxLayout(self)
        d.setContentsMargins(0, 0, 0, 0)
        d.setSpacing(2)
        # Ust satir: etiket ve deger
        ust = QHBoxLayout()
        ust.addWidget(yazi(etiket, "etiket"), 1)
        # Degerin yazisi
        self.sayi = QLabel()
        ust.addWidget(self.sayi)
        d.addLayout(ust)
        # Qt'nin yatay surgusu
        self.k = QSlider(Qt.Orientation.Horizontal)
        # Kac adim olacagi
        self.k.setRange(0, round((en_cok - en_az) / adim))
        self.k.setPageStep(1)
        self.k.setAccessibleName(etiket)
        # Surgu oynayinca _yaz calissin
        self.k.valueChanged.connect(self._yaz)
        d.addWidget(self.k)
        # Baslangic degeri
        self.ayarla(deger)
        self._yaz()

    # Gercek degeri surgu adimina cevirip ayarlar
    def ayarla(self, deger):
        self.k.setValue(round((deger - self.en_az) / self.adim))

    # Surgu adimini gercek degere cevirip verir
    def deger(self):
        return self.en_az + self.k.value() * self.adim

    # Yaziyi gunceller ve haber verir
    def _yaz(self):
        self.sayi.setText(self.bicim(self.deger()))
        self.degisti.emit()


# Yan yana dugmelerden birini sectirir (Evet/Hayir gibi)
class Secim(QWidget):
    # Secim degisince haber verir
    degisti = Signal()

    def __init__(self, etiket, secenekler, secili):
        super().__init__()
        # Dis duzen
        d = QVBoxLayout(self)
        d.setContentsMargins(0, 0, 0, 0)
        d.setSpacing(4)
        d.addWidget(yazi(etiket, "etiket"))
        # Dugmeler yan yana
        sira = QHBoxLayout()
        sira.setSpacing(6)
        # Gruptaki dugmelerden yalnizca biri secili olabilir
        self.grup = QButtonGroup(self)
        # Her secenek icin bir dugme
        for s in secenekler:
            b = QPushButton(s)
            # Basili kalabilen dugme
            b.setCheckable(True)
            # Secilince yazi kalinlasir, sigmasi icin yer birak
            b.setMinimumWidth(8 * len(s) + 32)
            # Basta secili olan
            b.setChecked(s == secili)
            b.setAccessibleName(f"{etiket}: {s}")
            self.grup.addButton(b)
            sira.addWidget(b)
        sira.addStretch()
        d.addLayout(sira)
        # Tiklaninca haber ver
        self.grup.buttonClicked.connect(lambda _: self.degisti.emit())

    # Secili dugmenin yazisini verir
    def deger(self):
        return self.grup.checkedButton().text()

    # Secimi koddan degistirir
    def sec(self, secenek):
        for b in self.grup.buttons():
            if b.text() == secenek:
                b.setChecked(True)
        self.degisti.emit()


# Bir giris kutusunun ustune etiket koyar
def etiketli(etiket, arac):
    w = QWidget()
    d = QVBoxLayout(w)
    d.setContentsMargins(0, 0, 0, 0)
    d.setSpacing(4)
    d.addWidget(yazi(etiket, "etiket"))
    d.addWidget(arac)
    # Ekran okuyucular icin ad
    arac.setAccessibleName(etiket)
    return w


# Araclari kartin icine satir ve sutun halinde dizer
def izgara(kart, araclar, sutun):
    g = QGridLayout()
    g.setHorizontalSpacing(26)
    g.setVerticalSpacing(14)
    # i // sutun: satir, i % sutun: sutun numarasi
    for i, a in enumerate(araclar):
        g.addWidget(a, i // sutun, i % sutun, Qt.AlignmentFlag.AlignTop)
    # Sutunlar esit genislikte olsun
    for s in range(sutun):
        g.setColumnStretch(s, 1)
    # Karta ekle
    kart.ic.addLayout(g)


# Bir alanin icindekileri siler (yeni sonuc cizilmeden once)
def temizle(duzen):
    # Icinde bir sey kaldikca
    while duzen.count():
        # Ilkini cikar
        o = duzen.takeAt(0)
        # Parcaysa gizle ve sil
        if o.widget():
            o.widget().hide()
            o.widget().deleteLater()
        # Duzense onun icini de temizle
        elif o.layout():
            temizle(o.layout())


# Iki tahmin sekmesinin ORTAK sayfasi. Form farkli, sonuc kismi ayni;
# ortak kod burada bir kez yazilir, UykuSayfasi ve DersSayfasi bunu miras alir
class TahminSayfasi(QScrollArea):
    # Sonuc hazir haberi (Grafikler sekmesi dinler)
    sonuc_hazir = Signal(object)
    # "Grafikleri goster" dugmesi haberi
    grafik_istendi = Signal()
    # Asagidakileri alt siniflar doldurur
    veri = ""
    rozet = ("", "")
    olcu = ("", "")
    etki_baslik = ("", "")
    rapor_baslik = ""

    # Sayfayi kurar
    def __init__(self):
        # Kaydirilabilir alani kur
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Kaydirilacak icerik
        govde = QWidget(objectName="govde")
        dis = QHBoxLayout(govde)
        dis.setContentsMargins(24, 20, 24, 30)
        # Ortadaki sutun, cok genis ekranda en fazla 1100 piksel
        orta = QWidget(objectName="govde")
        orta.setMaximumWidth(1100)
        dis.addStretch(1)
        dis.addWidget(orta, 100)
        dis.addStretch(1)
        # Kartlarin alt alta dizildigi yer. self'e yazdik cunku baska fonksiyonlar da ekleme yapiyor
        self.ana = QVBoxLayout(orta)
        self.ana.setContentsMargins(0, 0, 0, 0)
        self.ana.setSpacing(16)
        # Form kartlarini ekle (hangi form oldugunu alt sinif belirler)
        self.formu_kur()
        # Gonder dugmesi
        self.dugme = QPushButton("Sonucumu göster", objectName="ana")
        # Tiklaninca gonder calissin
        self.dugme.clicked.connect(self.gonder)
        self.ana.addWidget(self.dugme)
        # Hata yazisinin yeri, basta gizli
        self.durum = yazi("", "not")
        self.durum.hide()
        self.ana.addWidget(self.durum)
        # Sonuc kartlarinin yeri
        self.sonuc_alani = QVBoxLayout()
        self.sonuc_alani.setSpacing(16)
        self.ana.addLayout(self.sonuc_alani)
        self.ana.addStretch()
        self.setWidget(govde)
        # Henuz sonuc yok
        self.girdi = self.sonuc = None
        # Deneme numarasi, gec gelen eski yanitlari ayirt etmek icin
        self.dene_no = 0
        # Surgu oynarken her adimda degil, durunca 250 ms sonra istek gonder
        self.zamanlayici = QTimer(self, singleShot=True, interval=250)
        self.zamanlayici.timeout.connect(self.dene_gonder)

    # Bos fonksiyonlar: her alt sinif kendine gore yazar
    def formu_kur(self): ...
    def girdi_oku(self): ...
    def grup_oku(self): ...
    def ozet(self): return ""
    def dene_araclari(self): ...
    def dene_girdisi(self): ...

    # "Sonucumu goster" dugmesine basilinca
    def gonder(self):
        # Formu oku
        girdi, grup = self.girdi_oku(), self.grup_oku()
        # Iki kez basilmasin
        self.dugme.setEnabled(False)
        self.dugme.setText("Hesaplanıyor...")
        self.durum.hide()

        # Yanit gelince calisir
        def tamam(s):
            # Bilgileri ve sonucu sakla
            self.girdi, self.grup, self.sonuc = girdi, grup, s
            self.dugme_ac()
            # Sonuc kartlarini ciz
            self.sonucu_ciz()

        # Istegi arka planda gonder
        Is(lambda: SERVIS.iste(f"/tahmin/{self.veri}", girdi, {"grup": grup}), tamam, self.hata)

    # Dugmeyi yeniden kullanilir yap
    def dugme_ac(self):
        self.dugme.setEnabled(True)
        self.dugme.setText("Sonucumu göster")

    # Hatayi kirmizi yaziyla goster
    def hata(self, metin):
        self.dugme_ac()
        self.durum.setText(metin)
        self.durum.setStyleSheet(f"color: {RENK['kotu']};")
        self.durum.show()

    # Gosterilecek olasilik
    def goster(self, p=None):
        # p verilmediyse ana sonuc
        p = self.sonuc["olasilik"] if p is None else p
        # Sonuc olumluysa olumlu olasiligi goster
        return p if self.sonuc["karar"] == 1 else 1 - p

    # Butun sonuc kartlarini cizer
    def sonucu_ciz(self):
        # Bekleyen denemeyi iptal et
        self.zamanlayici.stop()
        self.dene_no += 1
        # Eski kartlari sil
        temizle(self.sonuc_alani)
        # Uzun adi kisaltmak icin
        ekle = self.sonuc_alani.addWidget
        # Ilk kart: ana sonuc
        ilk = self.sonuc_karti()
        ekle(ilk)
        # Gunluk hayat etkileri
        ekle(self.etki_karti())
        # Iki kart yan yana
        yan = QHBoxLayout()
        yan.setSpacing(16)
        # Etkenler ve oneriler
        yan.addWidget(self.etken_karti(), 1)
        yan.addWidget(self.oneri_karti(), 1)
        self.sonuc_alani.addLayout(yan)
        # Kendiniz deneyin
        ekle(self.dene_karti())
        # AI raporu
        ekle(self.rapor_karti())
        # Kaynaklar
        ekle(self.literatur_karti())
        # Teknik ayrintilar
        ekle(self.teknik_karti())
        # Grafikler sekmesine haber ver
        self.sonuc_hazir.emit(self)
        # Sayfayi sonuca kaydir
        self.sonuca_kaydir()

    # Kartlar yerlesene kadar kaydirmayi birkac kez dener
    def sonuca_kaydir(self, deneme=20):
        cubuk, hedef = self.verticalScrollBar(), self.dugme.y() + 6
        cubuk.setValue(hedef)
        if cubuk.value() < hedef and deneme:
            QTimer.singleShot(50, lambda: self.sonuca_kaydir(deneme - 1))

    # Halkali ana sonuc karti
    def sonuc_karti(self):
        # Sonuc olumsuz mu
        s, kotu = self.sonuc, self.sonuc["karar"] == 1
        # Kotu kirmizi, iyi yesil
        renk = RENK["kotu"] if kotu else RENK["iyi"]
        # Bos kart
        k = Kart()
        sira = QHBoxLayout()
        sira.setSpacing(26)
        # Halkayi ekle
        sira.addWidget(Halka(self.goster(), renk))
        # Sag taraftaki yazilar
        sag = QVBoxLayout()
        sag.setSpacing(6)
        sag.addStretch()
        # Kisa sonuc
        sag.addWidget(yazi(self.rozet[1 if kotu else 0], renk=renk))
        # Sonuc cumlesi, ilk harfi buyuk
        sag.addWidget(yazi(s["mesaj"][0].upper() + s["mesaj"][1:], "mesaj", secilir=True))
        # Duruma gore aciklama
        sag.addWidget(yazi(
            "Alışkanlıklarınız, bu sonucun daha sık görüldüğü bir profile benziyor. Aşağıdaki "
            "öneriler size yol gösterebilir." if kotu else
            "Alışkanlıklarınız olumlu bir profile benziyor. Aşağıda sonucu etkileyenleri "
            "görebilirsiniz.", "aciklama"))
        # %50'nin altinda uyari verildiyse nedenini yaz
        if kotu and s["olasilik"] < 0.5:
            sag.addWidget(yazi(f"Olasılık %50'nin altında, ancak uyarı sınırı olan "
                               f"%{s['esik'] * 100:.0f} değerini geçtiği için dikkatinizi çekiyoruz.", "not"))
        # Aralik disi deger uyarilari
        for u in s["uyarilar"]:
            sag.addWidget(yazi("⚠ " + u, "not"))
        # Varsa kisa ozet
        if self.ozet():
            sag.addWidget(yazi(self.ozet(), "not"))
        # Grafiklere gecis dugmesi
        grafik_dugme = QPushButton("Grafikleri göster")
        grafik_dugme.clicked.connect(self.grafik_istendi)
        sag.addSpacing(6)
        sag.addWidget(grafik_dugme, alignment=Qt.AlignmentFlag.AlignLeft)
        sag.addStretch()
        sira.addLayout(sag, 1)
        k.ic.addLayout(sira)
        return k

    # Olasi etkileri kutucuklar halinde gosterir
    def etki_karti(self):
        # * isareti: ikili bilgiyi baslik ve alt yazi olarak ayirir
        k = Kart(*self.etki_baslik)
        # Iki sutunlu duzen
        g = QGridLayout()
        g.setSpacing(12)
        # Onem derecesine gore renk
        renkler = {"risk": RENK["kotu"], "hafif": RENK["vurgu"], "iyi": RENK["iyi"]}
        # Her etki bir kutu
        for i, e in enumerate(self.sonuc["etkiler"]):
            kutu = QFrame(objectName="etki")
            # Sol kenari renkli
            kutu.setStyleSheet(f"QFrame#etki {{background: {RENK['oneri']}; border-radius: 10px; "
                               f"border-left: 4px solid {renkler[e['seviye']]};}}")
            d = QVBoxLayout(kutu)
            d.setContentsMargins(16, 12, 14, 12)
            d.addWidget(yazi(e["baslik"], renk=RENK["metin"]))
            d.addWidget(yazi(e["aciklama"], "aciklama"))
            d.addStretch()
            # Yerine koy
            g.addWidget(kutu, i // 2, i % 2)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        k.ic.addLayout(g)
        k.ic.addWidget(yazi("Bunlar araştırmalarda uyku ile ilişkilendirilen olası etkilerdir, tanı "
                            "değildir. Şikâyetleriniz uzun süredir devam ediyorsa bir uzmana danışın.", "not"))
        return k

    # Sonucu en cok etkileyen alti bilgi
    def etken_karti(self):
        k = Kart("Sonucunuzu etkileyenler", "En etkili altı bilgi, etkisinin büyüklüğüne göre sıralı")
        # Ozellik -> okunur deger
        okunur = dict(map(tuple, self.sonuc["girdi_okunur"]))
        # Ilk alti etken
        etk = self.sonuc["etkenler"][:6]
        # En uzun cubuk en guclu etkene gore ayarlanir
        en_buyuk = max(abs(e["shap"]) for e in etk) or 1
        # Her etken bir satir
        for e in etk:
            # SHAP artiysa riski artiriyor
            olumsuz = e["shap"] > 0
            sira = QHBoxLayout()
            sol = QVBoxLayout()
            sol.setSpacing(0)
            sol.addWidget(yazi(f"{e['ozellik']}: {okunur[e['ozellik']]}"))
            sol.addWidget(yazi("olumsuz yönde etkiliyor" if olumsuz else "olumlu yönde etkiliyor", "not"))
            sira.addLayout(sol, 1)
            # Yanina cubuk koy
            sira.addWidget(Cubuk(abs(e["shap"]) / en_buyuk, RENK["kotu"] if olumsuz else RENK["vurgu2"]))
            k.ic.addLayout(sira)
        k.ic.addStretch()
        return k

    # Ise yarayan degisiklikler
    def oneri_karti(self):
        k = Kart("Size öneriler", "Tek bir alışkanlığınız değişseydi sonuç nasıl olurdu?")
        # Olasiligi 1 puandan fazla dusurenler, en cok 5
        iyi = [x for x in self.sonuc["senaryolar"] if x["fark"] < -0.01][:5]
        # Her oneri bir kutu
        for x in iyi:
            kutu = QFrame(objectName="oneri")
            kutu.setStyleSheet(f"QFrame#oneri {{background: {RENK['oneri']}; border-radius: 10px;}}")
            d = QHBoxLayout(kutu)
            d.setContentsMargins(14, 10, 14, 10)
            d.addWidget(yazi(x["senaryo"]), 1)
            # Eski -> yeni yuzde
            oran = QLabel(f"{yuzde(self.goster())} → {yuzde(self.goster(x['yeni_olasilik']))}")
            oran.setStyleSheet(f"color: {RENK['iyi']}; font-weight: 700;")
            d.addWidget(oran)
            k.ic.addWidget(kutu)
        # Oneri varsa aciklama ekle
        if iyi:
            k.ic.addWidget(yazi(f"Yüzdeler: {self.olcu[self.sonuc['karar']]}. Öneriler veriden öğrenilen "
                                "ilişkilere dayanır, kesin neden-sonuç anlamına gelmez.", "not"))
        # Yoksa bunu soyle
        else:
            k.ic.addWidget(yazi("Belirgin bir iyileşme öngören tek bir değişiklik bulunmadı. "
                                "Mevcut düzeninizi koruyabilirsiniz.", "aciklama"))
        k.ic.addStretch()
        return k

    # Kullanicinin degerleri oynatip sonucu izledigi kart
    def dene_karti(self):
        k = Kart("Kendiniz deneyin", "Bir alışkanlığı değiştirin, sonucun nasıl değiştiğini görün")
        # Surguleri alt siniftan al
        araclar = self.dene_araclari()
        izgara(k, araclar, len(araclar))
        # Her degisiklikte zamanlayiciyi yeniden baslat
        for a in araclar:
            a.degisti.connect(self.zamanlayici.start)
        # Su anki yuzde
        simdi = yuzde(self.goster())
        sira = QHBoxLayout()
        sira.setSpacing(50)
        # Yeni yuzdenin yazisi, sonra degisecegi icin sakla
        self.dene_yazi = yazi(simdi, "buyuk")
        for baslik, w in (("Şu an", yazi(simdi, "buyuk")), ("Değişiklikle", self.dene_yazi)):
            d = QVBoxLayout()
            d.setSpacing(0)
            d.addWidget(yazi(baslik, "etiket"))
            d.addWidget(w)
            sira.addLayout(d)
        self.dene_mesaj = yazi("Değişikliğin etkisini görmek için bir ayarı oynatın.", "aciklama")
        sira.addWidget(self.dene_mesaj, 1)
        k.ic.addLayout(sira)
        k.ic.addWidget(yazi(f"Yüzdeler: {self.olcu[self.sonuc['karar']]}.", "not"))
        return k

    # Degistirilen degerlerle yeni tahmin ister
    def dene_gonder(self):
        # Deneme numarasini artir
        self.dene_no += 1
        # Eski bilgilerin ustune yenilerini yaz
        no, girdi = self.dene_no, {**self.girdi, **self.dene_girdisi()}

        # Yanit gelince
        def tamam(s2):
            # Bu arada yeni deneme yapildiysa eski yaniti yok say
            if no != self.dene_no:
                return
            # Yeni yuzde
            sonra = self.goster(s2["olasilik"])
            # Kac puan degisti
            fark = round(sonra * 100) - round(self.goster() * 100)
            # Degisim olumlu mu
            iyi = fark < 0 if self.sonuc["karar"] == 1 else fark > 0
            # Yuzdeyi yaz
            self.dene_yazi.setText(yuzde(sonra) + (f"  ({fark:+d} puan)" if fark else ""))
            # Rengini sec
            renk = RENK["metin"] if not fark else RENK["iyi"] if iyi else RENK["kotu"]
            self.dene_yazi.setStyleSheet(f"color: {renk};")
            self.dene_mesaj.setText(s2["mesaj"][0].upper() + s2["mesaj"][1:])

        # Hata olursa
        def olmadi(m):
            if no == self.dene_no:
                self.dene_mesaj.setText(m)

        # Istegi arka planda gonder
        Is(lambda: SERVIS.iste(f"/tahmin/{self.veri}", girdi, {"grup": self.grup}), tamam, olmadi)

    # AI raporu karti
    def rapor_karti(self):
        k = Kart("AI raporu", "Tahmininizi ve etkenlerin analizini yorumlayan rapor. Metni "
                 "düzenleyebilir, PDF olarak kaydedebilirsiniz.")
        # Duzenlenebilir metin kutusu
        self.metin = QPlainTextEdit()
        self.metin.setPlaceholderText("Rapor burada görünecek.")
        self.metin.setAccessibleName("AI raporu metni")
        self.metin.setMinimumHeight(340)
        # Gizlilik notu
        self.rapor_durum = yazi("Rapor oluşturulurken, yapay zekâ bağlantısı tanımlıysa formdaki bilgiler "
                                "Google Gemini'ye gönderilir. Adınız istenmez ve gönderilmez.", "not")
        # Dugmeler
        self.rapor_dugme = QPushButton("Rapor oluştur", objectName="ana")
        self.pdf_dugme = QPushButton("PDF olarak kaydet")
        # Rapor olmadan PDF kaydedilemez
        self.pdf_dugme.setEnabled(False)
        # Tiklama baglantilari
        self.rapor_dugme.clicked.connect(self.rapor_iste)
        self.pdf_dugme.clicked.connect(self.pdf_iste)
        self.rapor_aciklama = ""
        sira = QHBoxLayout()
        sira.addWidget(self.rapor_dugme)
        sira.addWidget(self.pdf_dugme)
        sira.addStretch()
        k.ic.addLayout(sira)
        k.ic.addWidget(self.rapor_durum)
        k.ic.addWidget(self.metin)
        return k

    # Raporu ister
    def rapor_iste(self):
        # O anki kutuyu ve bilgileri tut
        kart, girdi, grup = self.metin, self.girdi, self.grup
        # Beklerken dugmeleri kapat
        self.rapor_dugme.setEnabled(False)
        self.pdf_dugme.setEnabled(False)
        self.rapor_durum.setText("Rapor hazırlanıyor, bu bir dakika kadar sürebilir...")

        # Rapor gelince
        def tamam(r):
            # Kullanici bu arada yeni sonuc aldiysa bu raporu yok say
            if kart is not self.metin:
                return
            # Metni kutuya yaz
            self.metin.setPlainText(r["metin"])
            # Yapay zeka mi sablon mu yazdi
            self.rapor_aciklama = r["aciklama"]
            self.rapor_durum.setText(r["aciklama"])
            self.rapor_dugme.setText("Yeniden oluştur")
            self.rapor_dugme.setEnabled(True)
            self.pdf_dugme.setEnabled(True)

        # Hata olursa dugmeleri geri ac
        def olmadi(m):
            if kart is self.metin:
                self.rapor_durum.setText(m)
                self.rapor_dugme.setEnabled(True)
                self.pdf_dugme.setEnabled(bool(self.metin.toPlainText().strip()))

        # Yapay zeka yavas olabilir, 120 saniye bekle
        Is(lambda: SERVIS.iste(f"/rapor/{self.veri}", girdi, {"grup": grup}, sure=120), tamam, olmadi)

    # PDF'in nereye kaydedilecegini sorar
    def pdf_iste(self):
        # Belgeler klasoru
        belgeler = Path.home() / "Documents"
        # Onerilen dosya adi
        ad = f"UykuPusulasi_{self.veri}_{datetime.now():%Y%m%d_%H%M}.pdf"
        # Windows'un kaydetme penceresi
        yol, _ = QFileDialog.getSaveFileName(
            self, "Raporu PDF olarak kaydet",
            str((belgeler if belgeler.exists() else Path.home()) / ad), "PDF (*.pdf)")
        # Vazgecilmediyse kaydet
        if yol:
            self.pdf_kaydet(yol if yol.lower().endswith(".pdf") else yol + ".pdf")

    # PDF'i API'ye hazirlatip dosyaya yazar
    def pdf_kaydet(self, yol):
        kart, s = self.metin, self.sonuc
        # Gonderilecek bilgiler; kullanicinin duzenledigi metin de burada
        govde = {"baslik": self.rapor_baslik, "mesaj": s["mesaj"][0].upper() + s["mesaj"][1:],
                 "girdiler": s["girdi_okunur"], "metin": self.metin.toPlainText(),
                 "aciklama": self.rapor_aciklama}

        # Arka planda yapilacak is
        def is_():
            # PDF'i iste
            icerik = SERVIS.iste("/pdf", govde)
            try:
                # Dosyaya yaz
                Path(yol).write_bytes(icerik)
            # Dosya aciksa yazilamaz
            except OSError:
                raise RuntimeError("PDF kaydedilemedi. Dosya başka bir programda açık olabilir.")
            return yol

        # Durum yazisini gunceller
        def yaz(m):
            if kart is self.metin:
                self.rapor_durum.setText(m)

        Is(is_, lambda y: yaz(f"PDF kaydedildi: {y}"), yaz)

    # Bilimsel kaynaklardan kisa bilgiler
    def literatur_karti(self):
        k = Kart("Günlük hayatınıza etkisi", f"{self.grup} için bilimsel çalışmalardan bulgular")
        sira = QHBoxLayout()
        sira.setSpacing(26)
        # Her kaynak bir sutun
        for l in self.sonuc["literatur"]:
            d = QVBoxLayout()
            d.setSpacing(4)
            d.addWidget(yazi(l["baslik"]))
            d.addWidget(yazi(l["metin"], "aciklama"))
            d.addWidget(yazi(l["kaynak"], "not"))
            d.addStretch(1)
            sira.addLayout(d, 1)
        k.ic.addLayout(sira)
        return k

    # Acilip kapanan teknik bilgi karti
    def teknik_karti(self):
        k, s = Kart(), self.sonuc
        # Baslik dugmesi
        b = QPushButton("▸  Teknik ayrıntılar", objectName="acilir")
        b.setCheckable(True)
        # Modelin ham sonuclari
        ic = yazi(f"predict_proba (olumsuz sınıf olasılığı): {s['olasilik']:.3f}\n"
                  f"predict (0,50 eşiği): {s['tahmin_05']}\n"
                  f"Ayarlanmış karar eşiği: {s['esik']:.2f}, sınıf: {s['sinif']}\n"
                  f"Etkenler SHAP değerlerinden hesaplanır ({s['shap_olcek']} ölçeği).",
                  "aciklama", secilir=True)
        # Basta kapali
        ic.hide()

        # Acar veya kapatir, oku cevirir
        def cevir(acik):
            ic.setVisible(acik)
            b.setText(("▾" if acik else "▸") + "  Teknik ayrıntılar")

        b.toggled.connect(cevir)
        k.ic.addWidget(b)
        k.ic.addWidget(ic)
        return k


# Uyku sekmesi. TahminSayfasi'ndan miras alir, yalnizca farkli kisimlari yazar
class UykuSayfasi(TahminSayfasi):
    # API'deki adi
    veri = "derin_uyku"
    # Kisa sonuclar: once olumlu, sonra olumsuz
    rozet = ("Derin uyku yeterli", "Derin uyku düşük")
    # Yuzdenin anlami
    olcu = ("derin uykunuzun düşük olmama olasılığı", "derin uykunuzun düşük olma olasılığı")
    # Etki kartinin basligi ve alt yazisi
    etki_baslik = ("Gündelik hayatınızda neler yaşayabilirsiniz?", "Sonucunuza ve verdiğiniz bilgilere göre")
    # PDF basligi
    rapor_baslik = "Derin uyku ve günlük yaşam raporu"

    # Uyku formu
    def formu_kur(self):
        # 1. kart: kisi bilgileri
        k = Kart("Hakkınızda")
        # Sinirlar egitim verisindeki yaslar
        self.yas = QSpinBox(minimum=9, maximum=69, value=22)
        # Dugmeli secim
        self.cinsiyet = Secim("Cinsiyet", ["Kadın", "Erkek"], "Kadın")
        # Acilir liste
        self.kim = QComboBox()
        self.kim.addItems(GRUPLAR)
        self.kim.setCurrentIndex(1)
        # Kutulari uc sutuna diz
        izgara(k, [etiketli("Yaş", self.yas), self.cinsiyet, etiketli("Siz kimsiniz?", self.kim)], 3)
        # Karti sayfaya ekle
        self.ana.addWidget(k)

        # 2. kart: uyku saatleri
        k = Kart("Dün geceki uykunuz")
        # Saat kutulari ve baslangic degerleri
        self.yatis = QTimeEdit(QTime(0, 0), displayFormat="HH:mm")
        self.kalkis = QTimeEdit(QTime(7, 30), displayFormat="HH:mm")
        izgara(k, [etiketli("Yatış saati", self.yatis), etiketli("Kalkış saati", self.kalkis)], 2)
        self.ana.addWidget(k)

        # 3. kart: aliskanliklar
        k = Kart("Alışkanlıklarınız", "Alkol ve kafein için son 24 saati düşünün")
        # Surguler
        self.egzersiz = Kaydirici("Haftada kaç gün egzersiz yaparsınız?", 0, 5, 2, bicim=lambda v: f"{v:g} gün")
        self.alkol = Kaydirici("Alkol", 0, 5, 0, bicim=lambda v: ALKOL[round(v)])
        self.sigara = Secim("Sigara", ["Hayır", "Evet"], "Hayır")
        izgara(k, [self.egzersiz, self.alkol, self.sigara], 3)
        k.ic.addWidget(yazi("Kafein: kaç tane içtiniz?", "kartAlt"))
        # Her icecek icin bir sayi kutusu
        self.kafein = {a: QSpinBox(minimum=0, maximum=6) for a in KAFEIN}
        izgara(k, [etiketli(a, w) for a, w in self.kafein.items()], 4)
        self.ana.addWidget(k)

    # Secilen grup
    def grup_oku(self):
        return self.kim.currentText()

    # Formu API'nin bekledigi adlarla sozluge cevirir
    def girdi_oku(self):
        return {"yas": self.yas.value(), "cinsiyet": self.cinsiyet.deger(),
                "yatis_saati": self.yatis.time().toString("HH:mm"),
                "kalkis_saati": self.kalkis.time().toString("HH:mm"),
                # Bardak sayisi x bir bardaktaki mg, hepsinin toplami
                "kafein_mg": float(sum(KAFEIN[a] * w.value() for a, w in self.kafein.items())),
                "alkol_birim": self.alkol.deger(), "sigara": self.sigara.deger() == "Evet",
                "egzersiz_gun": self.egzersiz.deger()}

    # Sonucun altindaki kisa ozet
    def ozet(self):
        return (f"Uyku süreniz: {grafikler.sure_yaz(self.sonuc['girdi']['Sleep duration'])}  ·  "
                f"Toplam kafein: yaklaşık {self.girdi['kafein_mg']:.0f} mg")

    # "Kendiniz deneyin" surguleri, kullanicinin degerleriyle baslar
    def dene_araclari(self):
        g = self.girdi
        self.d_alkol = Kaydirici("Alkol", 0, 5, g["alkol_birim"], bicim=lambda v: ALKOL[round(v)])
        self.d_egz = Kaydirici("Egzersiz", 0, 5, g["egzersiz_gun"], bicim=lambda v: f"{v:g} gün")
        self.d_kaf = Kaydirici("Kafein", 0, max(300, g["kafein_mg"]), g["kafein_mg"], 5,
                               lambda v: f"{v:g} mg")
        self.d_sig = Secim("Sigara", ["Hayır", "Evet"], "Evet" if g["sigara"] else "Hayır")
        return [self.d_alkol, self.d_egz, self.d_kaf, self.d_sig]

    # Surgulerin yeni degerleri
    def dene_girdisi(self):
        return {"alkol_birim": self.d_alkol.deger(), "egzersiz_gun": self.d_egz.deger(),
                "kafein_mg": self.d_kaf.deger(), "sigara": self.d_sig.deger() == "Evet"}


# Ders sekmesi. Ayni ortak sayfayi miras alir
class DersSayfasi(TahminSayfasi):
    # API'deki adi ve bu sekmenin yazilari
    veri = "ogrenci"
    rozet = ("Başarı beklentisi iyi", "Not 60'ın altında olabilir")
    olcu = ("notunuzun 60 ve üstünde olma olasılığı", "notunuzun 60'ın altında olma olasılığı")
    etki_baslik = ("Okul hayatınızda neler yaşayabilirsiniz?", "Verdiğiniz bilgilere göre")
    rapor_baslik = "Ders başarısı raporu"

    # Ders formu
    def formu_kur(self):
        # Sureleri yazan fonksiyona kisa ad
        saat = grafikler.sure_yaz
        # 1. kart: gunluk duzen
        k = Kart("Günlük düzeniniz", "Ortalama bir gününüzü düşünün")
        # Surgu: ad, en az, en cok, baslangic, adim, yazim bicimi
        self.ders = Kaydirici("Ders çalışma (günde)", 0, 8, 3.5, 0.5, saat)
        self.sosyal = Kaydirici("Sosyal medya (günde)", 0, 7, 2.5, 0.5, saat)
        self.uyku = Kaydirici("Uyku (günde)", 3, 10, 7, 0.5, saat)
        self.dizi = Kaydirici("Dizi / film (günde)", 0, 5, 1.5, 0.5, saat)
        self.devam = Kaydirici("Derslere devam oranı", 55, 100, 85, bicim=lambda v: f"%{v:g}")
        self.egz = Kaydirici("Egzersiz (haftada)", 0, 6, 3, bicim=lambda v: f"{v:g} gün")
        izgara(k, [self.ders, self.sosyal, self.uyku, self.dizi, self.devam, self.egz], 2)
        self.ana.addWidget(k)
        # 2. kart: saglik
        k = Kart("Kendinizi nasıl hissediyorsunuz?")
        self.ruh = Kaydirici("Ruh sağlığı (1 kötü, 10 çok iyi)", 1, 10, 6)
        self.beslenme = Secim("Beslenme kalitesi", list(BESLENME), "Orta")
        izgara(k, [self.ruh, self.beslenme], 2)
        self.ana.addWidget(k)

    # Bu sekmede grup hep universite ogrencisi
    def grup_oku(self):
        return "Üniversite öğrencisi"

    # Formu sozluge cevirir
    def girdi_oku(self):
        return {"ders_calisma_saat": self.ders.deger(), "sosyal_medya_saat": self.sosyal.deger(),
                "dizi_film_saat": self.dizi.deger(), "derse_devam_yuzde": self.devam.deger(),
                "uyku_saat": self.uyku.deger(), "egzersiz_gun": self.egz.deger(),
                # Beslenmeyi modelin bekledigi Ingilizce degere cevir
                "ruh_sagligi": round(self.ruh.deger()), "beslenme": BESLENME[self.beslenme.deger()]}

    # Deneme surguleri
    def dene_araclari(self):
        g, saat = self.girdi, grafikler.sure_yaz
        self.d_uyku = Kaydirici("Uyku", 3, 10, g["uyku_saat"], 0.5, saat)
        self.d_ders = Kaydirici("Ders çalışma", 0, 8, g["ders_calisma_saat"], 0.5, saat)
        self.d_sosyal = Kaydirici("Sosyal medya", 0, 7, g["sosyal_medya_saat"], 0.5, saat)
        return [self.d_uyku, self.d_ders, self.d_sosyal]

    # Surgulerin yeni degerleri
    def dene_girdisi(self):
        return {"uyku_saat": self.d_uyku.deger(), "ders_calisma_saat": self.d_ders.deger(),
                "sosyal_medya_saat": self.d_sosyal.deger()}


# matplotlib grafigini pencereye koyan parca
class Grafik(FigureCanvasQTAgg):
    def __init__(self, sekil, aciklama):
        super().__init__(sekil)
        # Grafigin piksel yuksekligi
        yukseklik = round(sekil.get_figheight() * sekil.dpi)
        self.setFixedHeight(yukseklik)
        # Fareyi yok say ki sayfa kaydirilabilsin
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAccessibleName(aciklama)


# Hazir resmi pencere genisligine gore gosteren parca
class Resim(QLabel):
    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumWidth(200)
        # Resmin asil hali; kucultmeyi hep bundan yapariz, kalite bozulmaz
        self.asil = QPixmap()

    # Dosyadan resim acar
    def yukle(self, yol, aciklama):
        self.asil = QPixmap(str(yol))
        self.setAccessibleName(aciklama)
        self.boyutla()

    # Resmi alana sigdirir
    def boyutla(self):
        # Dosya yoksa yazi goster
        if self.asil.isNull():
            self.setText("Bu grafik bulunamadı.")
            return
        # Yuksek cozunurluklu ekranlarin olcegi
        oran = self.devicePixelRatioF()
        # En fazla 980 piksel genislik
        en = min(self.width(), 980)
        # Orani koruyan yukseklik, en fazla 640
        boy = min(round(en * self.asil.height() / self.asil.width()), 640)
        # Puruzsuz kucult
        kucuk = self.asil.scaled(round(en * oran), round(boy * oran), Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        kucuk.setDevicePixelRatio(oran)
        self.setPixmap(kucuk)
        self.setFixedHeight(boy)

    # Pencere boyutu degisince Qt bunu cagirir
    def resizeEvent(self, olay):
        super().resizeEvent(olay)
        # Yalnizca genislik degistiyse yeniden boyutla
        if olay.oldSize().width() != self.width():
            self.boyutla()


# Grafikler sekmesi
class GrafikSayfasi(QScrollArea):
    # Sayfayi kurar
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Kaydirilan icerik ve ortadaki sutun
        govde = QWidget(objectName="govde")
        dis = QHBoxLayout(govde)
        dis.setContentsMargins(24, 20, 24, 30)
        orta = QWidget(objectName="govde")
        orta.setMaximumWidth(1100)
        dis.addStretch(1)
        dis.addWidget(orta, 100)
        dis.addStretch(1)
        ana = QVBoxLayout(orta)
        ana.setContentsMargins(0, 0, 0, 0)
        ana.setSpacing(16)

        # Istek numarasi, gec gelen yanitlar icin
        self.istek_no = 0
        # Kisisel grafiklerin yeri
        self.kisisel = QVBoxLayout()
        self.kisisel.setSpacing(16)
        ana.addLayout(self.kisisel)
        # Henuz sonuc yokken gorunen kart
        bos = Kart("Sizin grafikleriniz")
        bos.ic.addWidget(yazi("Önce Uyku ve günlük yaşam ya da Ders başarısı sekmesinde sonucunuzu alın. "
                              "Grafikleriniz burada görünecek.", "aciklama"))
        self.kisisel.addWidget(bos)
        # Model grafikleri ve basari tablosu
        ana.addWidget(self.model_karti())
        ana.addWidget(self.tablo_karti())
        ana.addWidget(self.mcnemar_karti())
        ana.addStretch()
        self.setWidget(govde)
        # Ilk acilista doldur
        self.modeli_yenile()

    # Tahmin yapilinca kisisel grafikleri ister
    def sonuc_geldi(self, sayfa):
        # Yeni istek numarasi
        self.istek_no += 1
        no = self.istek_no
        # Sayfanin bilgileri
        sonuc, girdi, veri = sayfa.sonuc, sayfa.girdi, sayfa.veri
        # Asagidaki model grafiklerini de ayni konuya getir
        self.veri_secim.sec("Derin uyku" if veri == "derin_uyku" else "Ders başarısı")

        # Yanit gelince, hala en son istekse ciz
        def tamam(g):
            if no == self.istek_no:
                self.kisisel_ciz(sonuc, g, sayfa)

        # Hata olursa kartta goster
        def olmadi(mesaj):
            if no == self.istek_no:
                temizle(self.kisisel)
                k = Kart("Sizin grafikleriniz")
                k.ic.addWidget(yazi(mesaj, "aciklama"))
                self.kisisel.addWidget(k)

        # Istegi arka planda gonder
        Is(lambda: SERVIS.iste(f"/grafik/{veri}", girdi), tamam, olmadi)

    # Dort kisisel grafigi cizer
    def kisisel_ciz(self, sonuc, g, sayfa):
        # Eskileri sil
        temizle(self.kisisel)
        # Sonuc cumlesi
        mesaj = sonuc["mesaj"][0].upper() + sonuc["mesaj"][1:]
        olcu = sayfa.olcu[1]
        # Kartlar: (baslik, alt yazi, grafik)
        kartlar = [
            ("Bilgileriniz sonucu nasıl etkiledi?", f"{mesaj}. Çubuk uzadıkça etki büyür.",
             grafikler.etki_grafigi(sonuc)),
            ("Tek bir alışkanlığınız değişseydi", f"Yüzdeler: {olcu}",
             grafikler.senaryo_grafigi(sonuc)),
            ("Değer değiştikçe olasılık", f"Mor nokta sizsiniz, kesik çizgi uyarı sınırı. Yüzdeler: {olcu}",
             grafikler.egri_grafigi(sonuc, g["egriler"])),
            ("Veri setindeki kişilere göre yeriniz", "Sizin değerleriniz ve iki grubun ortalamaları",
             grafikler.karsilastirma_grafigi(g["karsilastirma"], sayfa.veri)),
        ]
        # Her grafigi bir karta koy
        for baslik, alt, sekil in kartlar:
            k = Kart(baslik, alt)
            k.ic.addWidget(Grafik(sekil, baslik))
            self.kisisel.addWidget(k)
        self.kisisel.addWidget(yazi("Grafikler modelin öğrendiği ilişkileri gösterir, kesin neden-sonuç "
                                    "anlamına gelmez.", "not"))

    # Hazir model grafiklerini sectiren kart
    def model_karti(self):
        k = Kart("Model grafikleri", "Yedi modelin deney sonuçları")
        # Uc secim: konu, ozellik seti, grafik turu
        self.veri_secim = Secim("Tahmin", ["Derin uyku", "Ders başarısı"], "Derin uyku")
        self.ozellik_secim = Secim("Özellikler", ["Tümü", "Seçilenler"], "Tümü")
        self.tur_secim = QComboBox()
        self.tur_secim.addItems(list(grafikler.GRAFIK_TURLERI))
        izgara(k, [self.veri_secim, self.ozellik_secim, etiketli("Grafik", self.tur_secim)], 3)
        # Resmin yeri
        self.resim = Resim()
        k.ic.addWidget(self.resim)
        # Secim degisince yenile
        self.veri_secim.degisti.connect(self.modeli_yenile)
        self.ozellik_secim.degisti.connect(self.modeli_yenile)
        self.tur_secim.currentIndexChanged.connect(self.modeli_yenile)
        return k

    # Yedi modelin puan tablosu
    def tablo_karti(self):
        k = Kart("Model başarıları")
        # Hangi yontemle olculdugu
        self.yontem_secim = Secim("Değerlendirme", ["10-kat", "Hold-out"], "10-kat")
        self.yontem_secim.degisti.connect(self.modeli_yenile)
        k.ic.addWidget(self.yontem_secim)
        # Tablonun izgarasi
        self.tablo_alani = QGridLayout()
        self.tablo_alani.setVerticalSpacing(10)
        # Model adi sutunu daha genis
        self.tablo_alani.setColumnStretch(0, 2)
        for i in range(1, 7):
            self.tablo_alani.setColumnStretch(i, 1)
        k.ic.addLayout(self.tablo_alani)
        k.ic.addWidget(yazi("Her sütunun en yüksek değeri renkli yazılmıştır.", "not"))
        return k

    # McNemar testi tablosu: modeller arasindaki fark gercek mi, sans mi
    def mcnemar_karti(self):
        k = Kart("McNemar testi", "AUC değeri en yüksek model, diğer altı modelle karşılaştırılır")
        # Hangi yontemin tahminleriyle yapildigi
        self.mc_yontem = Secim("Değerlendirme", ["10-kat", "Hold-out"], "10-kat")
        self.mc_yontem.degisti.connect(self.mcnemar_yenile)
        k.ic.addWidget(self.mc_yontem)
        # Tablonun izgarasi
        self.mc_alani = QGridLayout()
        self.mc_alani.setVerticalSpacing(10)
        self.mc_alani.setHorizontalSpacing(14)
        # Sutun genislikleri
        for i, genislik in enumerate([3, 3, 3, 2, 4]):
            self.mc_alani.setColumnStretch(i, genislik)
        k.ic.addLayout(self.mc_alani)
        k.ic.addWidget(yazi("Sayılar, yalnızca o modelin doğru bildiği kişi sayısıdır. p değeri 0,05'ten "
                            "küçükse fark anlamlıdır, yani yalnızca şansla açıklanması zordur.", "not"))
        return k

    # McNemar tablosunu secimlere gore yeniler
    def mcnemar_yenile(self):
        # Ekrandaki yaziyi dosya adina cevir
        veri = "derin_uyku" if self.veri_secim.deger() == "Derin uyku" else "ogrenci"
        ozellik = "tum" if self.ozellik_secim.deger() == "Tümü" else "secili"
        yontem = "kfold" if self.mc_yontem.deger() == "10-kat" else "holdout"
        satirlar = grafikler.mcnemar_tablosu(veri, ozellik, yontem)
        # Eski tabloyu sil
        temizle(self.mc_alani)
        # Sutun basliklari. A modeli butun satirlarda aynidir
        basliklar = ["Karşılaştırılan model", f"Yalnız {satirlar[0][0]} doğru",
                     "Yalnız bu model doğru", "p değeri", "Sonuç"]
        for i, baslik in enumerate(basliklar):
            self.mc_alani.addWidget(yazi(baslik, "etiket"), 0, i)
        # Her karsilastirma bir satir
        for i, (a, b, a_sayi, b_sayi, p) in enumerate(satirlar, 1):
            # Cok kucuk p dosyada 0 gorunur
            p_yazi = "< 0,0001" if p < 0.0001 else f"{p:.4f}".replace(".", ",")
            # Fark anlamliysa hangi modelin daha cok dogru bildigini yaz
            anlamli = p < 0.05
            sonuc = f"Anlamlı: {a if a_sayi > b_sayi else b} daha çok bildi" if anlamli else "Anlamlı fark yok"
            for j, metin in enumerate([b, str(a_sayi), str(b_sayi), p_yazi, sonuc]):
                # Anlamli farkin p degeri ve sonucu renkli
                renk = RENK["vurgu2"] if anlamli and j >= 3 else None
                self.mc_alani.addWidget(yazi(metin, renk=renk), i, j)

    # Secimlere gore resmi ve tablolari yeniler
    def modeli_yenile(self):
        # Ekrandaki yaziyi dosya adina cevir
        veri = "derin_uyku" if self.veri_secim.deger() == "Derin uyku" else "ogrenci"
        ozellik = "tum" if self.ozellik_secim.deger() == "Tümü" else "secili"
        tur = self.tur_secim.currentText()
        # Resmi goster
        self.resim.yukle(grafikler.resim_yolu(veri, ozellik, tur), tur)

        # Yontemin dosya adi
        yontem = "kfold" if self.yontem_secim.deger() == "10-kat" else "holdout"
        # Tabloyu CSV'den oku
        satirlar = grafikler.sonuc_tablosu(veri, ozellik, yontem)
        # Eski tabloyu sil
        temizle(self.tablo_alani)
        # Sutun basliklari
        basliklar = ["Model", "Doğruluk", "Duyarlılık", "Özgüllük", "F1", "MCC", "AUC"]
        for i, baslik in enumerate(basliklar):
            self.tablo_alani.addWidget(yazi(baslik, "etiket"), 0, i)
        # Her model bir satir
        for i, satir in enumerate(satirlar, 1):
            self.tablo_alani.addWidget(yazi(satir[0]), i, 0)
            # Her puan bir hucre
            for j in range(1, len(satir)):
                # Sutunun en yuksek degeri mi
                en_iyi = satir[j] == max(s[j] for s in satirlar)
                # Ondalik nokta yerine virgul
                metin = f"{satir[j]:.3f}".replace(".", ",")
                self.tablo_alani.addWidget(yazi(metin, renk=RENK["vurgu2"] if en_iyi else None), i, j)
        # McNemar tablosu da ayni secimi izler
        self.mcnemar_yenile()


# Proje hakkinda sekmesi
class HakkindaSayfasi(QScrollArea):
    # bilgiler: API'den gelen model bilgileri
    def __init__(self, bilgiler):
        super().__init__()
        self.setWidgetResizable(True)
        govde = QWidget(objectName="govde")
        ana = QVBoxLayout(govde)
        ana.setContentsMargins(24, 20, 24, 30)
        ana.setSpacing(16)
        # 1. kart: uygulamanin amaci
        k = Kart("Bu uygulama ne yapar?")
        k.ic.addWidget(yazi(
            "Uyku Pusulası, yaşam tarzı alışkanlıklarınızdan iki şeyi tahmin eder:\n\n"
            "1. Derin uyku düzeyiniz: Yaş, uyku saatleri, kafein, alkol, sigara ve egzersiz "
            "bilgilerinizden derin uykunuzun düşük olma olasılığı.\n"
            "2. Ders başarınız: Çalışma, uyku, ekran süresi ve sağlık alışkanlıklarınızdan sınav "
            "notunuzun 60'ın altında olma olasılığı.\n\n"
            "Ardından sonucu en çok neyin etkilediğini ve hangi değişikliklerin fark yaratabileceğini "
            "gösterir, isterseniz bunları bir raporda toplar.", "aciklama"))
        ana.addWidget(k)
        sira = QHBoxLayout()
        sira.setSpacing(16)
        # Iki modelin tanitim kartlari
        for veri, baslik, kaynak in (("derin_uyku", "Derin uyku modeli", "Sleep Efficiency veri seti · 452 kişi"),
                                     ("ogrenci", "Ders başarısı modeli", "Student Habits veri seti · 1000 öğrenci")):
            # Bu modelin bilgileri
            b = bilgiler[veri]
            # Basari puanlari
            m = b["metrikler_secilen_esik"]
            k = Kart(baslik, kaynak)
            s2 = QHBoxLayout()
            # Dort puani yan yana yaz
            for ad, deger in (("Doğruluk", f"%{m['Dogruluk'] * 100:.0f}"),
                              ("Duyarlılık", f"%{m['Duyarlilik'] * 100:.0f}"),
                              ("Özgüllük", f"%{m['Ozgulluk'] * 100:.0f}"), ("AUC", f"{m['AUC']:.2f}")):
                d = QVBoxLayout()
                d.addWidget(yazi(ad, "etiket"))
                d.addWidget(yazi(deger, "buyuk"))
                s2.addLayout(d)
            k.ic.addLayout(s2)
            k.ic.addWidget(yazi(f"{b['model']} · 10 katlı çapraz doğrulama, uyarı sınırı %{b['esik'] * 100:.0f}", "not"))
            sira.addWidget(k)
        ana.addLayout(sira)
        # Son kart: sinirliliklar
        k = Kart("Bilmeniz gerekenler")
        k.ic.addWidget(yazi(
            "•  Veri setleri büyük olasılıkla sentetiktir ve kişilerin kendi beyanlarına dayanır.\n"
            "•  Sonuçlar veride görülen ilişkileri gösterir, kesin neden-sonuç anlamına gelmez.\n"
            "•  Uygulama tıbbi tanı veya tavsiye yerine geçmez; uyku sorununuz varsa bir uzmana danışın.",
            "aciklama"))
        ana.addWidget(k)
        ana.addStretch()
        self.setWidget(govde)


# Ana pencere. QMainWindow Qt'nin hazir pencere sinifidir
class Pencere(QMainWindow):
    # Pencereyi kurar
    def __init__(self):
        super().__init__()
        # Baslik ve boyutlar
        self.setWindowTitle("Uyku Pusulası")
        self.resize(1180, 860)
        self.setMinimumSize(920, 620)
        # Ust uste sayfalar: once bekleme, sonra asil ekran
        self.yigin = QStackedWidget()
        self.setCentralWidget(self.yigin)
        # Bekleme ekrani
        bekle = QWidget(objectName="sayfa")
        d = QVBoxLayout(bekle)
        d.addStretch()
        self.bekle_yazi = yazi("Uyku Pusulası hazırlanıyor...", "mesaj")
        self.bekle_yazi.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d.addWidget(self.bekle_yazi)
        d.addStretch()
        self.yigin.addWidget(bekle)

        # Arka planda: servisi baslat, model bilgilerini al
        def hazirla():
            SERVIS.baslat()
            return {v: SERVIS.iste(f"/bilgi/{v}") for v in ("derin_uyku", "ogrenci")}

        # Hazir olunca kur calissin, hata olursa yazisi gorunsun
        Is(hazirla, self.kur, self.bekle_yazi.setText)

    # Asil ekrani kurar
    def kur(self, bilgiler):
        sayfa = QWidget(objectName="sayfa")
        d = QVBoxLayout(sayfa)
        d.setContentsMargins(0, 18, 0, 0)
        # Ustteki ad ve aciklama
        ust = QVBoxLayout()
        ust.setContentsMargins(28, 0, 28, 6)
        ust.setSpacing(2)
        ust.addWidget(yazi("Uyku Pusulası", "uygulama"))
        ust.addWidget(yazi("Uykunuzu ve alışkanlıklarınızı girin; gündelik yaşantınızı nasıl "
                           "etkileyebileceğini birlikte görelim.", "etiket"))
        d.addLayout(ust)
        # Sekmeler
        self.sekmeler = QTabWidget()
        # Iki tahmin sayfasi
        self.uyku, self.ders = UykuSayfasi(), DersSayfasi()
        self.sekmeler.addTab(self.uyku, "Uyku ve günlük yaşam")
        self.sekmeler.addTab(self.ders, "Ders başarısı")
        # Grafik sayfasi
        self.grafik = GrafikSayfasi()
        self.sekmeler.addTab(self.grafik, "Grafikler")
        # Tahmin sayfalarinin haberlerini grafik sayfasina bagla
        for tahmin_sayfasi in (self.uyku, self.ders):
            tahmin_sayfasi.sonuc_hazir.connect(self.grafik.sonuc_geldi)
            tahmin_sayfasi.grafik_istendi.connect(self.grafikleri_ac)
        # Son sekme
        self.sekmeler.addTab(HakkindaSayfasi(bilgiler), "Proje hakkında")
        d.addWidget(self.sekmeler)
        self.yigin.addWidget(sayfa)
        # Bekleme ekranindan buna gec
        self.yigin.setCurrentWidget(sayfa)


    # "Grafikleri goster" dugmesi
    def grafikleri_ac(self):
        # sender(): haberi gonderen sayfa
        self.grafik.sonuc_geldi(self.sender())
        # Grafikler sekmesine gec
        self.sekmeler.setCurrentWidget(self.grafik)
        # En basa kaydir
        self.grafik.verticalScrollBar().setValue(0)


# Ay bicimindeki program simgesini cizer
def simge():
    # 64x64 bos, saydam resim
    p = QPixmap(64, 64)
    p.fill(Qt.GlobalColor.transparent)
    # Cizim fircasi
    c = QPainter(p)
    c.setRenderHint(QPainter.RenderHint.Antialiasing)
    c.setPen(Qt.PenStyle.NoPen)
    # Mor daire
    c.setBrush(QColor(RENK["vurgu"]))
    c.drawEllipse(6, 6, 52, 52)
    # Ikinci daireyle bir kismini sil, hilal kalsin
    c.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
    c.drawEllipse(24, 0, 46, 46)
    c.end()
    return QIcon(p)


# Arayuzu baslatir
def main():
    # Her Qt programinda bir tane olur
    uygulama = QApplication(sys.argv)
    # Temel gorunum
    uygulama.setStyle("Fusion")
    # Kendi gorunum kurallarimiz
    uygulama.setStyleSheet(STIL)
    # Program simgesi
    uygulama.setWindowIcon(simge())
    # Fare tekerlegi suzgecini tak
    suzgec = TekerlekSuzgeci()
    uygulama.installEventFilter(suzgec)
    # Pencereyi olustur ve goster
    pencere = Pencere()
    pencere.show()
    # Pencere kapanana kadar burada bekler
    kod = uygulama.exec()
    # Servisi kapat
    SERVIS.kapat()
    # Arka planda is kaldiysa bekletmeden cik
    os._exit(kod)


# Dosya dogrudan calistirilirsa
if __name__ == "__main__":
    main()
