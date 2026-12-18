"""Festival boti uchun asosiy sozlamalar, yo‘nalishlar va 100 ballik baholash mezonlari."""

from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


def _parse_id_set(raw: str) -> set[int]:
    ids: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS: set[int] = _parse_id_set(os.getenv("ADMIN_IDS", ""))
DEFAULT_JURY_IDS: set[int] = _parse_id_set(os.getenv("JURY_IDS", ""))
FINAL_EVENT_INFO: str = os.getenv(
    "FINAL_EVENT_INFO",
    "2026-yil dekabr, Sherobod tumani (aniq sana va manzil tashkiliy guruh tomonidan e'lon qilinadi)",
).strip()
ENABLE_GROUP_CHECK: bool = os.getenv("ENABLE_GROUP_CHECK", "false").strip().lower() in ("1", "true", "yes", "on")
GROUP_1_TITLE: str = os.getenv("GROUP_1_TITLE", "1-guruh").strip()
GROUP_1_LINK: str = os.getenv("GROUP_1_LINK", "https://t.me/+da67aI3Vn7c1ZDZi").strip()
_raw_g1_id = os.getenv("GROUP_1_ID", "").strip()
GROUP_1_ID: int | None = int(_raw_g1_id) if _raw_g1_id.lstrip("-").isdigit() else None

DB_PATH: str = os.getenv(
    "DB_PATH",
    os.path.join(os.path.dirname(__file__), "bot_data.db"),
).strip()


@dataclass(frozen=True)
class Direction:
    key: str
    title: str
    accepted_types: tuple[str, ...]
    format_hint: str


DIRECTIONS: tuple[Direction, ...] = (
    Direction(
        key="rasm",
        title="🎨 Eng yaxshi yangi yil rasmi",
        accepted_types=("photo", "document"),
        format_hint="Tasviriy san’at ishingizni sifatli surat (rasm) yoki hujjat ko‘rinishida yuboring.",
    ),
    Direction(
        key="video",
        title="🎬 Eng yaxshi yangi yil videosi",
        accepted_types=("video", "document"),
        format_hint="Yangi yil mavzusidagi videolavhani (video fayl ko‘rinishida) yuboring.",
    ),
    Direction(
        key="tabrik",
        title="💌 Eng yaxshi yangi yil tabrigi",
        accepted_types=("text", "document", "video", "photo"),
        format_hint="Tabrik matnini yozib yuboring yoki elektron hujjat / video / rasm shaklida yuboring.",
    ),
    Direction(
        key="maqola",
        title="📝 Eng yaxshi yangi yil maqolasi",
        accepted_types=("document", "text"),
        format_hint="Maqolangizni elektron hujjat (PDF/Word) yoki matn shaklida yuboring.",
    ),
    Direction(
        key="raqs",
        title="💃 Eng yaxshi raqqosa",
        accepted_types=("video",),
        format_hint="Raqs ijroingizni videolavha shaklida yuboring.",
    ),
    Direction(
        key="qoshiq",
        title="🎤 Eng yaxshi yangi yil qo‘shig‘i",
        accepted_types=("video", "audio", "voice"),
        format_hint="Qo‘shiq ijroingizni videolavha (yoki audio) shaklida yuboring.",
    ),
    Direction(
        key="sherxon",
        title="📖 Eng yaxshi she’rxon",
        accepted_types=("video", "audio", "voice", "document", "text"),
        format_hint="She’rxonlik chiqishingizni videolavha shaklida (yoki mualliflik she’rini hujjat/matn ko‘rinishida) yuboring.",
    ),
    Direction(
        key="bezak",
        title="✨ Eng kreativ yangi yil bezagi",
        accepted_types=("photo", "video"),
        format_hint="O‘zingiz yasagan kreativ bezakning surati yoki qisqa videosini yuboring.",
    ),
)

DIRECTION_MAP: dict[str, Direction] = {d.key: d for d in DIRECTIONS}


@dataclass(frozen=True)
class Criterion:
    key: str
    title: str
    max_score: int
    description: str


# Nizom bo'yicha 100 ballik baholash mezonlari (jami 100 ball)
CRITERIA: tuple[Criterion, ...] = (
    Criterion("creativity", "Ijodiy yondashuv va o‘ziga xoslik", 25, "Ishning yangiligi, noodatiy g‘oya va shaxsiy yondashuv"),
    Criterion("relevance", "Mazmun va g‘oyaning dolzarbligi", 20, "Ishning mazmuni, mavzuning yoritilishi va tarbiyaviy ahamiyati"),
    Criterion("skill", "Mahorat va ijro sifati", 20, "Ishtirokchining bilim, ko‘nikma va amaliy mahorati"),
    Criterion("innovation", "Mustaqil fikrlash va innovatsion yondashuv", 15, "Shaxsiy fikr, yangi yechim va mustaqil izlanish"),
    Criterion("presentation", "Taqdimot sifati", 10, "Ishni tushunarli, tartibli va ta’sirchan namoyish etish"),
    Criterion("impression", "Umumiy taassurot va ijodiy salohiyat", 10, "Ishning umumiy saviyasi va kelgusida rivojlanish imkoniyati"),
)


STATUS_LABELS: dict[str, str] = {
    "registered": "📝 Ro‘yxatdan o‘tilgan (ijodiy ish hali yuborilmagan)",
    "submitted": "⏳ Saralash kutilmoqda (tashkiliy guruh tekshiruvida)",
    "approved": "✅ Tasdiqlangan (hakamlar hay’ati baholashiga yuborildi)",
    "rejected": "❌ Rad etilgan (tuzatib qayta yuborish mumkin)",
    "finalist": "🌟 FINALCHI (yakuniy oflayn bosqichga tavsiya etildi)",
    "winner_1": "🥇 1-O‘RIN G‘OLIBI",
    "winner_2": "🥈 2-O‘RIN G‘OLIBI",
    "winner_3": "🥉 3-O‘RIN G‘OLIBI",
    "special": "🏆 MAXSUS NOMINATSIYA SOHIBI",
}


def grade_band_label(score: float) -> str:
    if score >= 90:
        return "Yuqori natija (90–100 ball)"
    if score >= 80:
        return "Juda yaxshi natija (80–89 ball)"
    if score >= 70:
        return "Yaxshi natija (70–79 ball)"
    if score >= 60:
        return "Qoniqarli natija (60–69 ball)"
    return "Belgilangan talablarga yetarli darajada javob bermagan (60 balldan past)"
