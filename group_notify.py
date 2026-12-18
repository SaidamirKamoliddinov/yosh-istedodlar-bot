"""Barcha bildirishnomalar (arizalar, ijodiy ishlar, e’tiroz/takliflar, natijalar) FAQAT asosiy adminga (ADMIN_IDS) yuboriladi."""

import html

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import ADMIN_IDS, DIRECTION_MAP


def screening_markup(app_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash (Hakamga)", callback_data=f"scr:approve:{app_id}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"scr:reject:{app_id}"),
            ]
        ]
    )


async def send_work_to_chat(bot, chat_id: int, app, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    d = DIRECTION_MAP.get(app["direction_key"])
    dir_title = d.title if d else app["direction_key"]
    header = (
        f"🆔 <b>#YS-{app['id']:04d}</b> | 🎭 {dir_title}\n"
        f"👤 <b>{html.escape(app['full_name'])}</b>\n"
        f"🏫 {html.escape(app['school'])}, {app['grade']}-sinf ({app['age_group']})\n"
        f"📞 {html.escape(app['phone'])}"
    )
    wtype = app["work_type"]
    fid = app["work_file_id"]
    caption = header + (f"\n💬 <i>{html.escape(app['work_caption'])}</i>" if app["work_caption"] else "")

    if wtype == "photo" and fid:
        await bot.send_photo(chat_id, photo=fid, caption=caption, reply_markup=reply_markup)
    elif wtype == "video" and fid:
        await bot.send_video(chat_id, video=fid, caption=caption, reply_markup=reply_markup)
    elif wtype == "document" and fid:
        await bot.send_document(chat_id, document=fid, caption=caption, reply_markup=reply_markup)
    elif wtype == "audio" and fid:
        await bot.send_audio(chat_id, audio=fid, caption=caption, reply_markup=reply_markup)
    elif wtype == "voice" and fid:
        await bot.send_voice(chat_id, voice=fid, caption=caption, reply_markup=reply_markup)
    elif wtype == "text" and app["work_text"]:
        await bot.send_message(
            chat_id,
            f"{header}\n\n📝 <b>Matnli ijodiy ish:</b>\n{html.escape(app['work_text'])}",
            reply_markup=reply_markup,
        )
    else:
        await bot.send_message(chat_id, f"{header}\n\n⚠️ Ijodiy ish fayli biriktirilmagan.", reply_markup=reply_markup)


async def notify_admins_text(bot, text: str, reply_markup: InlineKeyboardMarkup | None = None) -> None:
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text, reply_markup=reply_markup)
        except Exception:
            pass


async def post_new_user(bot, user) -> None:
    uname = f"@{user.username}" if user.username else "yo‘q"
    await notify_admins_text(
        bot,
        f"👤 <b>Yangi foydalanuvchi botga kirdi!</b>\n"
        f"Ism: {html.escape(user.full_name)}\n"
        f"Username: {uname}\n"
        f"ID: <code>{user.id}</code>",
    )


async def post_registration(bot, app) -> None:
    d = DIRECTION_MAP.get(app["direction_key"])
    dir_title = d.title if d else app["direction_key"]
    msg = (
        f"📝 <b>YANGI ARIZA (RO‘YXATDAN O‘TISH)!</b>\n"
        f"🆔 <b>#YS-{app['id']:04d}</b>\n"
        f"👤 <b>F.I.Sh.:</b> {html.escape(app['full_name'])}\n"
        f"🏫 <b>Maktab:</b> {html.escape(app['school'])}, {app['grade']}-sinf ({app['age_group']})\n"
        f"📞 <b>Telefon:</b> {html.escape(app['phone'])}\n"
        f"🎭 <b>Yo‘nalish:</b> {dir_title}\n"
        f"🆔 Telegram ID: <code>{app['tg_id']}</code>"
    )
    await notify_admins_text(bot, msg)


async def post_work(bot, app) -> None:
    for admin_id in ADMIN_IDS:
        try:
            await send_work_to_chat(bot, admin_id, app, reply_markup=screening_markup(app["id"]))
        except Exception:
            pass


async def post_feedback(bot, fid: int, user, text: str) -> None:
    uname = f"@{user.username}" if user.username else f"ID: {user.id}"
    msg = (
        f"💬 <b>YANGI SAVOL / E’TIROZ / TAKLIF (#{fid})</b>\n"
        f"👤 {html.escape(user.full_name)} ({uname}, <code>{user.id}</code>)\n\n"
        f"{html.escape(text)}"
    )
    await notify_admins_text(bot, msg)
