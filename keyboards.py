"""Reply va Inline klaviaturalar to‘plami."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from config import DIRECTIONS, DIRECTION_MAP


def main_menu_kb(is_admin: bool = False, is_jury: bool = False) -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = [
        [KeyboardButton(text="📤 Ijodiy ish yuborish"), KeyboardButton(text="📂 Mening arizalarim")],
        [KeyboardButton(text="🏆 Natijalar"), KeyboardButton(text="📊 Baholash mezonlari")],
        [KeyboardButton(text="📜 Festival haqida"), KeyboardButton(text="👨‍💻 Bot yaratuvchisi bilan bog‘lanish")],
        [KeyboardButton(text="💬 Savol, e’tiroz va taklif")],
    ]
    extra_row: list[KeyboardButton] = []
    if is_admin:
        extra_row.append(KeyboardButton(text="🛡 Tashkiliy panel"))
    if is_jury:
        extra_row.append(KeyboardButton(text="⚖️ Hakamlar paneli"))
    if extra_row:
        rows.append(extra_row)
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def cancel_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True,
    )


def phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True,
    )


def join_groups_kb(groups: list) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"➕ {g['title']}ga qo‘shilish", url=g["invite_link"])]
        for g in groups
    ]
    rows.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_join")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def about_inline_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎭 Festival yo‘nalishlari", callback_data="info:directions")],
            [InlineKeyboardButton(text="🗓 Festival bosqichlari (11 bosqich)", callback_data="info:stages")],
            [InlineKeyboardButton(text="📊 100 ballik baholash mezonlari", callback_data="info:criteria")],
            [InlineKeyboardButton(text="📌 Ishtirokchilar eslatmasi", callback_data="info:rules")],
        ]
    )


def grades_inline_kb() -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text=f"{g}-sinf", callback_data=f"reg_grade:{g}")
        for g in range(1, 12)
    ]
    rows = [buttons[i : i + 4] for i in range(0, len(buttons), 4)]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def directions_inline_kb(prefix: str = "reg_dir") -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=d.title, callback_data=f"{prefix}:{d.key}")]
        for d in DIRECTIONS
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_reg_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="reg_confirm:yes"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="reg_confirm:no"),
            ]
        ]
    )


def send_work_now_kb(app_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📤 Hoziroq ijodiy ish yuborish", callback_data=f"upload_app:{app_id}")]
        ]
    )


def user_apps_for_upload_kb(apps: list) -> InlineKeyboardMarkup:
    rows = []
    for a in apps:
        d = DIRECTION_MAP.get(a["direction_key"])
        title = d.title if d else a["direction_key"]
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"#YS-{a['id']:04d} | {title}",
                    callback_data=f"upload_app:{a['id']}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📥 Saralash navbati", callback_data="adm:queue")],
            [InlineKeyboardButton(text="🏆 Reyting va Finalchilar", callback_data="adm:leaderboard")],
            [
                InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="adm:users"),
                InlineKeyboardButton(text="💬 E’tiroz va takliflar", callback_data="adm:feedback"),
            ],
            [
                InlineKeyboardButton(text="📊 Statistika", callback_data="adm:stats"),
                InlineKeyboardButton(text="📁 Excel (CSV)", callback_data="adm:export"),
            ],
            [InlineKeyboardButton(text="🔗 Majburiy guruhlar", callback_data="adm:reqgroups")],
            [InlineKeyboardButton(text="📢 E’lon yuborish", callback_data="adm:broadcast")],
            [InlineKeyboardButton(text="⚖️ Hakamlarni boshqarish", callback_data="adm:jury")],
        ]
    )


def req_groups_manage_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Majburiy guruh qo‘shish", callback_data="rgadm:add")],
            [InlineKeyboardButton(text="➖ Guruhni o‘chirish", callback_data="rgadm:remove")],
            [InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")],
        ]
    )


def screening_kb(app_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash (Hakamga)", callback_data=f"scr:approve:{app_id}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"scr:reject:{app_id}"),
            ],
            [InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")],
        ]
    )


def jury_score_presets_kb(max_score: int) -> InlineKeyboardMarkup:
    step = 5 if max_score >= 20 else (3 if max_score == 15 else 2)
    vals = list(range(0, max_score + 1, step))
    if vals[-1] != max_score:
        vals.append(max_score)
    buttons = [InlineKeyboardButton(text=str(v), callback_data=f"jscore:{v}") for v in vals]
    rows = [buttons[i : i + 4] for i in range(0, len(buttons), 4)]
    rows.append([InlineKeyboardButton(text="❌ Baholashni bekor qilish", callback_data="jscore:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def jury_skip_comment_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏭ Izohsiz saqlash", callback_data="jcomment:skip")]
        ]
    )


def award_status_kb(app_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌟 Finalchi qilish", callback_data=f"award:finalist:{app_id}")],
            [
                InlineKeyboardButton(text="🥇 1-o‘rin", callback_data=f"award:winner_1:{app_id}"),
                InlineKeyboardButton(text="🥈 2-o‘rin", callback_data=f"award:winner_2:{app_id}"),
                InlineKeyboardButton(text="🥉 3-o‘rin", callback_data=f"award:winner_3:{app_id}"),
            ],
            [InlineKeyboardButton(text="🏆 Maxsus nominatsiya", callback_data=f"award:special:{app_id}")],
            [InlineKeyboardButton(text="⬅️ Reytingga qaytish", callback_data="adm:leaderboard")],
        ]
    )


def broadcast_target_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📣 Barcha foydalanuvchilarga", callback_data="bc:all")],
            [InlineKeyboardButton(text="🌟 Faqat finalchi va g‘oliblarga", callback_data="bc:finalists")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="adm:menu")],
        ]
    )


def jury_manage_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Hakam qo‘shish", callback_data="jadm:add")],
            [InlineKeyboardButton(text="➖ Hakamni o‘chirish", callback_data="jadm:remove")],
            [InlineKeyboardButton(text="⬅️ Admin menyu", callback_data="adm:menu")],
        ]
    )
