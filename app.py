from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from typing import List, Dict, Any
from collections import defaultdict
import os

from nlp.models import HaberKaydi
from nlp.deduplicator import kopya_haberleri_grupla
from nlp.entity_resolver import adas_kisileri_ayristir
from nlp.sentiment_analyzer import haberleri_etiketle

app = FastAPI(title="Kişi Odaklı Haber Duygu Analizi API")

# frontend klasörünü statik dosya olarak bağla (varsa)
if os.path.exists("frontend"):
    app.mount("/static", StaticFiles(directory="frontend"), name="static")


def ornek_haber_verisi_getir(kisi_adi: str) -> List[HaberKaydi]:
    """
    Arayüzü canlı test etmek için aylık dağılımı olan örnek haber listesi döner.
    İleride doğrudan scraper modülünden gelen canlı RSS verisi buraya bağlanabilir.
    """
    return [
        HaberKaydi(
            "1", kisi_adi, f"{kisi_adi} uluslararası bilim ödülü kazandı", "Anadolu Ajansı",
            "https://example.com/1", "2026-09-12",
            f"{kisi_adi} yeni araştırmasıyla uluslararası bilim ödülü kazandı ve büyük takdir topladı.",
            f"{kisi_adi} yeni araştırmasıyla uluslararası bilim ödülü kazandı ve büyük takdir topladı."
        ),
        HaberKaydi(
            "2", kisi_adi, f"Bilim insanı {kisi_adi} ödül kazandı", "NTV",
            "https://example.com/2", "2026-09-12",
            f"Prof. Dr. {kisi_adi} yaptığı buluşla uluslararası ödül kazandı.",
            f"Prof. Dr. {kisi_adi} yaptığı buluşla uluslararası ödül kazandı."
        ),
        HaberKaydi(
            "3", kisi_adi, f"{kisi_adi} hakkında bütçe eleştirisi ve soruşturma", "Habertürk",
            "https://example.com/3", "2026-10-05",
            f"Proje bütçesindeki ihmal iddiaları nedeniyle {kisi_adi} hakkında soruşturma açıldı ve tepki geldi.",
            f"Proje bütçesindeki ihmal iddiaları nedeniyle {kisi_adi} hakkında soruşturma açıldı ve tepki geldi."
        ),
        HaberKaydi(
            "4", kisi_adi, f"{kisi_adi} ödül aldı ama eleştirildi", "TRT Haber",
            "https://example.com/4", "2026-10-18",
            f"{kisi_adi} yeni projesiyle ödül kazandı ancak yönetim tarzı nedeniyle eleştiri aldı.",
            f"{kisi_adi} yeni projesiyle ödül kazandı ancak yönetim tarzı nedeniyle eleştiri aldı."
        ),
        HaberKaydi(
            "5", kisi_adi, f"{kisi_adi} yıllık kurul toplantısına katıldı", "Sözcü",
            "https://example.com/5", "2026-11-03",
            f"{kisi_adi} bugün Ankara'da düzenlenen yıllık olağan kurul toplantısına katıldı.",
            f"{kisi_adi} bugün Ankara'da düzenlenen yıllık olağan kurul toplantısına katıldı."
        ),
        HaberKaydi(
            "6", kisi_adi, f"{kisi_adi} yeni laboratuvar projesini tanıttı", "AA",
            "https://example.com/6", "2026-11-22",
            f"Üniversite bünyesinde çalışan {kisi_adi} yeni araştırma projesi ve yatırım desteğini duyurdu.",
            f"Üniversite bünyesinde çalışan {kisi_adi} yeni araştırma projesi ve yatırım desteğini duyurdu."
        ),
    ]


@app.get("/")
def ana_sayfa():
    return FileResponse(os.path.join("frontend", "index.html"))


@app.get("/api/analiz")
def analiz_yap(
    kisi: str = Query("Aziz Sancar", description="Analiz edilecek kişinin adı"),
    ipuclari: str = Query("", description="Adaş ayrıştırma için virgülle ayrılmış kurum/unvan ipuçları"),
    haric: str = Query("", description="Hariç tutulacak kelimeler (virgülle)")
) -> Dict[str, Any]:
    # 1. Haberleri getir
    haberler = ornek_haber_verisi_getir(kisi)

    # 2. Adaş ayrıştırma
    ipucu_listesi = [x.strip() for x in ipuclari.split(",") if x.strip()]
    haric_listesi = [x.strip() for x in haric.split(",") if x.strip()]
    haberler = adas_kisileri_ayristir(haberler, ipucu_listesi, haric_listesi)

    # 3. Kopya haber gruplama (Deduplication)
    haberler = kopya_haberleri_grupla(haberler, benzerlik_esigi=0.45)

    # 4. Duygu analizi
    haberler = haberleri_etiketle(haberler, belirsizlik_esigi=0.55)

    # 5. Aylık dağılımı hesapla
    aylik_dagilim = defaultdict(lambda: {"Olumlu": 0, "Olumsuz": 0, "Nötr": 0, "Karma": 0, "Belirsiz": 0})
    ozet = {"Olumlu": 0, "Olumsuz": 0, "Nötr": 0, "Karma": 0, "Belirsiz": 0}

    for h in haberler:
        ay = h.yayin_tarihi[:7] if len(h.yayin_tarihi) >= 7 else "Bilinmiyor"
        duygu = h.duygu or "Belirsiz"
        aylik_dagilim[ay][duygu] += 1
        ozet[duygu] += 1

    return {
        "hedef_kisi": kisi,
        "toplam_haber": len(haberler),
        "ozet": ozet,
        "aylik_dagilim": dict(sorted(aylik_dagilim.items())),
        "haberler": [
            {
                "baslik": h.baslik,
                "kaynak": h.kaynak_adi,
                "tarih": h.yayin_tarihi,
                "dayanak_metin": h.dayanak_metin,
                "duygu": h.duygu,
                "guven_skoru": h.guven_skoru,
                "kopya_grup_id": h.kopya_grup_id,
                "url": h.kaynak_url,
            }
            for h in haberler
        ],
    }