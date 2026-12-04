import os
import re
import time
import requests
from curl_cffi import requests as cffi_requests
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

MIN_FIYAT = 15000
HEDEF_FIYAT = 99999

URL = "https://www.gaming.gen.tr/kategori/bilgisayar-bilesenleri/ekran-karti/?grafik-islemci-modeli=geforce-rtx-5060-ti-16gb&grafik-islemci-serisi=geforce-rtx-50-serisi&orderby=price"

def telegram_gonder(mesaj):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj})
    print(f"[TELEGRAM] Durum: {r.status_code}")

def fiyat_temizle(metin):
    metin = metin.split(",")[0]
    rakamlar = re.sub(r"[^\d]", "", metin)
    return int(rakamlar) if rakamlar else None

def kontrol_et(oturum):
    bulunanlar = []
    cevap = oturum.get(URL, timeout=20)
    if cevap.status_code != 200:
        print(f"[ENGEL/HATA] HTTP {cevap.status_code}")
        return bulunanlar

    soup = BeautifulSoup(cevap.text, "html.parser")
    kartlar = soup.select("li.product")

    for kart in kartlar:
        baslik_el = kart.select_one("h2, h3, .woocommerce-loop-product__title")
        fiyat_el = kart.select_one("ins bdi, .price bdi, .woocommerce-Price-amount, .price")
        link_el = kart.select_one("a")

        if not baslik_el or not fiyat_el:
            continue

        baslik = baslik_el.get_text(strip=True)
        fiyat = fiyat_temizle(fiyat_el.get_text(strip=True))
        link = link_el["href"] if link_el and link_el.has_attr("href") else URL

        if fiyat and MIN_FIYAT <= fiyat <= HEDEF_FIYAT:
            bulunanlar.append(f"📦 {baslik}\n💰 {fiyat:,} TL\n🔗 {link}")

    return bulunanlar

son_mesaj = ""

with cffi_requests.Session(impersonate="chrome") as oturum:
    # GitHub 5 dakikada bir tetikler; bu döngü o 5 dakika içinde her 1 dakikada bir kontrol eder
    for tur in range(5):
        try:
            bulunanlar = kontrol_et(oturum)
            print(f"[Tur {tur + 1}/5] 40.000 TL altı {len(bulunanlar)} kart bulundu.")

            if bulunanlar:
                mesaj = "🚨 GAMING.GEN.TR FIRSATI (40.000 TL ALTI)\n\n" + "\n\n".join(bulunanlar)
                if mesaj != son_mesaj:
                    telegram_gonder(mesaj)
                    son_mesaj = mesaj
        except Exception as e:
            print(f"[HATA] Tur {tur + 1}: {e}")

        if tur < 4:
            time.sleep(60)
