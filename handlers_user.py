"""Ishtirokchilar (o‘quvchilar va ustozlar) uchun bot handlerlari."""

import html
import re

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import ADMIN_IDS, DIRECTION_MAP, ENABLE_GROUP_CHECK, FINAL_EVENT_INFO, STATUS_LABELS, grade_band_label
import database as db
import group_notify
import keyboards as kb
import texts

router = Router()


class SubmitFSM(StatesGroup):
    full_name = State()
    school = State()
    grade = State()
    phone = State()
    direction = State()
    waiting_file = State()


class FeedbackFSM(StatesGroup):
    waiting_text = State()


def _menu_for(user_id: int):
    return kb.main_menu_kb(is_admin=user_id in ADMIN_IDS, is_jury=db.is_jury(user_id))


async def _get_missing_groups(bot, user_id: int) -> tuple[list, bool]:
    """Foydalanuvchi qo‘shilmagan majburiy guruhlar ro‘yxatini va bog‘lanmagan guruh bor-yo‘qligini qaytaradi."""
    if not ENABLE_GROUP_CHECK:
        return [], False
    groups = db.list_required_groups()
    if not groups:
        return [], False

    missing = []
    has_unlinked = False
    for g in groups:
        cid = g["chat_id"]
        if cid is None:
            has_unlinked = True
            missing.append(g)
            continue
        try:
            member = await bot.get_chat_member(cid, user_id)
            joined = member.status in ("member", "administrator", "creator") or (
                member.status == "restricted" and getattr(member, "is_member", False)
            )
            if not joined:
                missing.append(g)
        except Exception:
            missing.append(g)
    return missing, has_unlinked


async def _ensure_joined(bot, user_id: int, reply_target: Message) -> bool:
    missing, has_unlinked = await _get_missing_groups(bot, user_id)
    if not missing:
        return True

    if has_unlinked:
        if user_id in ADMIN_IDS:
            await reply_target.answer(
                "ℹ️ <b>Admin eslatmasi:</b> Majburiy guruhlardan biri hali botga bog‘lanmagan.\n"
                "Botni o‘sha guruhga qo‘shib <b>Admin</b> qiling (yoki guruh ichida <code>/bindgroup</code> yuboring).\n"
                "Siz asosiy admin sifatida menyudan bemalol foydalanishingiz mumkin.",
                reply_markup=_menu_for(user_id),
            )
            return True
        await group_notify.notify_admins_text(
            bot,
            "⚠️ Foydalanuvchi botga kirdi, lekin majburiy guruhga bot hali qo‘shilmagan!\n"
            "Iltimos, @yosh_istedodlar_sherobod_bot ni majburiy guruhga qo‘shib Admin qiling.",
        )

    await reply_target.answer(
        "🔒 <b>Botdan foydalanish uchun quyidagi guruh(lar)ga qo‘shilishingiz shart!</b>\n\n"
        "Avval guruhga qo‘shiling, so‘ng <b>«✅ Tekshirish»</b> tugmasini bosing 👇",
        reply_markup=kb.join_groups_kb(missing),
    )
    return False


@router.message(CommandStart(), F.chat.type == "private")
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    u = message.from_user
    is_new = db.upsert_user(u.id, u.username, u.full_name)
    if is_new and u.id not in ADMIN_IDS:
        await group_notify.post_new_user(message.bot, u)

    if not await _ensure_joined(message.bot, u.id, message):
        return
    await message.answer(texts.WELCOME_TEXT, reply_markup=_menu_for(u.id))


@router.callback_query(F.data == "check_join")
async def check_join_cb(call: CallbackQuery) -> None:
    u = call.from_user
    missing, has_unlinked = await _get_missing_groups(call.bot, u.id)
    if missing:
        if has_unlinked and u.id in ADMIN_IDS:
            await call.message.answer(
                "ℹ️ Guruhga bot hali qo‘shilmagan, lekin siz admin sifatida menyudan foydalanishingiz mumkin.",
                reply_markup=_menu_for(u.id),
            )
            await call.answer()
            return
        await call.answer("❌ Siz hali barcha guruhlarga qo‘shilmadingiz!", show_alert=True)
        await call.message.answer(
            "⚠️ <b>Siz hali guruh(lar)ga qo‘shilmagansiz!</b>\n\n"
            "Iltimos, pastdagi tugma orqali guruhga qo‘shiling va qayta <b>«✅ Tekshirish»</b> tugmasini bosing 👇",
            reply_markup=kb.join_groups_kb(missing),
        )
        return

    await call.answer("✅ Obuna tasdiqlandi!")
    await call.message.answer(
        "✅ <b>Guruhga qo‘shilganingiz tasdiqlandi!</b>\n\n" + texts.WELCOME_TEXT,
        reply_markup=_menu_for(u.id),
    )


@router.message(Command("myid"), F.chat.type == "private")
async def cmd_myid(message: Message) -> None:
    await message.answer(f"🆔 Sizning Telegram ID raqamingiz: <code>{message.from_user.id}</code>")


@router.message(F.text == "❌ Bekor qilish", F.chat.type == "private")
async def cancel_any(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Amal bekor qilindi. Asosiy menyudasiz.", reply_markup=_menu_for(message.from_user.id))


# --- Festival haqida va Nizom ma'lumotlari ---

@router.message(F.text == "📜 Festival haqida", F.chat.type == "private")
async def show_about(message: Message) -> None:
    if not await _ensure_joined(message.bot, message.from_user.id, message):
        return
    await message.answer(texts.ABOUT_TEXT, reply_markup=kb.about_inline_kb())


@router.message(F.text == "📊 Baholash mezonlari", F.chat.type == "private")
async def show_criteria(message: Message) -> None:
    if not await _ensure_joined(message.bot, message.from_user.id, message):
        return
    await message.answer(texts.CRITERIA_TEXT, reply_markup=_menu_for(message.from_user.id))


@router.callback_query(F.data.startswith("info:"))
async def info_callback(call: CallbackQuery) -> None:
    topic = call.data.split(":", 1)[1]
    mapping = {
        "directions": texts.DIRECTIONS_TEXT,
        "stages": texts.STAGES_TEXT,
        "criteria": texts.CRITERIA_TEXT,
        "rules": texts.RULES_TEXT,
    }
    text = mapping.get(topic, texts.ABOUT_TEXT)
    await call.message.answer(text, reply_markup=kb.about_inline_kb())
    await call.answer()


# --- Yagona "Ijodiy ish yuborish" oqimi ---

@router.message(F.text == "📤 Ijodiy ish yuborish", F.chat.type == "private")
async def start_submit(message: Message, state: FSMContext) -> None:
    await state.clear()
    u = message.from_user
    db.upsert_user(u.id, u.username, u.full_name)
    if not await _ensure_joined(message.bot, u.id, message):
        return

    apps = db.get_user_applications(u.id)
    rejected = [a for a in apps if a["status"] == "rejected"]
    if rejected:
        rows = []
        for a in rejected:
            d = DIRECTION_MAP.get(a["direction_key"])
            title = d.title if d else a["direction_key"]
            rows.append([InlineKeyboardButton(text=f"♻️ Qayta yuborish: #YS-{a['id']:04d} ({title})", callback_data=f"resubmit:{a['id']}")])
        rows.append([InlineKeyboardButton(text="➕ Yangi ijodiy ish yuborish", callback_data="new_submit")])
        await message.answer(
            "Sizda qayta yuborish mumkin bo‘lgan rad etilgan ish bor. Qaysi birini tanlaysiz?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        return

    await state.set_state(SubmitFSM.full_name)
    await message.answer(
        "📤 <b>IJODIY ISH YUBORISH (1/5)</b>\n\n"
        "Ishtirokchining <b>familiyasi, ismi va sharifini</b> yozing\n"
        "<i>(Masalan: Karimov Sardorbek Olimovich)</i>:",
        reply_markup=kb.cancel_kb(),
    )


@router.callback_query(F.data == "new_submit")
async def new_submit_cb(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(SubmitFSM.full_name)
    await call.message.answer(
        "📤 <b>IJODIY ISH YUBORISH (1/5)</b>\n\n"
        "Ishtirokchining <b>familiyasi, ismi va sharifini</b> yozing\n"
        "<i>(Masalan: Karimov Sardorbek Olimovich)</i>:",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.callback_query(F.data.startswith("resubmit:"))
async def resubmit_cb(call: CallbackQuery, state: FSMContext) -> None:
    app_id = int(call.data.split(":", 1)[1])
    app = db.get_application(app_id)
    if not app or app["tg_id"] != call.from_user.id or app["status"] != "rejected":
        await call.answer("Bu ariza qayta yuborish uchun mavjud emas.", show_alert=True)
        return
    direction = DIRECTION_MAP[app["direction_key"]]
    await state.set_state(SubmitFSM.waiting_file)
    await state.update_data(resubmit_app_id=app_id, direction_key=app["direction_key"])
    await call.message.answer(
        f"♻️ <b>QAYTA YUBORISH — #YS-{app_id:04d}</b>\n"
        f"🎭 <b>Yo‘nalish:</b> {direction.title}\n\n"
        f"📌 <b>Format talabi:</b> {direction.format_hint}\n\n"
        "Endi tuzatilgan ijodiy ishingizni shu chatga yuboring 👇",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(SubmitFSM.full_name)
async def sub_full_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 4:
        await message.answer("Iltimos, ism-familiya va sharifingizni to‘liqroq kiriting (kamida 4 ta harf).")
        return
    await state.update_data(full_name=name)
    await state.set_state(SubmitFSM.school)
    await message.answer(
        "🏫 <b>MAKTAB (2/5)</b>\n\n"
        "Sherobod tumanidagi qaysi maktabda o‘qiysiz?\n"
        "<i>(Masalan: 32-maktab)</i>:"
    )


@router.message(SubmitFSM.school)
async def sub_school(message: Message, state: FSMContext) -> None:
    school = (message.text or "").strip()
    if len(school) < 2:
        await message.answer("Iltimos, maktab raqami yoki nomini to‘g‘ri kiriting.")
        return
    await state.update_data(school=school)
    await state.set_state(SubmitFSM.grade)
    await message.answer(
        "🎓 <b>SINFINGIZNI TANLANG (3/5)</b>\n\n"
        "<i>1–4-sinflar va 5–11-sinflar alohida toifada ko‘rib chiqiladi:</i>",
        reply_markup=kb.grades_inline_kb(),
    )


@router.callback_query(SubmitFSM.grade, F.data.startswith("reg_grade:"))
async def sub_grade_cb(call: CallbackQuery, state: FSMContext) -> None:
    grade = int(call.data.split(":", 1)[1])
    await state.update_data(grade=grade)
    await state.set_state(SubmitFSM.phone)
    await call.message.answer(
        "📞 <b>TELEFON RAQAM (4/5)</b>\n\n"
        "Bog‘lanish uchun telefon raqamini qo‘lda yozib yuboring\n"
        "<i>(Masalan: +998901234567 yoki ota-onangiz / ustozingiz raqami; agar telefon bo‘lmasa «yo‘q» deb yozing)</i>:",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(SubmitFSM.grade)
async def sub_grade_text(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    match = re.search(r"\d+", raw)
    if not match or not (1 <= int(match.group()) <= 11):
        await message.answer("Iltimos, 1 dan 11 gacha sinf raqamini tanlang yoki yozing.", reply_markup=kb.grades_inline_kb())
        return
    grade = int(match.group())
    await state.update_data(grade=grade)
    await state.set_state(SubmitFSM.phone)
    await message.answer(
        "📞 <b>TELEFON RAQAM (4/5)</b>\n\n"
        "Bog‘lanish uchun telefon raqamini qo‘lda yozib yuboring\n"
        "<i>(Masalan: +998901234567 yoki ota-onangiz / ustozingiz raqami; agar telefon bo‘lmasa «yo‘q» deb yozing)</i>:",
        reply_markup=kb.cancel_kb(),
    )


@router.message(SubmitFSM.phone)
async def sub_phone(message: Message, state: FSMContext) -> None:
    if message.contact and message.contact.phone_number:
        phone = message.contact.phone_number
    else:
        phone = (message.text or "").strip()
        if phone.lower() in ("yo'q", "yo‘q", "yoq", "-"):
            phone = "Ko‘rsatilmagan"
        else:
            digits = re.sub(r"\D", "", phone)
            if len(digits) < 7:
                await message.answer("Telefon raqami noto‘g‘ri ko‘rinadi. Masalan: +998901234567 (yoki «yo‘q» deb yozing).")
                return
    await state.update_data(phone=phone)
    await state.set_state(SubmitFSM.direction)
    await message.answer(
        "🎭 <b>YO‘NALISHNI TANLANG (5/5)</b>\n\nQaysi yo‘nalish bo‘yicha ijodiy ish yubormoqchisiz?",
        reply_markup=kb.directions_inline_kb("sub_dir"),
    )


@router.callback_query(SubmitFSM.direction, F.data.startswith("sub_dir:"))
async def sub_direction_cb(call: CallbackQuery, state: FSMContext) -> None:
    dir_key = call.data.split(":", 1)[1]
    direction = DIRECTION_MAP.get(dir_key)
    if not direction:
        await call.answer("Noto‘g‘ri yo‘nalish", show_alert=True)
        return

    existing = db.get_user_app_by_direction(call.from_user.id, dir_key)
    if existing and existing["status"] not in ("rejected",):
        await call.message.answer(
            f"Siz bu yo‘nalish bo‘yicha allaqachon ijodiy ish yuborgansiz (<b>#YS-{existing['id']:04d}</b>).\n"
            "Natijasini «📂 Mening arizalarim» yoki «🏆 Natijalar» bo‘limida ko‘rishingiz mumkin.",
            reply_markup=_menu_for(call.from_user.id),
        )
        await state.clear()
        await call.answer()
        return

    data = await state.get_data()
    await state.update_data(direction_key=dir_key)
    await state.set_state(SubmitFSM.waiting_file)

    age_group = "1–4-sinflar" if data["grade"] <= 4 else "5–11-sinflar"
    await call.message.answer(
        f"✅ <b>MA’LUMOTLAR TAYYOR</b>\n\n"
        f"👤 <b>F.I.Sh.:</b> {html.escape(data['full_name'])}\n"
        f"🏫 <b>Maktab:</b> {html.escape(data['school'])}\n"
        f"🎓 <b>Sinf:</b> {data['grade']}-sinf ({age_group})\n"
        f"📞 <b>Telefon:</b> {html.escape(data['phone'])}\n"
        f"🎭 <b>Yo‘nalish:</b> {direction.title}\n\n"
        f"📌 <b>Endi ijodiy ishingizni shu chatga yuboring 👇</b>\n"
        f"<i>({direction.format_hint})</i>",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(SubmitFSM.waiting_file)
async def receive_work(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    direction = DIRECTION_MAP[data["direction_key"]]

    work_type: str | None = None
    work_file_id: str | None = None
    work_text: str | None = None
    work_caption: str | None = message.caption

    if message.photo:
        work_type = "photo"
        work_file_id = message.photo[-1].file_id
    elif message.video:
        work_type = "video"
        work_file_id = message.video.file_id
    elif message.document:
        work_type = "document"
        work_file_id = message.document.file_id
    elif message.audio:
        work_type = "audio"
        work_file_id = message.audio.file_id
    elif message.voice:
        work_type = "voice"
        work_file_id = message.voice.file_id
    elif message.text:
        work_type = "text"
        work_text = message.text.strip()

    if not work_type or work_type not in direction.accepted_types:
        await message.answer(
            f"⚠️ Bu yo‘nalish uchun yuborilgan fayl turi mos emas.\n\n"
            f"📌 <b>Talab:</b> {direction.format_hint}"
        )
        return

    resubmit_id = data.get("resubmit_app_id")
    if resubmit_id:
        app_id = int(resubmit_id)
    else:
        app_id = db.create_application(
            tg_id=message.from_user.id,
            full_name=data["full_name"],
            school=data["school"],
            grade=data["grade"],
            phone=data["phone"],
            direction_key=data["direction_key"],
        )

    db.attach_work(app_id, work_type, work_file_id, work_text, work_caption)
    await state.clear()

    await message.answer(
        f"✅ <b>Qabul qilindi!</b>\n\n"
        f"🆔 Ariza raqamingiz: <b>#YS-{app_id:04d}</b>\n"
        f"🎭 Yo‘nalish: {direction.title}\n"
        f"📌 Holat: <i>{STATUS_LABELS['submitted']}</i>",
        reply_markup=_menu_for(message.from_user.id),
    )

    app = db.get_application(app_id)
    if app:
        await group_notify.post_work(message.bot, app)


# --- Mening arizalarim va Natijalar ---

@router.message(F.text == "📂 Mening arizalarim", F.chat.type == "private")
async def my_applications(message: Message) -> None:
    if not await _ensure_joined(message.bot, message.from_user.id, message):
        return
    apps = db.get_user_applications(message.from_user.id)
    if not apps:
        await message.answer(
            "Sizda hali arizalar yo‘q. Qatnashish uchun «📤 Ijodiy ish yuborish» tugmasini bosing.",
            reply_markup=_menu_for(message.from_user.id),
        )
        return

    parts = ["📂 <b>MENING ARIZALARIM</b>\n"]
    for a in apps:
        d = DIRECTION_MAP.get(a["direction_key"])
        dir_title = d.title if d else a["direction_key"]
        status_text = STATUS_LABELS.get(a["status"], a["status"])
        summary = db.get_app_score_summary(a["id"])
        score_line = ""
        if summary["avg_total"] is not None:
            band = grade_band_label(summary["avg_total"])
            score_line = f"\n⭐️ <b>Hakamlar bahosi:</b> {summary['avg_total']} / 100 — <i>{band}</i>"
        reject_line = ""
        if a["status"] == "rejected" and a["reject_reason"]:
            reject_line = f"\n💬 <b>Rad etish sababi:</b> {html.escape(a['reject_reason'])}"
        final_line = ""
        if a["status"] in ("finalist", "winner_1", "winner_2", "winner_3", "special"):
            final_line = f"\n📍 <b>Oflayn bosqich:</b> {html.escape(FINAL_EVENT_INFO)}"

        parts.append(
            f"🆔 <b>#YS-{a['id']:04d}</b> — {dir_title}\n"
            f"🏫 {html.escape(a['school'])}, {a['grade']}-sinf ({a['age_group']})\n"
            f"📌 <b>Holat:</b> {status_text}{score_line}{reject_line}{final_line}"
        )

    await message.answer("\n\n".join(parts), reply_markup=_menu_for(message.from_user.id))


@router.message(F.text == "🏆 Natijalar", F.chat.type == "private")
async def public_results(message: Message) -> None:
    if not await _ensure_joined(message.bot, message.from_user.id, message):
        return
    my_apps = db.get_user_applications(message.from_user.id)
    total_reg = len(my_apps)
    total_submitted = sum(1 for a in my_apps if a["work_type"])
    evaluated_items: list[str] = []
    eval_count = 0
    for a in my_apps:
        d = DIRECTION_MAP.get(a["direction_key"])
        dir_title = d.title if d else a["direction_key"]
        summary = db.get_app_score_summary(a["id"])
        status_text = STATUS_LABELS.get(a["status"], a["status"])
        if summary["avg_total"] is not None:
            eval_count += 1
            evaluated_items.append(
                f"• <b>#YS-{a['id']:04d}</b> ({dir_title}) — <b>{summary['avg_total']} / 100 ball</b>\n"
                f"  Holat: {status_text}"
            )
        else:
            evaluated_items.append(
                f"• <b>#YS-{a['id']:04d}</b> ({dir_title})\n"
                f"  Holat: {status_text}"
            )

    lines = [
        "🏆 <b>NATIJALAR</b>\n",
        "📊 <b>Sizning ko‘rsatkichlaringiz:</b>",
        f"• Topshirilgan arizalaringiz: <b>{total_reg} ta</b>",
        f"• Yuborgan ijodiy ishlaringiz: <b>{total_submitted} ta</b>",
        f"• Baholangan ishlaringiz: <b>{eval_count} ta</b>",
    ]
    if evaluated_items:
        lines.append("\n📋 <b>Arizalaringiz bo‘yicha natijalar:</b>")
        lines.extend(evaluated_items)
    else:
        lines.append("\n<i>Siz hali ijodiy ish yubormagansiz.</i>")

    rows = db.get_public_winners_and_finalists()
    if rows:
        lines.append("\n🏅 <b>Festival g‘oliblari va finalchilari:</b>")
        for r in rows[:25]:
            d = DIRECTION_MAP.get(r["direction_key"])
            dir_title = d.title if d else r["direction_key"]
            badge = STATUS_LABELS.get(r["status"], r["status"])
            score_str = f" — <b>{r['avg_score']} ball</b>" if r["avg_score"] is not None else ""
            lines.append(
                f"{badge}\n"
                f"👤 <b>{html.escape(r['full_name'])}</b> ({html.escape(r['school'])}, {r['grade']}-sinf)\n"
                f"🎭 {dir_title}{score_str}"
            )

    await message.answer("\n".join(lines), reply_markup=_menu_for(message.from_user.id))


@router.message(F.text == "👨‍💻 Bot yaratuvchisi bilan bog‘lanish", F.chat.type == "private")
async def contact_creator(message: Message) -> None:
    if not await _ensure_joined(message.bot, message.from_user.id, message):
        return
    creator_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✉️ Telegramda yozish (@saidamiiir)", url="https://t.me/saidamiiir")]]
    )
    await message.answer(
        "👨‍💻 <b>BOT YARATUVCHISI BILAN BOG‘LANISH</b>\n\n"
        "👤 <b>Ism-familiya:</b> Kamolov Saidamir\n"
        "📞 <b>Telefon:</b> <code>+999902757</code>\n"
        "✈️ <b>Telegram:</b> @saidamiiir",
        reply_markup=creator_kb,
    )


# --- Savol, e'tiroz va taklif yuborish ---

@router.message(F.text == "💬 Savol, e’tiroz va taklif", F.chat.type == "private")
async def start_feedback(message: Message, state: FSMContext) -> None:
    if not await _ensure_joined(message.bot, message.from_user.id, message):
        return
    await state.set_state(FeedbackFSM.waiting_text)
    await message.answer(
        "💬 <b>SAVOL, E’TIROZ YOKI TAKLIF YUBORISH</b>\n\n"
        "Festival bo‘yicha savolingiz, e’tirozingiz yoki taklifingizni yozib yuboring (to‘g‘ridan-to‘g‘ri bosh adminga boradi):",
        reply_markup=kb.cancel_kb(),
    )


@router.message(FeedbackFSM.waiting_text)
async def save_feedback_msg(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if len(text) < 3:
        await message.answer("Iltimos, xabaringizni batafsilroq yozing.")
        return

    u = message.from_user
    fid = db.save_feedback(u.id, u.full_name, text)
    await state.clear()
    await message.answer(
        f"✅ Murojaatingiz (#{fid}) ko‘rib chiqish uchun adminga yuborildi!",
        reply_markup=_menu_for(u.id),
    )
    await group_notify.post_feedback(message.bot, fid, u, text)
