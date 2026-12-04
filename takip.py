import os
import re
import requests
from curl_cffi import requests as cffi_requests
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

MIN_FIYAT = 15000
HEDEF_FIYAT = 99999  # Test bitince 35000 yapacağız

URL = "https://www.gaming.gen.tr/kategori/bilgisayar-bilesenleri/ekran-karti/?grafik-islemci-modeli=geforce-rtx-5060-ti-16gb&grafik-islemci-serisi=geforce-rtx-50-serisi&orderby=price"

def telegram_gonder(mesaj):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj})
    print(f"[TELEGRAM] Durum: {r.status_code} | Yanıt: {r.text}")

def fiyat_temizle(metin):
    metin = metin.split(",")[0]
    rakamlar = re.sub(r"[^\d]", "", metin)
    return int(rakamlar) if rakamlar else None

with cffi_requests.Session(impersonate="chrome") as oturum:
    cevap = oturum.get(URL, timeout=20)
    soup = BeautifulSoup(cevap.text, "html.parser")
    kartlar = soup.select("li.product")
    print(f"[OK] Gaming.gen.tr -> {len(kartlar)} ürün bulundu.")

    for i, kart in enumerate(kartlar[:5], 1):
        baslik_el = kart.select_one("h2, h3, .woocommerce-loop-product__title")
        fiyat_el = kart.select_one("ins bdi, .price bdi, .woocommerce-Price-amount, .price")

        baslik = baslik_el.get_text(strip=True) if baslik_el else "BASLIK_YOK"
        ham_fiyat = fiyat_el.get_text(strip=True) if fiyat_el else "FIYAT_YOK"
        fiyat = fiyat_temizle(ham_fiyat) if fiyat_el else None

        print(f"{i}. Ürün: {baslik} | Ham Fiyat: {ham_fiyat} | Okunan: {fiyat}")

        if fiyat and MIN_FIYAT <= fiyat <= HEDEF_FIYAT:
            mesaj = f"🚨 Gaming.gen.tr\n📦 {baslik}\n💰 {fiyat:,} TL\n🔗 {URL}"
            telegram_gonder(mesaj)
            break
