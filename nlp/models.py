from dataclasses import dataclass
from typing import Optional, Literal

DuyguEtiketi = Literal["Olumlu", "Olumsuz", "Nötr", "Karma", "Belirsiz"]

@dataclass
class HaberKaydi:
    """Sistemdeki her bir haber ve kişi eşleşmesi için standart veri modeli."""
    id: str
    hedef_kisi: str
    baslik: str
    kaynak_adi: str
    kaynak_url: str
    yayin_tarihi: str
    tam_metin: str
    dayanak_metin: str = ""
    duygu: DuyguEtiketi = "Nötr"
    guven_skoru: float = 0.0
    incelemeye_ayrildi: bool = False
    kopya_grup_id: Optional[str] = None