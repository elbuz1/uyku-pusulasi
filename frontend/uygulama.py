# BU DOSYA: Programin giris kapisi, .exe buradan baslar.
# Ayni program iki is yapar: arayuzu acar ya da arka planda tahmin servisini calistirir.
# .exe icinde birden cok islem calistirmak icin
import multiprocessing
# Isletim sistemi isleri
import os
# Komut satiri girdileri
import sys


# Tahmin servisini (API) calistirir
def servis_calistir(port):
    # .exe'de konsol yoktur; yazilar bosa gitsin, hata cikmasin
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = sys.stdout
    # Yalnizca servis calisacaksa yukle, arayuz daha hizli acilsin
    import uvicorn
    # backend/api.py dosyamiz
    import api
    # Servisi yalnizca bu bilgisayara acik baslat
    uvicorn.run(api.app, host="127.0.0.1", port=port)


# Ne yapilacagina karar verir
def baslat():
    # .exe'nin kendini tekrar tekrar acmasini onler
    multiprocessing.freeze_support()
    # "--servis 8001" ile acildiysa servisi calistir
    if len(sys.argv) == 3 and sys.argv[1] == "--servis":
        servis_calistir(int(sys.argv[2]))
    # Normal acildiysa pencereyi goster
    else:
        import masaustu
        masaustu.main()


# Dosya dogrudan calistirilirsa basla
if __name__ == "__main__":
    baslat()
