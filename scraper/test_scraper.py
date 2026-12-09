import urllib.parse
import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List
import re
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.models import HaberKaydi


def gercek_metin_cek(rss_link: str, yedek_metin: str) -> str:
    """RSS yönlendirmesini takip ederek haber sayfasından paragrafları çeker."""
    basliklar = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    try:
        yanit = requests.get(rss_link, headers=basliklar, timeout=8, allow_redirects=True)
        if yanit.status_code == 200:
            soup = BeautifulSoup(yanit.text, "html.parser")
            paragraflar = [
                p.get_text(" ", strip=True)
                for p in soup.find_all("p")
                if len(p.get_text(strip=True)) > 40
            ]
            birlestirilmis = " ".join(paragraflar)
            # Yeterli uzunlukta anlamlı içerik çekildiyse döndür
            if len(birlestirilmis) > 120:
                return birlestirilmis
    except Exception:
        pass
    # Sayfa engelliyse veya erişilemezse HTML etiketlerinden arındırılmış özeti döndür
    return BeautifulSoup(yedek_metin, "html.parser").get_text(" ", strip=True)


def dayanak_metin_bul(metin: str, kisi_adi: str) -> str:
    """Metin içinden aranan kişinin (veya soyadının) geçtiği cümleleri çıkarır."""
    cumleler = re.split(r'(?<=[.!?])\s+', metin)
    parcalar = [p.strip().lower() for p in kisi_adi.split() if len(p.strip()) > 2]
    soyadi = parcalar[-1] if parcalar else kisi_adi.lower()

    eslesenler = [
        c.strip() for c in cumleler
        if kisi_adi.lower() in c.lower() or soyadi in c.lower()
    ]
    return " ".join(eslesenler[:3]) if eslesenler else metin[:250]


def turkce_haber_ara(kisi_adi: str, baslangic_tarihi: str, bitis_tarihi: str, max_sonuc: int = 10) -> List[HaberKaydi]:
    """
    Google News Türkçe RSS üzerinden belirli bir kişi adı ve tarih aralığı için
    haberleri tarar, tam metinlerini ve dayanak cümlelerini çıkarır.
    """
    sorgu = f'"{kisi_adi}" after:{baslangic_tarihi} before:{bitis_tarihi}'
    kodlanmis_sorgu = urllib.parse.quote(sorgu)

    rss_url = f"https://news.google.com/rss/search?q={kodlanmis_sorgu}&hl=tr&gl=TR&ceid=TR:tr"
    akis = feedparser.parse(rss_url)

    bulunan_haberler: List[HaberKaydi] = []

    for indeks, girdi in enumerate(akis.entries[:max_sonuc], start=1):
        if hasattr(girdi, "published_parsed") and girdi.published_parsed:
            dt = datetime(*girdi.published_parsed[:6])
            tarih_str = dt.strftime("%Y-%m-%d")
        else:
            tarih_str = "Bilinmiyor"

        kaynak_adi = girdi.source.title if hasattr(girdi, "source") else "Bilinmeyen Kaynak"
        ozet_metin = girdi.summary if hasattr(girdi, "summary") else girdi.title

        tam_icerik = gercek_metin_cek(girdi.link, ozet_metin)
        dayanak = dayanak_metin_bul(tam_icerik, kisi_adi)

        kayit = HaberKaydi(
            id=f"haber_{indeks}_{tarih_str}",
            hedef_kisi=kisi_adi,
            baslik=girdi.title,
            kaynak_adi=kaynak_adi,
            kaynak_url=girdi.link,
            yayin_tarihi=tarih_str,
            tam_metin=tam_icerik,
            dayanak_metin=dayanak
        )
        bulunan_haberler.append(kayit)

    return bulunan_haberler


if __name__ == "__main__":
    ornek_kisi = "Aziz Sancar"
    sonuclar = turkce_haber_ara(ornek_kisi, "2026-01-01", "2026-12-01", max_sonuc=5)

    print(f"'{ornek_kisi}' için çekilen haber sayısı: {len(sonuclar)}\n")
    for h in sonuclar:
        print(f"[{h.yayin_tarihi}] ({h.kaynak_adi}) -> {h.baslik}")
        print(f"Dayanak Metin: {h.dayanak_metin[:180]}...")
        print("-" * 60)