from typing import List
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.models import HaberKaydi


def adas_kisileri_ayristir(
    haberler: List[HaberKaydi],
    kurum_veya_unvan_ipuclari: List[str],
    haric_tutulacak_kelimeler: List[str] = None
) -> List[HaberKaydi]:
    """
    Aynı isme sahip farklı kişilerin haberlerini ayıklamak için
    belirlenen kurum, meslek veya unvan anahtar kelimelerini kontrol eder.
    """
    if not kurum_veya_unvan_ipuclari and not haric_tutulacak_kelimeler:
        return haberler

    pozitif_ipuclar = [k.strip().lower() for k in kurum_veya_unvan_ipuclari if k.strip()]
    negatif_ipuclar = [k.strip().lower() for k in (haric_tutulacak_kelimeler or []) if k.strip()]

    filtrelenmis_haberler: List[HaberKaydi] = []

    for haber in haberler:
        arama_alani = f"{haber.baslik} {haber.tam_metin}".lower()

        # 1. Hariç tutulacak (başka bir adaşa ait) kelime geçiyorsa doğrudan ele
        if any(neg in arama_alani for neg in negatif_ipuclar):
            continue

        # 2. Kurum/unvan ipuçlarından en az biri geçiyorsa hedef kişiye aittir
        if not pozitif_ipuclar or any(poz in arama_alani for poz in pozitif_ipuclar):
            filtrelenmis_haberler.append(haber)

    return filtrelenmis_haberler


if __name__ == "__main__":
    # Adaş ayrıştırma senaryosunu test edelim (Örn: Akademisyen Mehmet Yılmaz vs Futbolcu Mehmet Yılmaz)
    test_haberleri = [
        HaberKaydi("1", "Mehmet Yılmaz", "Prof. Dr. Mehmet Yılmaz TÜBİTAK ödülü aldı", "AA", "url1", "2026-05-10", "Ankara Üniversitesi öğretim üyesi Prof. Dr. Mehmet Yılmaz yeni yapay zeka projesini tanıttı."),
        HaberKaydi("2", "Mehmet Yılmaz", "Mehmet Yılmaz yeni takımıyla sözleşme imzaladı", "NTV Spor", "url2", "2026-06-15", "Tecrübeli orta saha oyuncusu Mehmet Yılmaz Süper Lig ekibiyle 2 yıllık anlaşmaya vardı."),
        HaberKaydi("3", "Mehmet Yılmaz", "Doç. Dr. Mehmet Yılmaz sempozyumda konuştu", "TRT Haber", "url3", "2026-07-02", "Bilgisayar mühendisliği bölümünden Mehmet Yılmaz akademik bildiriyi sundu.")
    ]

    # Sadece akademisyen olan Mehmet Yılmaz'ı filtreleyelim
    sonuc = adas_kisileri_ayristir(
        haberler=test_haberleri,
        kurum_veya_unvan_ipuclari=["prof", "doç", "üniversite", "tübitak", "akademik"],
        haric_tutulacak_kelimeler=["futbol", "süper lig", "teknik direktör", "sözleşme"]
    )

    print(f"Filtre sonrası kalan haber sayısı: {len(sonuc)}\n")
    for h in sonuc:
        print(f"✓ ({h.kaynak_adi}) -> {h.baslik}")