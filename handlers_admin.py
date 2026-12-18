"""Tashkiliy guruh (faqat asosiy admin) va Hakamlar hay’ati handlerlari."""

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BufferedInputFile,
    CallbackQuery,
    ChatMemberUpdated,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import ADMIN_IDS, CRITERIA, DIRECTION_MAP, FINAL_EVENT_INFO, STATUS_LABELS, grade_band_label
import database as db
import group_notify
import keyboards as kb

router = Router()


class RejectFSM(StatesGroup):
    waiting_reason = State()


class JuryEvalFSM(StatesGroup):
    scoring = State()
    comment = State()


class BroadcastFSM(StatesGroup):
    waiting_message = State()


class JuryAdminFSM(StatesGroup):
    waiting_add = State()
    waiting_remove = State()


class ReqGroupFSM(StatesGroup):
    waiting_add = State()
    waiting_remove = State()


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def _is_jury_or_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS or db.is_jury(user_id)


# --- Majburiy guruhlarni botga bog‘lash (avtomatik va /bindgroup) ---

@router.my_chat_member()
async def on_bot_added_to_group(event: ChatMemberUpdated) -> None:
    if event.chat.type not in ("group", "supergroup"):
        return
    if event.new_chat_member.status not in ("member", "administrator"):
        return

    bound = db.bind_first_unlinked_group(event.chat.id)
    if bound:
        await group_notify.notify_admins_text(
            event.bot,
            f"✅ <b>«{html.escape(bound['title'])}»</b> muvaffaqiyatli botga bog‘landi!\n"
            f"Guruh nomi: {html.escape(event.chat.title or '-')}\n"
            f"Chat ID: <code>{event.chat.id}</code>\n\n"
            "Endi foydalanuvchilar bu guruhga qo‘shilmaguncha botdan foydalana olmaydi.",
        )


@router.message(Command("bindgroup"))
async def cmd_bindgroup(message: Message) -> None:
    if message.chat.type not in ("group", "supergroup"):
        await message.answer("ℹ️ Bu buyruqni bot qo‘shilgan majburiy guruh ichida yuboring.")
        return
    if not _is_admin(message.from_user.id):
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1 and parts[1].strip().isdigit():
        row_id = int(parts[1].strip())
        ok = db.bind_required_group_chat_id(row_id, message.chat.id)
        txt = (
            f"✅ Guruh (ID: <code>{message.chat.id}</code>) #{row_id} raqamli majburiy guruhga bog‘landi!"
            if ok
            else f"⚠️ #{row_id} raqamli majburiy guruh topilmadi."
        )
    else:
        bound = db.bind_first_unlinked_group(message.chat.id)
        txt = (
            f"✅ Guruh (ID: <code>{message.chat.id}</code>) «{bound['title']}» ga bog‘landi!"
            if bound
            else f"ℹ️ Bog‘lanmagan guruh qolmagan (Chat ID: <code>{message.chat.id}</code>)."
        )
    await group_notify.notify_admins_text(message.bot, txt)


# --- Admin menyu ---

@router.message(Command("admin"), F.chat.type == "private")
@router.message(F.text == "🛡 Tashkiliy panel", F.chat.type == "private")
async def admin_panel(message: Message, state: FSMContext) -> None:
    await state.clear()
    if not _is_admin(message.from_user.id):
        await message.answer("⛔ Bu bo‘lim faqat asosiy admin uchun.")
        return
    await message.answer("🛡 <b>BOSH ADMIN PANELI</b>", reply_markup=kb.admin_menu_kb())


@router.message(Command("statistika"), F.chat.type == "private")
async def cmd_statistika(message: Message) -> None:
    if not _is_jury_or_admin(message.from_user.id):
        await message.answer("⛔ Bu buyruq faqat admin va hakamlar hay’ati uchun.")
        return
    markup = kb.admin_menu_kb() if _is_admin(message.from_user.id) else None
    await message.answer(_build_stats_text(), reply_markup=markup)


@router.message(Command("top"), F.chat.type == "private")
async def cmd_top(message: Message) -> None:
    if not _is_jury_or_admin(message.from_user.id):
        await message.answer("⛔ Bu buyruq faqat admin va hakamlar hay’ati uchun.")
        return
    top = db.get_top_activity(limit=10)
    lines = ["🔥 <b>FAOL ISHTIROKCHILAR VA ENG YAXSHI ISHLAR</b>\n"]

    lines.append("📤 <b>Eng ko‘p ijodiy ish yuklagan o‘quvchilar:</b>")
    if top["top_submitters"]:
        for idx, r in enumerate(top["top_submitters"], start=1):
            lines.append(
                f"{idx}. <b>{html.escape(r['full_name'])}</b> ({html.escape(r['school'])}) — "
                f"<b>{r['submitted_works']} ta</b> ish ({r['total_apps']} ta ariza)"
            )
    else:
        lines.append("<i>Hali ma’lumot yo‘q</i>")

    lines.append("\n🏫 <b>Eng faol maktablar:</b>")
    if top["top_schools"]:
        for idx, r in enumerate(top["top_schools"], start=1):
            lines.append(
                f"{idx}. <b>{html.escape(r['school'])}</b> — "
                f"<b>{r['submitted_works']} ta</b> ish / {r['total_apps']} ta ariza"
            )
    else:
        lines.append("<i>Hali ma’lumot yo‘q</i>")

    lines.append("\n⭐️ <b>Eng yuqori ball olgan (yoqimli) ishlar:</b>")
    if top["top_scored"]:
        for idx, r in enumerate(top["top_scored"], start=1):
            d = DIRECTION_MAP.get(r["direction_key"])
            dir_title = d.title if d else r["direction_key"]
            lines.append(
                f"{idx}. <b>#YS-{r['id']:04d}</b> {html.escape(r['full_name'])} ({html.escape(r['school'])})\n"
                f"   🎭 {dir_title} — <b>{r['avg_score']}/100 ball</b> ({r['eval_count']} hakam)"
            )
    else:
        lines.append("<i>Hali baholangan ishlar yo‘q</i>")

    markup = kb.admin_menu_kb() if _is_admin(message.from_user.id) else None
    await message.answer("\n".join(lines), reply_markup=markup)


@router.callback_query(F.data == "adm:menu")
async def admin_menu_cb(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await call.message.answer("🛡 <b>BOSH ADMIN PANELI</b>", reply_markup=kb.admin_menu_kb())
    await call.answer()


# --- 4-bosqich: Saralash ---

@router.callback_query(F.data == "adm:queue")
async def admin_queue(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    rows = db.list_applications_by_status(("submitted",), limit=20)
    if not rows:
        await call.message.answer("✅ Saralash navbatida yangi ishlar yo‘q.", reply_markup=kb.admin_menu_kb())
        await call.answer()
        return

    buttons = []
    for r in rows:
        d = DIRECTION_MAP.get(r["direction_key"])
        dir_short = d.title if d else r["direction_key"]
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"#YS-{r['id']:04d} | {r['full_name']} | {dir_short}",
                    callback_data=f"adm:view:{r['id']}",
                )
            ]
        )
    buttons.append([InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")])
    await call.message.answer(
        f"📥 <b>Saralash navbati ({len(rows)} ta ish):</b>\nKo‘rish uchun birini tanlang:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await call.answer()


@router.callback_query(F.data.startswith("adm:view:"))
async def admin_view_app(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    app_id = int(call.data.split(":", 2)[2])
    app = db.get_application(app_id)
    if not app:
        await call.answer("Ariza topilmadi", show_alert=True)
        return
    await group_notify.send_work_to_chat(call.bot, call.from_user.id, app)
    await call.message.answer(
        f"Holat: <b>{STATUS_LABELS.get(app['status'], app['status'])}</b>\nTanlang:",
        reply_markup=kb.screening_kb(app_id),
    )
    await call.answer()


@router.callback_query(F.data.startswith("scr:approve:"))
async def screen_approve(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    app_id = int(call.data.split(":", 2)[2])
    app = db.get_application(app_id)
    if not app:
        await call.answer("Topilmadi", show_alert=True)
        return
    db.set_application_status(app_id, "approved")
    await call.message.answer(f"✅ Ariza <b>#YS-{app_id:04d}</b> ({html.escape(app['full_name'])}) tasdiqlandi va hakamlar hay’atiga yuborildi.")

    try:
        await call.bot.send_message(
            app["tg_id"],
            f"✅ <b>Tabriklaymiz!</b>\n"
            f"Sizning <b>#YS-{app_id:04d}</b> raqamli ijodiy ishingiz saralashdan muvaffaqiyatli o‘tdi "
            f"va <b>hakamlar hay’ati baholashiga</b> yuborildi!",
        )
    except Exception:
        pass
    await call.answer("Tasdiqlandi!")


@router.callback_query(F.data.startswith("scr:reject:"))
async def screen_reject_start(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    app_id = int(call.data.split(":", 2)[2])
    await state.set_state(RejectFSM.waiting_reason)
    await state.update_data(reject_app_id=app_id)
    await call.message.answer(
        f"❌ Ariza <b>#YS-{app_id:04d}</b> ni rad etish sababini yozing\n"
        "<i>(Masalan: Video sifati past yoki yo‘nalish talabiga mos emas)</i>:",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(RejectFSM.waiting_reason)
async def screen_reject_save(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    reason = (message.text or "").strip()
    data = await state.get_data()
    app_id = data["reject_app_id"]
    app = db.get_application(app_id)
    db.set_application_status(app_id, "rejected", reason)
    await state.clear()

    await message.answer(
        f"❌ Ariza <b>#YS-{app_id:04d}</b> rad etildi.\n📌 Sabab: {html.escape(reason)}",
        reply_markup=kb.main_menu_kb(is_admin=True, is_jury=db.is_jury(message.from_user.id)),
    )
    if app:
        try:
            await message.bot.send_message(
                app["tg_id"],
                f"❌ <b>Arizangiz (#YS-{app_id:04d}) qayta ishlashga qaytarildi.</b>\n"
                f"📌 <b>Sabab:</b> {html.escape(reason)}\n\n"
                "Kamchilikni tuzatib, «📤 Ijodiy ish yuborish» tugmasi orqali qaytadan yuborishingiz mumkin.",
            )
        except Exception:
            pass


# --- 5-bosqich: Hakamlar hay'ati baholashi (100 ballik tizim) ---

@router.message(Command("hakam"), F.chat.type == "private")
@router.message(F.text == "⚖️ Hakamlar paneli", F.chat.type == "private")
async def jury_panel(message: Message, state: FSMContext) -> None:
    await state.clear()
    if not _is_jury_or_admin(message.from_user.id):
        await message.answer("⛔ Bu bo‘lim faqat hakamlar hay’ati a’zolari uchun.")
        return

    rows = db.list_pending_for_jury(message.from_user.id, limit=20)
    if not rows:
        await message.answer("✅ Siz uchun baholanmagan ishlar qolmadi. Barcha tasdiqlangan ishlarni baholab bo‘lgansiz!")
        return

    buttons = []
    for r in rows:
        d = DIRECTION_MAP.get(r["direction_key"])
        dir_title = d.title if d else r["direction_key"]
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"#YS-{r['id']:04d} | {r['age_group']} | {dir_title}",
                    callback_data=f"jeval:{r['id']}",
                )
            ]
        )
    await message.answer(
        f"⚖️ <b>HAKAMLAR HAY’ATI PANELI</b>\n\nBaholash uchun navbatdagi ishlar ({len(rows)} ta):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("jeval:"))
async def jury_start_eval(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_jury_or_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    app_id = int(call.data.split(":", 1)[1])
    app = db.get_application(app_id)
    if not app:
        await call.answer("Topilmadi", show_alert=True)
        return

    await group_notify.send_work_to_chat(call.bot, call.from_user.id, app)
    await state.set_state(JuryEvalFSM.scoring)
    await state.update_data(eval_app_id=app_id, crit_index=0, scores={})

    c = CRITERIA[0]
    await call.message.answer(
        f"⚖️ <b>BAHOLASH (1/{len(CRITERIA)}) — #YS-{app_id:04d}</b>\n\n"
        f"📌 <b>{c.title}</b> (maksimal: <b>{c.max_score} ball</b>)\n"
        f"<i>{c.description}</i>\n\n"
        f"0 dan {c.max_score} gacha ball kiriting yoki tugmani bosing:",
        reply_markup=kb.jury_score_presets_kb(c.max_score),
    )
    await call.answer()


async def _advance_criterion(target_msg: Message, state: FSMContext, score: int) -> None:
    data = await state.get_data()
    idx = data["crit_index"]
    scores: dict[str, int] = data["scores"]
    c = CRITERIA[idx]
    if not (0 <= score <= c.max_score):
        await target_msg.answer(f"⚠️ Ball 0 dan {c.max_score} gacha bo‘lishi kerak!")
        return

    scores[c.key] = score
    idx += 1
    if idx < len(CRITERIA):
        await state.update_data(crit_index=idx, scores=scores)
        next_c = CRITERIA[idx]
        await target_msg.answer(
            f"⚖️ <b>BAHOLASH ({idx + 1}/{len(CRITERIA)}) — #YS-{data['eval_app_id']:04d}</b>\n\n"
            f"📌 <b>{next_c.title}</b> (maksimal: <b>{next_c.max_score} ball</b>)\n"
            f"<i>{next_c.description}</i>\n\n"
            f"0 dan {next_c.max_score} gacha ball kiriting yoki tugmani bosing:",
            reply_markup=kb.jury_score_presets_kb(next_c.max_score),
        )
    else:
        await state.update_data(scores=scores)
        await state.set_state(JuryEvalFSM.comment)
        total = sum(scores.values())
        await target_msg.answer(
            f"📊 Umumiy ball: <b>{total} / 100</b> ({grade_band_label(total)})\n\n"
            "Agar xohlasangiz qisqa hakam izohini yozing yoki «⏭ Izohsiz saqlash» tugmasini bosing:",
            reply_markup=kb.jury_skip_comment_kb(),
        )


@router.callback_query(JuryEvalFSM.scoring, F.data.startswith("jscore:"))
async def jury_score_cb(call: CallbackQuery, state: FSMContext) -> None:
    val = call.data.split(":", 1)[1]
    if val == "cancel":
        await state.clear()
        await call.message.answer("Baholash bekor qilindi.")
        await call.answer()
        return
    await _advance_criterion(call.message, state, int(val))
    await call.answer()


@router.message(JuryEvalFSM.scoring)
async def jury_score_msg(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer("Iltimos, butun son (raqam) kiriting yoki pastdagi tugmalardan birini bosing.")
        return
    await _advance_criterion(message, state, int(raw))


@router.callback_query(JuryEvalFSM.comment, F.data == "jcomment:skip")
async def jury_comment_skip(call: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    app_id = data["eval_app_id"]
    total = db.save_evaluation(app_id, call.from_user.id, data["scores"], comment="")
    await state.clear()
    await call.message.answer(
        f"✅ <b>Baho saqlandi!</b> Ariza <b>#YS-{app_id:04d}</b> — <b>{total}/100 ball</b>.\n"
        "Keyingi ishni ko‘rish uchun «⚖️ Hakamlar paneli» tugmasini bosing."
    )
    app = db.get_application(app_id)
    if app and call.from_user.id not in ADMIN_IDS:
        summary = db.get_app_score_summary(app_id)
        await group_notify.notify_admins_text(
            call.bot,
            f"⚖️ <b>Hakam baho qo‘ydi</b>\n"
            f"🆔 <b>#YS-{app_id:04d}</b> — {html.escape(app['full_name'])}\n"
            f"📊 Yangi baho: <b>{total}/100</b> | O‘rtacha: <b>{summary['avg_total']}/100</b>",
        )
    await call.answer("Saqlandi!")


@router.message(JuryEvalFSM.comment)
async def jury_comment_text(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    app_id = data["eval_app_id"]
    comment = (message.text or "").strip()
    total = db.save_evaluation(app_id, message.from_user.id, data["scores"], comment=comment)
    await state.clear()
    await message.answer(
        f"✅ <b>Baho va izoh saqlandi!</b> Ariza <b>#YS-{app_id:04d}</b> — <b>{total}/100 ball</b>.\n"
        "Keyingi ishni ko‘rish uchun «⚖️ Hakamlar paneli» tugmasini bosing."
    )
    app = db.get_application(app_id)
    if app and message.from_user.id not in ADMIN_IDS:
        summary = db.get_app_score_summary(app_id)
        await group_notify.notify_admins_text(
            message.bot,
            f"⚖️ <b>Hakam baho qo‘ydi</b>\n"
            f"🆔 <b>#YS-{app_id:04d}</b> — {html.escape(app['full_name'])}\n"
            f"📊 Yangi baho: <b>{total}/100</b> | O‘rtacha: <b>{summary['avg_total']}/100</b>\n"
            f"💬 <i>{html.escape(comment)}</i>",
        )


# --- Reyting, Finalchilar va G'oliblar ---

@router.callback_query(F.data == "adm:leaderboard")
async def admin_leaderboard(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    rows = db.get_leaderboard(limit=25)
    if not rows:
        await call.message.answer("Hali tasdiqlangan yoki baholangan ishlar yo‘q.", reply_markup=kb.admin_menu_kb())
        await call.answer()
        return

    buttons = []
    lines = ["🏆 <b>REYTING (O‘RTACHA BALL BO‘YICHA)</b>\n"]
    for idx, r in enumerate(rows, start=1):
        d = DIRECTION_MAP.get(r["direction_key"])
        dir_title = d.title if d else r["direction_key"]
        score_txt = f"{r['avg_score']} ball ({r['eval_count']} hakam)" if r["avg_score"] is not None else "Baholanmagan"
        lines.append(f"{idx}. <b>#YS-{r['id']:04d}</b> {html.escape(r['full_name'])} | {dir_title} — {score_txt}")
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"#YS-{r['id']:04d} | {r['full_name']} ({score_txt})",
                    callback_data=f"awardmenu:{r['id']}",
                )
            ]
        )
    buttons.append([InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")])
    await call.message.answer(
        "\n".join(lines) + "\n\nFinalchi yoki g‘olib belgilash uchun ishtirokchini tanlang:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await call.answer()


@router.callback_query(F.data.startswith("awardmenu:"))
async def award_menu(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    app_id = int(call.data.split(":", 1)[1])
    app = db.get_application(app_id)
    if not app:
        await call.answer("Topilmadi", show_alert=True)
        return
    summary = db.get_app_score_summary(app_id)
    avg = summary["avg_total"] if summary["avg_total"] is not None else "-"
    await call.message.answer(
        f"🏅 <b>#YS-{app_id:04d} — {html.escape(app['full_name'])}</b>\n"
        f"🏫 {html.escape(app['school'])}, {app['grade']}-sinf\n"
        f"📊 O‘rtacha ball: <b>{avg}</b> | Hozirgi holat: {STATUS_LABELS.get(app['status'], app['status'])}\n\n"
        "Qaysi maqomni berasiz?",
        reply_markup=kb.award_status_kb(app_id),
    )
    await call.answer()


@router.callback_query(F.data.startswith("award:"))
async def apply_award(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    _, status_key, app_id_raw = call.data.split(":", 2)
    app_id = int(app_id_raw)
    app = db.get_application(app_id)
    if not app:
        await call.answer("Topilmadi", show_alert=True)
        return
    db.set_application_status(app_id, status_key)
    label = STATUS_LABELS.get(status_key, status_key)
    await call.message.answer(f"✅ <b>#YS-{app_id:04d}</b> uchun yangi maqom berildi: <b>{label}</b>")

    try:
        extra = f"\n📍 <b>Yakuniy oflayn tadbir:</b> {html.escape(FINAL_EVENT_INFO)}" if status_key == "finalist" else ""
        await call.bot.send_message(
            app["tg_id"],
            f"🎉 <b>TABRIKLAYMIZ!</b>\n\n"
            f"«Yosh iste’dodlar — Sherobod 2027» festivalida <b>#YS-{app_id:04d}</b> raqamli ishingiz "
            f"bo‘yicha sizga quyidagi natija berildi:\n\n"
            f"🏅 <b>{label}</b>{extra}",
        )
    except Exception:
        pass
    await call.answer("Saqlandi!")


# --- Foydalanuvchilar va E'tiroz/Takliflar ---

@router.callback_query(F.data == "adm:users")
async def admin_users(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    rows = db.list_recent_users(limit=30)
    lines = [f"👥 <b>BOT FOYDALANUVCHILARI (oxirgi {len(rows)} ta)</b>\n"]
    for r in rows:
        uname = f"@{r['username']}" if r["username"] else "-"
        lines.append(f"• <code>{r['tg_id']}</code> | {html.escape(r['tg_name'] or '-')} ({uname})")
    await call.message.answer("\n".join(lines), reply_markup=kb.admin_menu_kb())
    await call.answer()


@router.callback_query(F.data == "adm:feedback")
async def admin_feedback(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    rows = db.list_recent_feedback(limit=20)
    if not rows:
        await call.message.answer("Hozircha savol, e’tiroz yoki takliflar kelmagan.", reply_markup=kb.admin_menu_kb())
        await call.answer()
        return
    lines = ["💬 <b>OXIRGI SAVOL, E’TIROZ VA TAKLIFLAR</b>\n"]
    for r in rows:
        lines.append(
            f"<b>#{r['id']}</b> | {html.escape(r['sender_name'] or '-')} (<code>{r['tg_id']}</code>)\n"
            f"<i>{r['created_at']}</i>\n"
            f"{html.escape(r['message_text'])}\n"
        )
    await call.message.answer("\n".join(lines), reply_markup=kb.admin_menu_kb())
    await call.answer()


# --- Majburiy guruhlarni boshqarish ---

@router.callback_query(F.data == "adm:reqgroups")
async def admin_req_groups(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    groups = db.list_required_groups()
    lines = ["🔗 <b>MAJBURIY QO‘SHILISH GURUHLARI</b>\n"]
    if not groups:
        lines.append("Hozircha majburiy guruh qo‘shilmagan.")
    else:
        for g in groups:
            status = f"✅ Ulangan (<code>{g['chat_id']}</code>)" if g["chat_id"] else "⏳ Bot hali guruhga qo‘shilmagan"
            lines.append(f"<b>#{g['id']}</b> | {html.escape(g['title'])}\nHavola: {g['invite_link']}\nHolat: {status}\n")
    lines.append("<i>Yangi guruh bog‘lash uchun botni o‘sha guruhga qo‘shib Admin qiling (yoki guruhda /bindgroup yuboring).</i>")
    await call.message.answer("\n".join(lines), reply_markup=kb.req_groups_manage_kb())
    await call.answer()


@router.callback_query(F.data == "rgadm:add")
async def req_group_add_prompt(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await state.set_state(ReqGroupFSM.waiting_add)
    await call.message.answer(
        "➕ Yangi majburiy guruh nomi va havolasini yuboring:\n"
        "<code>2-guruh | https://t.me/+havola</code>",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(ReqGroupFSM.waiting_add)
async def req_group_add_save(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    raw = (message.text or "").strip()
    if "|" in raw:
        title, link = [p.strip() for p in raw.split("|", 1)]
    else:
        title = f"{len(db.list_required_groups()) + 1}-guruh"
        link = raw
    if not link.startswith("http"):
        await message.answer("Iltimos, to‘g‘ri havola yuboring (masalan: <code>2-guruh | https://t.me/+...</code>).")
        return
    gid = db.add_required_group(title, link)
    await state.clear()
    await message.answer(
        f"✅ Majburiy guruh qo‘shildi: <b>#{gid} {html.escape(title)}</b>\n"
        "Endi botni shu guruhga qo‘shib Admin qiling (yoki guruhda <code>/bindgroup</code> yuboring).",
        reply_markup=kb.main_menu_kb(is_admin=True, is_jury=db.is_jury(message.from_user.id)),
    )


@router.callback_query(F.data == "rgadm:remove")
async def req_group_remove_prompt(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await state.set_state(ReqGroupFSM.waiting_remove)
    await call.message.answer("➖ O‘chiriladigan majburiy guruhning # raqamini yuboring (masalan: <code>2</code>):", reply_markup=kb.cancel_kb())
    await call.answer()


@router.message(ReqGroupFSM.waiting_remove)
async def req_group_remove_save(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    raw = (message.text or "").strip().lstrip("#")
    if not raw.isdigit():
        await message.answer("Faqat raqam yuboring (masalan: 2).")
        return
    ok = db.remove_required_group(int(raw))
    await state.clear()
    msg = f"✅ #{raw} guruh o‘chirildi." if ok else "⚠️ Bunday raqamli guruh topilmadi."
    await message.answer(msg, reply_markup=kb.main_menu_kb(is_admin=True, is_jury=db.is_jury(message.from_user.id)))


# --- Statistika va CSV eksport ---

def _build_stats_text() -> str:
    st = db.get_statistics()
    top = db.get_top_activity(limit=5)
    lines = [
        "📊 <b>FESTIVAL STATISTIKASI</b>\n",
        f"👥 Bot foydalanuvchilari: <b>{st['total_users']}</b>",
        f"📝 Jami arizalar: <b>{st['total_apps']}</b>\n",
        "<b>Holat bo‘yicha:</b>",
    ]
    for r in st["by_status"]:
        lines.append(f"• {STATUS_LABELS.get(r['status'], r['status'])}: <b>{r['cnt']}</b>")
    lines.append("\n<b>Yosh toifasi bo‘yicha:</b>")
    for r in st["by_age"]:
        lines.append(f"• {r['age_group']}: <b>{r['cnt']}</b>")
    lines.append("\n<b>Yo‘nalishlar bo‘yicha:</b>")
    for r in st["by_direction"]:
        d = DIRECTION_MAP.get(r["direction_key"])
        lines.append(f"• {d.title if d else r['direction_key']}: <b>{r['cnt']}</b>")
    if top["top_submitters"]:
        lines.append("\n<b>Eng ko‘p ijodiy ish yuklaganlar (Top-5):</b>")
        for idx, r in enumerate(top["top_submitters"], start=1):
            lines.append(f"{idx}. {html.escape(r['full_name'])} ({html.escape(r['school'])}) — <b>{r['submitted_works']} ta</b>")
    if st["by_school"]:
        lines.append("\n<b>Faol maktablar (Top-15):</b>")
        for r in st["by_school"]:
            lines.append(f"• {html.escape(r['school'])}: <b>{r['cnt']}</b>")
    return "\n".join(lines)


@router.callback_query(F.data == "adm:stats")
async def admin_stats(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await call.message.answer(_build_stats_text(), reply_markup=kb.admin_menu_kb())
    await call.answer()


@router.callback_query(F.data == "adm:export")
async def admin_export(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    csv_bytes = db.export_csv_bytes()
    doc = BufferedInputFile(csv_bytes, filename="yosh_istedodlar_sherobod_2027.csv")
    await call.message.answer_document(doc, caption="📁 Barcha ishtirokchilar va ballar jadvali (Excel / CSV).")
    await call.answer("Tayyor!")


# --- E'lon yuborish ---

@router.callback_query(F.data == "adm:broadcast")
async def broadcast_menu(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await call.message.answer("📢 E’lon kimga yuborilsin?", reply_markup=kb.broadcast_target_kb())
    await call.answer()


@router.callback_query(F.data.startswith("bc:"))
async def broadcast_target(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    target = call.data.split(":", 1)[1]
    await state.set_state(BroadcastFSM.waiting_message)
    await state.update_data(bc_target=target)
    await call.message.answer(
        "Yuboriladigan e’lon matnini (yoki rasm/video bilan izohini) shu chatga yozing:",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(BroadcastFSM.waiting_message)
async def broadcast_send(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    data = await state.get_data()
    target = data.get("bc_target", "all")
    user_ids = db.get_finalist_user_ids() if target == "finalists" else db.get_all_user_ids()
    await state.clear()

    sent = 0
    failed = 0
    for uid in user_ids:
        try:
            await message.copy_to(uid)
            sent += 1
        except Exception:
            failed += 1

    await message.answer(
        f"✅ E’lon yuborildi!\n📤 Yetkazildi: <b>{sent}</b>\n⚠️ Yetkazilmadi: <b>{failed}</b>",
        reply_markup=kb.main_menu_kb(is_admin=True, is_jury=db.is_jury(message.from_user.id)),
    )


# --- Hakamlarni boshqarish ---

@router.callback_query(F.data == "adm:jury")
async def jury_manage(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    members = db.list_jury()
    lines = ["👥 <b>HAKAMLAR HAY’ATI RO‘YXATI</b>\n"]
    if not members:
        lines.append("Hozircha hakamlar qo‘shilmagan.")
    else:
        for m in members:
            lines.append(f"• <code>{m['tg_id']}</code> — {html.escape(m['full_name'] or 'Hakam')}")
    await call.message.answer("\n".join(lines), reply_markup=kb.jury_manage_kb())
    await call.answer()


@router.callback_query(F.data == "jadm:add")
async def jury_add_prompt(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await state.set_state(JuryAdminFSM.waiting_add)
    await call.message.answer(
        "➕ Hakamning Telegram ID raqami va ismini quyidagi shaklda yuboring:\n"
        "<code>123456789 Karimova Dilnoza</code>\n"
        "<i>(Telegram ID ni @userinfobot orqali bilib olish mumkin)</i>",
        reply_markup=kb.cancel_kb(),
    )
    await call.answer()


@router.message(JuryAdminFSM.waiting_add)
async def jury_add_save(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    parts = (message.text or "").strip().split(maxsplit=1)
    if not parts or not parts[0].isdigit():
        await message.answer("Birinchi qism raqamli Telegram ID bo‘lishi kerak. Masalan: <code>123456789 Dilnoza</code>")
        return
    jid = int(parts[0])
    name = parts[1] if len(parts) > 1 else "Hakamlar hay’ati a’zosi"
    db.add_jury(jid, name, message.from_user.id)
    try:
        await message.bot.set_my_commands(
            [
                BotCommand(command="start", description="Asosiy menyu"),
                BotCommand(command="hakam", description="Hakamlar paneli (baholash)"),
                BotCommand(command="statistika", description="Umumiy statistika va faol maktablar"),
                BotCommand(command="top", description="Eng ko‘p ish yuborganlar va eng yuqori ballar"),
                BotCommand(command="myid", description="Mening Telegram ID raqamim"),
            ],
            scope=BotCommandScopeChat(chat_id=jid),
        )
    except Exception:
        pass
    await state.clear()
    await message.answer(
        f"✅ Hakam qo‘shildi: <code>{jid}</code> — {html.escape(name)}",
        reply_markup=kb.main_menu_kb(is_admin=True, is_jury=db.is_jury(message.from_user.id)),
    )


@router.callback_query(F.data == "jadm:remove")
async def jury_remove_prompt(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    await state.set_state(JuryAdminFSM.waiting_remove)
    await call.message.answer("➖ O‘chiriladigan hakamning Telegram ID raqamini yuboring:", reply_markup=kb.cancel_kb())
    await call.answer()


@router.message(JuryAdminFSM.waiting_remove)
async def jury_remove_save(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        await state.clear()
        return
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer("Iltimos, faqat raqamli Telegram ID yuboring.")
        return
    ok = db.remove_jury(int(raw))
    if ok and int(raw) not in ADMIN_IDS:
        try:
            await message.bot.delete_my_commands(scope=BotCommandScopeChat(chat_id=int(raw)))
        except Exception:
            pass
    await state.clear()
    msg = f"✅ Hakam (<code>{raw}</code>) ro‘yxatdan o‘chirildi." if ok else "⚠️ Bunday ID ro‘yxatda topilmadi."
    await message.answer(msg, reply_markup=kb.main_menu_kb(is_admin=True, is_jury=db.is_jury(message.from_user.id)))
