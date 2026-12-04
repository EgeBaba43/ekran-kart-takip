import os
import re
import requests
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
HEDEF_FIYAT = 35000

# Takip edilecek linkler (örnek - kendi seçtiğin linkleri ekleyeceğiz)
URUNLER = [
    {
        "ad": "Vatan - RTX 5060 Ti 16GB",
        "url": "BURAYA_URUN_VEYA_ARAMA_LINKI_GELECEK",
        "selector": ".product-list__price"  # Siteye göre özelleştireceğiz
    }
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def telegram_gonder(mesaj):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj})

def fiyat_temizle(metin):
    # "34.999,00 TL" gibi metinden sadece tam sayı kısmını (34999) alır
    metin = metin.split(",")[0]
    rakamlar = re.sub(r"[^\d]", "", metin)
    return int(rakamlar) if rakamlar else None

for urun in URUNLER:
    try:
        cevap = requests.get(urun["url"], headers=HEADERS, timeout=15)
        soup = BeautifulSoup(cevap.text, "html.parser")
        fiyat_etiketi = soup.select_one(urun["selector"])

        if fiyat_etiketi:
            fiyat = fiyat_temizle(fiyat_etiketi.text)
            if fiyat and fiyat <= HEDEF_FIYAT:
                mesaj = f"🚨 İNDİRİM YAKALANDI!\n{urun['ad']}\n💰 Fiyat: {fiyat:,} TL\n🔗 {urun['url']}"
                telegram_gonder(mesaj)
    except Exception as e:
        print(f"Hata ({urun['ad']}): {e}")
