from typing import List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import sys
import os

# Ana dizindeki nlp klasörünü doğrudan çalıştırırken bulabilmesi için
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.models import HaberKaydi


def kopya_haberleri_grupla(haberler: List[HaberKaydi], benzerlik_esigi: float = 0.70) -> List[HaberKaydi]:
    """
    Aynı olayın farklı haber sitelerindeki kopyalarını TF-IDF ve Kosinüs Benzerliği
    kullanarak tespit eder ve aynı kopya_grup_id değerini atar.
    """
    if not haberler:
        return haberler

    if len(haberler) == 1:
        haberler[0].kopya_grup_id = "grup_1"
        return haberler

    # Karşılaştırma için başlık ve tam metni birleştir
    dokumanlar = [f"{h.baslik} {h.tam_metin}".lower() for h in haberler]

    # Türkçe karakter ve kelime bazlı TF-IDF matrisi oluştur
    vektorlestirici = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    tfidf_matrisi = vektorlestirici.fit_transform(dokumanlar)

    # Tüm haberlerin birbiriyle benzerlik matrisini hesapla (N x N)
    benzerlik_matrisi = cosine_similarity(tfidf_matrisi)

    grup_sayaci = 1
    for i in range(len(haberler)):
        # Zaten bir gruba dahil edildiyse atla
        if haberler[i].kopya_grup_id is not None:
            continue

        mevcut_grup_id = f"grup_{grup_sayaci}"
        haberler[i].kopya_grup_id = mevcut_grup_id

        # Kendisinden sonra gelen haberlerle benzerliğini kontrol et
        for j in range(i + 1, len(haberler)):
            if haberler[j].kopya_grup_id is None and benzerlik_matrisi[i][j] >= benzerlik_esigi:
                haberler[j].kopya_grup_id = mevcut_grup_id

        grup_sayaci += 1

    return haberler


if __name__ == "__main__":
    # Kopya gruplama algoritmasını test edelim
    ornek_liste = [
        HaberKaydi("1", "Aziz Sancar", "Aziz Sancar'ın doğduğu ev müze oldu", "Anka Haber", "url1", "2026-10-21", "Prof. Dr. Aziz Sancar'ın Mardin Savur'daki doğduğu ev müze olarak açıldı."),
        HaberKaydi("2", "Aziz Sancar", "Nobel ödüllü Aziz Sancar'ın doğduğu ev müze olarak açıldı", "NTV", "url2", "2026-10-21", "Prof. Dr. Aziz Sancar'ın Mardin Savur'daki doğduğu ev törenle müze olarak açıldı."),
        HaberKaydi("3", "Aziz Sancar", "Aziz Sancar Diyarbakır'da beyin kanseri çalışmasını anlattı", "AA", "url3", "2026-10-22", "Nobel ödüllü bilim insanı Aziz Sancar yeni beyin kanseri araştırmasının detaylarını paylaştı.")
    ]

    sonuc = kopya_haberleri_grupla(ornek_liste, benzerlik_esigi=0.45)
    for h in sonuc:
        print(f"[{h.kopya_grup_id}] ({h.kaynak_adi}) -> {h.baslik}")