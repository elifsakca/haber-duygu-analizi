import pandas as pd
from typing import Dict, Any
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.sentiment_analyzer import kisi_odakli_duygu_hesapla

# Hugging Face / Kaggle açık Türkçe duygu analizi veri seti bağlantısı
ACIK_VERI_SETI_URL = "https://huggingface.co/datasets/winvoker/turkish-sentiment-analysis-dataset/resolve/main/test.csv"

ETIKET_ESLEME = {
    "Positive": "Olumlu",
    "Negative": "Olumsuz",
    "Notr": "Nötr"
}


def veri_seti_yukle_ve_kiyasla(ornek_sayisi: int = 90, belirsizlik_esigi: float = 0.55) -> Dict[str, Any]:
    """
    Açık Türkçe duygu analizi veri setinden örnekleri çeker, modelin tahminleriyle
    kıyaslar ve belirsiz sonuçları ayırarak doğruluk raporu üretir.
    """
    kayit_yolu = os.path.join("data", "turkce_dogrulama_ornegi.csv")
    os.makedirs("data", exist_ok=True)

    df = None
    try:
        # Eğer dosya zaten varsa ve içinde 'label' ile 'text' sütunları tamamsa onu kullan
        if os.path.exists(kayit_yolu):
            gecici_df = pd.read_csv(kayit_yolu)
            if "label" in gecici_df.columns and "text" in gecici_df.columns:
                df = gecici_df

        # Dosya yoksa veya sütunları eksikse internetten yeniden indir
        if df is None:
            print("İnternetten açık Türkçe duygu veri seti indiriliyor...")
            ham_df = pd.read_csv(ACIK_VERI_SETI_URL)
            parca_sayisi = ornek_sayisi // 3
            parcalar = []
            for sinif in ["Positive", "Negative", "Notr"]:
                sinif_df = ham_df[ham_df["label"] == sinif]
                if not sinif_df.empty:
                    parcalar.append(sinif_df.sample(min(len(sinif_df), parca_sayisi), random_state=42))
            df = pd.concat(parcalar, ignore_index=True)
            df.to_csv(kayit_yolu, index=False, encoding="utf-8-sig")
    except Exception as e:
        print(f"Uzak veri setine erişilemedi ({e}), yerleşik Türkçe test seti kullanılıyor.")
        df = pd.DataFrame({
            "text": [
                "Prof. Dr. Aziz Sancar uluslararası bilim ödülü kazandı ve büyük takdir topladı.",
                "Kurumdaki usulsüzlük iddiaları sonrası yönetici hakkında soruşturma açıldı.",
                "Yıllık olağan kurul toplantısı bugün Ankara'da gerçekleştirildi.",
                "Yeni proje büyük başarı getirdi ancak bütçe aşımı nedeniyle eleştiri aldı.",
                "Bakanlık yeni yatırım ve destek paketini kamuoyuna duyurdu.",
                "İhmal ve hata nedeniyle şirket büyük zarar açıkladı."
            ],
            "label": ["Positive", "Negative", "Notr", "Positive", "Positive", "Negative"]
        })

    toplam = len(df)
    dogru_tahmin = 0
    belirsiz_sayisi = 0
    kesin_karar_sayisi = 0

    for _, satir in df.iterrows():
        metin = str(satir["text"])
        gercek_etiket = ETIKET_ESLEME.get(str(satir["label"]), "Nötr")

        tahmin, _, incele = kisi_odakli_duygu_hesapla(metin, belirsizlik_esigi=belirsizlik_esigi)

        if incele or tahmin == "Belirsiz":
            belirsiz_sayisi += 1
        else:
            kesin_karar_sayisi += 1
            if tahmin == gercek_etiket:
                dogru_tahmin += 1

    dogruluk_orani = round((dogru_tahmin / kesin_karar_sayisi) * 100, 2) if kesin_karar_sayisi > 0 else 0.0
    belirsiz_orani = round((belirsiz_sayisi / toplam) * 100, 2) if toplam > 0 else 0.0

    return {
        "toplam_ornek": toplam,
        "kesin_karar": kesin_karar_sayisi,
        "belirsiz_ayrilan": belirsiz_sayisi,
        "dogru_eslesme": dogru_tahmin,
        "dogruluk_yuzdesi": dogruluk_orani,
        "belirsiz_yuzdesi": belirsiz_orani
    }


if __name__ == "__main__":
    rapor = veri_seti_yukle_ve_kiyasla(ornek_sayisi=90, belirsizlik_esigi=0.55)
    print("\n--- MODEL DOĞRULAMA VE KIYASLAMA RAPORU ---")
    print(f"Toplam İncelenen Örnek : {rapor['toplam_ornek']}")
    print(f"Net Etiketlenen Kayıt  : {rapor['kesin_karar']}")
    print(f"Belirsiz (İnceleme)    : {rapor['belirsiz_ayrilan']} (%{rapor['belirsiz_yuzdesi']})")
    print(f"Doğru Eşleşme Sayısı   : {rapor['dogru_eslesme']}")
    print(f"Net Doğruluk Oranı     : %{rapor['dogruluk_yuzdesi']}")