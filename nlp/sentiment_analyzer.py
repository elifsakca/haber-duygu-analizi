
from typing import List, Tuple
import re
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.models import HaberKaydi, DuyguEtiketi

# Türkçe haber diline özgü temel duygu sözlüğü (kök/gövde bazlı eşleşme için)
OLUMLU_KELIMELER = {
    "ödül", "başarı", "tebrik", "rekor", "destek", "takdir", "gurur",
    "kazandı", "keşif", "buluş", "yenilik", "geliştirdi", "çözüm", "katkı",
    "onur", "alkış", "yükseldi", "iyileşme", "kurtardı", "öncü", "lider",
    "müze", "anlaşma", "imzaladı", "proje", "yatırım", "seçildi"
}

OLUMSUZ_KELIMELER = {
    "soruşturma", "dava", "ceza", "istifa", "skandal", "tepki", "eleştiri",
    "suçlama", "kriz", "ihmal", "hata", "zarar", "kayıp", "reddetti",
    "görevden", "tutuklama", "gözaltı", "yolsuzluk", "usulsüzlük", "şikayet",
    "yasak", "iptal", "çöktü", "başarısız", "tehlike", "mağdur", "protesto"
}

OLUMSUZLUK_EKLERI_VE_KELIMELERI = {"değil", "yok", "olmadı", "etmedi", "vermedi"}


def kisi_odakli_duygu_hesapla(metin: str, belirsizlik_esigi: float = 0.55) -> Tuple[DuyguEtiketi, float, bool]:
    """
    Verilen dayanak metin içindeki kişi odaklı duyguyu analiz eder.
    Dönüş: (DuyguEtiketi, guven_skoru, incelemeye_ayrildi)
    """
    if not metin or len(metin.strip()) < 10:
        return "Belirsiz", 0.30, True

    kelimeler = re.findall(r"[a-zçğıöşü]+", metin.lower())
    if not kelimeler:
        return "Belirsiz", 0.30, True

    olumlu_sayac = 0
    olumsuz_sayac = 0

    for i, kelime in enumerate(kelimeler):
        # Kendisinden hemen sonra "değil / olmadı" gibi olumsuzluk varsa yönü tersine çevir
        sonraki_olumsuz_mu = (i + 1 < len(kelimeler)) and (kelimeler[i + 1] in OLUMSUZLUK_EKLERI_VE_KELIMELERI)

        if any(kok in kelime for kok in OLUMLU_KELIMELER):
            if sonraki_olumsuz_mu:
                olumsuz_sayac += 1
            else:
                olumlu_sayac += 1

        elif any(kok in kelime for kok in OLUMSUZ_KELIMELER):
            if sonraki_olumsuz_mu:
                olumlu_sayac += 1
            else:
                olumsuz_sayac += 1

    toplam_sinyal = olumlu_sayac + olumsuz_sayac

    # Hiç duygu sinyali yoksa Nötr kabul et
    if toplam_sinyal == 0:
        return "Nötr", 0.75, False

    # Hem olumlu hem olumsuz güçlü sinyal varsa Karma
    if olumlu_sayac > 0 and olumsuz_sayac > 0:
        denge_orani = min(olumlu_sayac, olumsuz_sayac) / max(olumlu_sayac, olumsuz_sayac)
        guven = round(0.60 + (0.30 * denge_orani), 2)
        incele = guven < belirsizlik_esigi
        return ("Belirsiz" if incele else "Karma"), guven, incele

    # Tek yönlü baskın duygu
    if olumlu_sayac > olumsuz_sayac:
        guven = round(min(0.95, 0.65 + (0.10 * olumlu_sayac)), 2)
        incele = guven < belirsizlik_esigi
        return ("Belirsiz" if incele else "Olumlu"), guven, incele

    guven = round(min(0.95, 0.65 + (0.10 * olumsuz_sayac)), 2)
    incele = guven < belirsizlik_esigi
    return ("Belirsiz" if incele else "Olumsuz"), guven, incele


def haberleri_etiketle(haberler: List[HaberKaydi], belirsizlik_esigi: float = 0.55) -> List[HaberKaydi]:
    """Haber listesinin dayanak metinlerini analiz ederek duygu ve güven skorlarını doldurur."""
    for haber in haberler:
        analiz_metni = haber.dayanak_metin if haber.dayanak_metin else haber.baslik
        etiket, skor, incele = kisi_odakli_duygu_hesapla(analiz_metni, belirsizlik_esigi)
        haber.duygu = etiket
        haber.guven_skoru = skor
        haber.incelemeye_ayrildi = incele
    return haberler


if __name__ == "__main__":
    ornekler = [
        HaberKaydi("1", "Aziz Sancar", "Aziz Sancar bilim ödülü kazandı", "AA", "u1", "2026-10-21", "", "Prof. Dr. Aziz Sancar yeni keşfiyle uluslararası bilim ödülü kazandı ve büyük takdir topladı."),
        HaberKaydi("2", "Ahmet Demir", "Ahmet Demir hakkında soruşturma", "NTV", "u2", "2026-08-12", "", "Kurumdaki usulsüzlük iddiaları sonrası Ahmet Demir hakkında soruşturma açıldı ve istifa tepkisi geldi."),
        HaberKaydi("3", "Ayşe Kaya", "Ayşe Kaya ödül aldı ama eleştirildi", "Habertürk", "u3", "2026-09-05", "", "Ayşe Kaya yeni projesiyle ödül kazandı ancak bütçe yönetimi nedeniyle sert eleştiri aldı."),
        HaberKaydi("4", "Mehmet Can", "Mehmet Can toplantıya katıldı", "TRT", "u4", "2026-11-01", "", "Mehmet Can bugün Ankara'da düzenlenen yıllık olağan kurul toplantısına katıldı.")
    ]

    etiketli = haberleri_etiketle(ornekler)
    for h in etiketli:
        print(f"[{h.duygu} | Güven: {h.guven_skoru}] {h.hedef_kisi} -> {h.dayanak_metin}")