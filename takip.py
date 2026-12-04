import os
import re
import requests
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

MIN_FIYAT = 15000   # Yanlışlıkla aksesuar/taksit tutarı çekerse engellemek için
HEDEF_FIYAT = 35000 # Bu fiyat ve altındakiler için Telegram'a mesaj atar

SITELER = [
    {
        "ad": "Vatan Bilgisayar",
        "url": "https://www.vatanbilgisayar.com/ekran-kartlari/?opf=p44182%2Cp23560%2F&srt=UP",
        "kart": ".product-list",
        "baslik": ".product-list__product-name",
        "fiyat": ".product-list__price",
    },
    {
        "ad": "Gaming.gen.tr",
        "url": "https://www.gaming.gen.tr/kategori/bilgisayar-bilesenleri/ekran-karti/?grafik-islemci-modeli=geforce-rtx-5060-ti-16gb&grafik-islemci-serisi=geforce-rtx-50-serisi&orderby=price",
        "kart": "li.product",
        "baslik": ".woocommerce-loop-product__title",
        "fiyat": "ins .woocommerce-Price-amount, .price .woocommerce-Price-amount",
    },
    {
        "ad": "İncehesap",
        "url": "https://www.incehesap.com/ekran-karti-fiyatlari/ozellik-3192,42404,99594/sirala-ucuz/",
        "kart": "a.product, .product-item",
        "baslik": "h3, .product-title",
        "fiyat": ".product-price, .price",
    },
    {
        "ad": "Amazon TR",
        "url": "https://www.amazon.com.tr/s?k=rtx+5060+ti+16+gb&i=computers&rh=n%3A12601951031&s=price-asc-rank",
        "kart": "div[data-component-type='s-search-result']",
        "baslik": "h2",
        "fiyat": ".a-price-whole",
    },
    {
        "ad": "N11",
        "url": "https://www.n11.com/bilgisayar/bilgisayar-bilesenleri/ekran-karti?bellekkapasitesi=16%20GB&grafikislemcisi=Nv%C4%B1d%C4%B1a%20Geforce%20Rtx%205060%20Ti&srt=PRICE_LOW&q=5060+ti+16+gb",
        "kart": "li.column",
        "baslik": ".productName",
        "fiyat": ".newPrice ins, ins",
    },
    {
        "ad": "Hepsiburada",
        "url": "https://www.hepsiburada.com/ekran-kartlari-c-204?filtreler=grafikislemcisi:Nvidia%E2%82%AC20GeForce%E2%82%AC20RTX%E2%82%AC205060%E2%82%AC20Ti;grafikbellek:16%E2%82%AC20GB&siralama=artanfiyat",
        "kart": "li[class*='productListContent']",
        "baslik": "h3",
        "fiyat": "div[data-test-id='price-current-price']",
    },
    {
        "ad": "Trendyol",
        "url": "https://www.trendyol.com/sr?wc=108443%2C103662&attr=131%7C1757%2C306%7C10624041%2C1196%7C10630074&sst=PRICE_BY_ASC",
        "kart": ".p-card-wrppr",
        "baslik": ".prdct-desc-cntnr-name",
        "fiyat": ".prc-box-dscntd",
    },
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

def telegram_gonder(mesaj):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj})

def fiyat_temizle(metin):
    metin = metin.split(",")[0]
    rakamlar = re.sub(r"[^\d]", "", metin)
    return int(rakamlar) if rakamlar else None

def on_alti_gb_mi(baslik):
    b = baslik.lower()
    return ("16gb" in b or "16 gb" in b) and ("5060" in b)

bulunanlar = []

for site in SITELER:
    try:
        cevap = requests.get(site["url"], headers=HEADERS, timeout=20)
        if cevap.status_code != 200:
            print(f"[ENGEL/HATA] {site['ad']} -> HTTP {cevap.status_code}")
            continue

        soup = BeautifulSoup(cevap.text, "html.parser")
        kartlar = soup.select(site["kart"])
        print(f"[OK] {site['ad']} -> {len(kartlar)} ürün tarandı.")

        for kart in kartlar[:10]:  # En ucuz ilk 10 ürüne bakar
            baslik_el = kart.select_one(site["baslik"])
            fiyat_el = kart.select_one(site["fiyat"])

            if not baslik_el or not fiyat_el:
                continue

            baslik = baslik_el.get_text(strip=True)
            fiyat = fiyat_temizle(fiyat_el.get_text(strip=True))

            if fiyat and MIN_FIYAT <= fiyat <= HEDEF_FIYAT and on_alti_gb_mi(baslik):
                bulunanlar.append(f"🚨 {site['ad']}\n📦 {baslik}\n💰 {fiyat:,} TL\n🔗 {site['url']}")
                break  # Aynı siteden en ucuz 1 tanesini bildirmesi yeterli

    except Exception as e:
        print(f"[HATA] {site['ad']}: {e}")

if bulunanlar:
    telegram_gonder("\n\n".join(bulunanlar))
else:
    print("Hedef fiyatta (35.000 TL altı) 16 GB kart bulunamadı.")
