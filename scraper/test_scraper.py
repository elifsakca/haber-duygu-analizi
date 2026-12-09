import urllib.parse
import feedparser
from datetime import datetime
from typing import List
import sys
import os

# Ana dizindeki nlp klasörünü görebilmek için yol ekliyoruz
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.models import HaberKaydi


def turkce_haber_ara(kisi_adi: str, baslangic_tarihi: str, bitis_tarihi: str, max_sonuc: int = 20) -> List[HaberKaydi]:
    """
    Google News Türkçe RSS üzerinden belirli bir kişi adı ve tarih aralığı için
    kamuya açık haberleri tarar.
    Tarih formatı: 'YYYY-AA-GG' (Örn: '2026-01-01')
    """
    # Arama sorgusu: "Kişi Adı" after:YYYY-AA-GG before:YYYY-AA-GG
    sorgu = f'"{kisi_adi}" after:{baslangic_tarihi} before:{bitis_tarihi}'
    kodlanmis_sorgu = urllib.parse.quote(sorgu)
    
    rss_url = f"https://news.google.com/rss/search?q={kodlanmis_sorgu}&hl=tr&gl=TR&ceid=TR:tr"
    akış = feedparser.parse(rss_url)
    
    bulunan_haberler: List[HaberKaydi] = []
    
    for indeks, girdi in enumerate(akış.entries[:max_sonuc], start=1):
        # Yayın tarihini YYYY-AA-GG formatına çevir
        if hasattr(girdi, "published_parsed") and girdi.published_parsed:
            dt = datetime(*girdi.published_parsed[:6])
            tarih_str = dt.strftime("%Y-%m-%d")
        else:
            tarih_str = "Bilinmiyor"
            
        kaynak_adi = girdi.source.title if hasattr(girdi, "source") else "Bilinmeyen Kaynak"
        ozet_metin = girdi.summary if hasattr(girdi, "summary") else girdi.title
        
        kayit = HaberKaydi(
            id=f"haber_{indeks}_{tarih_str}",
            hedef_kisi=kisi_adi,
            baslik=girdi.title,
            kaynak_adi=kaynak_adi,
            kaynak_url=girdi.link,
            yayin_tarihi=tarih_str,
            tam_metin=ozet_metin
        )
        bulunan_haberler.append(kayit)
        
    return bulunan_haberler


if __name__ == "__main__":
    # Kamuya mal olmuş bir kişiyle test edelim
    ornek_kisi = "Aziz Sancar"
    sonuclar = turkce_haber_ara(ornek_kisi, "2026-01-01", "2026-12-01", max_sonuc=5)
    
    print(f"'{ornek_kisi}' için bulunan haber sayısı: {len(sonuclar)}\n")
    for h in sonuclar:
        print(f"[{h.yayin_tarihi}] ({h.kaynak_adi}) -> {h.baslik}")
        print(f"Link: {h.kaynak_url}\n")