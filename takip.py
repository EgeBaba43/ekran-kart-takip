import os
import re
import requests
from curl_cffi import requests as cffi_requests
from bs4 import BeautifulSoup

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

MIN_FIYAT = 15000
HEDEF_FIYAT = 99999

SITELER = [
    {
        "ad": "Gaming.gen.tr",
        "url": "https://www.gaming.gen.tr/kategori/bilgisayar-bilesenleri/ekran-karti/?grafik-islemci-modeli=geforce-rtx-5060-ti-16gb&grafik-islemci-serisi=geforce-rtx-50-serisi&orderby=price",
        "kart": "li.product",
        "baslik": ".woocommerce-loop-product__title",
        "fiyat": "ins .woocommerce-Price-amount, .price .woocommerce-Price-amount",
    },
    {
        "ad": "Tebilon",
        "url": "https://www.tebilon.com/arama?q=5060+ti+16gb",
        "kart": ".product-item, .product-card, .product",
        "baslik": ".product-title, .product-name, h3, h2",
        "fiyat": ".product-price, .price, .current-price",
    },
    {
        "ad": "Sinerji",
        "url": "https://www.sinerji.gen.tr/Arama?s=5060%20ti%2016gb&sort=price-asc",
        "kart": ".product, .product-item",
        "baslik": ".title, .product-title, h3",
        "fiyat": ".price, .product-price",
    },
    {
        "ad": "İtopya",
        "url": "https://www.itopya.com/AramaSonuclari?text=5060+ti+16gb",
        "kart": ".product, .product-item",
        "baslik": ".title, .product-name, h3",
        "fiyat": ".price, .product-price",
    },
]

def telegram_gonder(mesaj):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHAT_ID, "text": mesaj})

def fiyat_temizle(metin):
    metin = str(metin).split(",")[0].split(".")[0] if isinstance(metin, float) else str(metin).split(",")[0]
    rakamlar = re.sub(r"[^\d]", "", metin)
    return int(rakamlar) if rakamlar else None

def on_alti_gb_mi(baslik):
    b = baslik.lower()
    return ("16gb" in b or "16 gb" in b) and ("5060" in b)

bulunanlar = []

with cffi_requests.Session(impersonate="chrome") as oturum:
    # 1. HTML Siteleri Tara
    for site in SITELER:
        try:
            cevap = oturum.get(site["url"], timeout=20)
            if cevap.status_code != 200:
                print(f"[ENGEL/HATA] {site['ad']} -> HTTP {cevap.status_code}")
                continue

            soup = BeautifulSoup(cevap.text, "html.parser")
            kartlar = soup.select(site["kart"])
            print(f"[OK] {site['ad']} -> {len(kartlar)} ürün tarandı.")

            for kart in kartlar[:10]:
                baslik_el = kart.select_one(site["baslik"])
                fiyat_el = kart.select_one(site["fiyat"])

                if not baslik_el or not fiyat_el:
                    continue

                baslik = baslik_el.get_text(strip=True)
                fiyat = fiyat_temizle(fiyat_el.get_text(strip=True))

                if fiyat and MIN_FIYAT <= fiyat <= HEDEF_FIYAT and on_alti_gb_mi(baslik):
                    bulunanlar.append(f"🚨 {site['ad']}\n📦 {baslik}\n💰 {fiyat:,} TL\n🔗 {site['url']}")
                    break
        except Exception as e:
            print(f"[HATA] {site['ad']}: {e}")

    # 2. Trendyol Arka Plan API'sini Tara
    try:
        ty_url = "https://public.trendyol.com/discovery-web-searchgw-service/v2/api/filter/sr?q=5060%20ti%2016gb&sst=PRICE_BY_ASC"
        ty_cevap = oturum.get(ty_url, timeout=20)
        if ty_cevap.status_code == 200:
            urunler = ty_cevap.json().get("result", {}).get("products", [])
            print(f"[OK] Trendyol API -> {len(urunler)} ürün tarandı.")
            for u in urunler[:15]:
                baslik = u.get("name", "")
                fiyat = int(u.get("price", {}).get("sellingPrice", 0))
                link = "https://www.trendyol.com" + u.get("url", "")
                if MIN_FIYAT <= fiyat <= HEDEF_FIYAT and on_alti_gb_mi(baslik):
                    bulunanlar.append(f"🚨 Trendyol\n📦 {baslik}\n💰 {fiyat:,} TL\n🔗 {link}")
                    break
        else:
            print(f"[ENGEL/HATA] Trendyol API -> HTTP {ty_cevap.status_code}")
    except Exception as e:
        print(f"[HATA] Trendyol API: {e}")

if bulunanlar:
    telegram_gonder("\n\n".join(bulunanlar))
else:
    print("Hedef fiyatta (35.000 TL altı) 16 GB kart bulunamadı.")
