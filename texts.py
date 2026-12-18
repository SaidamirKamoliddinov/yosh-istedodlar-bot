"""Botdagi barcha rasmiy matnlar («Yosh iste’dodlar — Sherobod 2027» nizomi asosida)."""

from config import CRITERIA, DIRECTIONS, FINAL_EVENT_INFO

WELCOME_TEXT = (
    "🌟 <b>«Yosh iste’dodlar — Sherobod 2027»</b> tuman ijodiy festivalining rasmiy Telegram botiga xush kelibsiz!\n\n"
    "📌 <b>Tashabbuskor:</b> Sherobod tumani 32-maktab ijtimoiy tashabbus koordinatori <i>Asadova Nozli</i> va Sherobod tumani O‘quvchilar kengashi.\n"
    "🤝 <b>Hamkorlar:</b> Sherobod tumani «Kelajak» markazi va Sherobod tumani O‘quvchilar kengashi.\n\n"
    "💡 <i>Festivalning asosiy g‘oyasi — faqat g‘oliblarni aniqlash emas, balki har bir yoshga o‘z iste’dodini namoyon etish imkoniyatini berishdir!</i>\n\n"
    "Quyidagi bo‘limlardan birini tanlang 👇"
)

ABOUT_TEXT = (
    "📜 <b>FESTIVAL PASPORTI VA MAQSADI</b>\n\n"
    "🏷 <b>Nomi:</b> «Yosh iste’dodlar — Sherobod 2027» tuman miqyosidagi ijodiy festival\n"
    "📅 <b>O‘tkazilish vaqti:</b> 2026-yil dekabr\n"
    "📍 <b>Hudud:</b> Sherobod tumani\n"
    "👥 <b>Ishtirokchilar:</b>\n"
    "• Sherobod tumani maktablari o‘quvchilari (1–4-sinflar va 5–11-sinflar)\n"
    "• Sherobod tumani O‘quvchilar kengashi a’zolari\n"
    "• Maktab maslahatchilari va mas’ul shaxslar\n\n"
    "🎯 <b>Asosiy maqsadi:</b>\n"
    "Sherobod tumanidagi umumta’lim maktablarida tahsil olayotgan iqtidorli, ijodkor va tashabbuskor yoshlarni aniqlash, "
    "ularning iste’dod va qobiliyatlarini yuzaga chiqarish, ijodiy salohiyatini rivojlantirish hamda keng jamoatchilikka namoyish etish.\n\n"
    "🏛 <b>Yakuniy oflayn bosqich:</b>\n"
    f"{FINAL_EVENT_INFO}"
)

DIRECTIONS_TEXT = "🎭 <b>FESTIVAL YO‘NALISHLARI</b>\n\n" + "\n\n".join(
    f"<b>{idx}. {d.title}</b>\n<i>Talab:</i> {d.format_hint}"
    for idx, d in enumerate(DIRECTIONS, start=1)
)

STAGES_TEXT = (
    "🗓 <b>FESTIVAL BOSQICHLARI (BOShIDAN OXIRIGACHA)</b>\n\n"
    "1️⃣ <b>Tayyorgarlik va e’lon:</b> Maktablarda nizom va shartlar bilan tanishtirish.\n"
    "2️⃣ <b>Onlayn ro‘yxatdan o‘tish:</b> Bot orqali ariza topshirish.\n"
    "3️⃣ <b>Ijodiy ishlarni qabul qilish:</b> Rasm, video, elektron hujjat yoki matn shaklida yuborish.\n"
    "4️⃣ <b>Saralash:</b> Tashkiliy guruh tomonidan ma’lumotlar va formatni tekshirish.\n"
    "5️⃣ <b>Hakamlar hay’ati baholashi:</b> 100 ballik mezon asosida masofadan xolis baholash.\n"
    "6️⃣ <b>Finalchilarni e’lon qilish:</b> Yakuniy bosqichga o‘tganlarga sana va manzilni yuborish.\n"
    "7️⃣ <b>Tantanali ochilish (oflayn):</b> Tuman mas’ullari, hamkorlar va finalchilar ishtirokida.\n"
    "8️⃣ <b>Finalchilar chiqishi va ko‘rgazma:</b> Jonli ijro, ko‘rgazma va taqdimotlar.\n"
    "9️⃣ <b>Yakuniy xulosa:</b> Hakamlar hay’atining yakuniy bayonnomasi.\n"
    "🔟 <b>Taqdirlash marosimi:</b> 1-, 2-, 3-o‘rinlar va maxsus nominatsiyalar (diplom, sertifikat, sovg‘alar).\n"
    "1️⃣1️⃣ <b>Festival yakuni:</b> Eng yaxshi ishlarni ommalashtirish va esdalik surati."
)

CRITERIA_TEXT = (
    "📊 <b>100 BALLIK BAHOLASH MEZONLARI</b>\n\n"
    + "\n".join(
        f"• <b>{c.title}</b> — <b>{c.max_score} ball</b>\n  <i>{c.description}</i>"
        for c in CRITERIA
    )
    + "\n\n<b>Jami: 100 ball</b>\n\n"
    "📈 <b>Natijalarni aniqlash tartibi:</b>\n"
    "• 90–100 ball — yuqori natija\n"
    "• 80–89 ball — juda yaxshi natija\n"
    "• 70–79 ball — yaxshi natija\n"
    "• 60–69 ball — qoniqarli natija\n"
    "• 60 balldan past — belgilangan talablarga yetarli darajada javob bermagan natija"
)

RULES_TEXT = (
    "📌 <b>ISHTIROKCHILAR VA MAKTAB MASLAHATCHILARI UCHUN ESLATMA</b>\n\n"
    "• Har bir maktabdan o‘quvchilar saralanishi va ro‘yxatdan o‘tishini maktab mas’ullari qo‘llab-quvvatlaydi.\n"
    "• Har bir ijodiy ish <b>ishtirokchining o‘ziga tegishli</b> bo‘lishi, boshqa mualliflarning ishlaridan ruxsatsiz foydalanilmasligi shart.\n"
    "• Yuboriladigan video, surat va elektron hujjatlar sifatli, tushunarli va belgilangan formatda bo‘lishi zarur.\n"
    "• Yakuniy oflayn bosqichga taklif etilgan finalchilar belgilangan vaqtda tadbir manziliga yetib kelishlari lozim.\n"
    "• Festival davomida odob-axloq qoidalari va sahna madaniyatiga rioya qilinishi shart.\n"
    "• Hakamlar hay’ati barcha ishtirokchilarga nisbatan xolis va adolatli munosabatda bo‘ladi."
)
