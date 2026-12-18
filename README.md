# 🌟 «Yosh iste’dodlar — Sherobod 2027» — Telegram Bot

Sherobod tumani 32-maktab ijtimoiy tashabbus koordinatori **Asadova Nozli** va **Sherobod tumani O‘quvchilar kengashi** tashabbusi bilan tayyorlangan «Yosh iste’dodlar — Sherobod 2027» tuman miqyosidagi ijodiy festivali nizomi asosida yaratilgan rasmiy Telegram bot.

## 📋 Bot imkoniyatlari (Nizom bo‘yicha)

### 👩‍🎓 O‘quvchilar va ishtirokchilar uchun:
- **Festival haqida:** Maqsad, vazifalar, 11 bosqichli dastur, 100 ballik baholash mezonlari va ishtirokchilar eslatmasi.
- **Onlayn ro‘yxatdan o‘tish:** F.I.Sh., maktab, sinf (avtomatik `1–4-sinflar` / `5–11-sinflar` toifasiga ajratish), telefon va festivalning 8 ta yo‘nalishidan birini tanlash:
  1. 🎨 Eng yaxshi yangi yil rasmi
  2. 🎬 Eng yaxshi yangi yil videosi
  3. 💌 Eng yaxshi yangi yil tabrigi
  4. 📝 Eng yaxshi yangi yil maqolasi
  5. 💃 Eng yaxshi raqqosa
  6. 🎤 Eng yaxshi yangi yil qo‘shig‘i
  7. 📖 Eng yaxshi she’rxon
  8. ✨ Eng kreativ yangi yil bezagi
- **Ijodiy ishlarni yuborish:** Yo‘nalish talabiga mos formatda (rasm, video, hujjat, audio/ovozli xabar yoki matn) yuklash.
- **Mening arizalarim va Natijalar:** Ariza holatini, hakamlar ballini va finalchi/g‘olib natijalarini kuzatish.
- **Savol va taklif yuborish:** Tashkiliy guruhga to‘g‘ridan-to‘g‘ri murojaat yo‘llash.

### 🛡 Tashkiliy guruh (Adminlar) va ⚖️ Hakamlar hay’ati uchun:
- **Saralash navbati (`/admin`):** Kelib tushgan ishlarni ko‘rish, tasdiqlash (`Hakamlar hay’atiga yuborish`) yoki sababi bilan rad etish.
- **100 ballik baholash (`/hakam`):** Hakamlar hay’ati a’zolari barcha 6 ta mezon (`25 + 20 + 20 + 15 + 10 + 10 = 100 ball`) bo‘yicha masofadan xolis baho qo‘yadi.
- **Reyting, Finalchilar va G‘oliblar:** O‘rtacha ballar asosida reyting ko‘rish, `Finalchi`, `1-, 2-, 3-o‘rin` va `Maxsus nominatsiya` maqomini berish.
- **Statistika va Excel (CSV) eksport:** Maktablar, sinf toifalari va yo‘nalishlar kesimida statistika hamda tayyor `.csv` jadval yuklab olish.
- **E’lon yuborish:** Barcha foydalanuvchilarga yoki faqat finalchilarga xabar yuborish.

---

## 🚀 Ishga tushirish tartibi

1. **Bot yaratish (`@BotFather`):**
   - Telegramda `@BotFather` ga kiring → `/newbot` yuboring.
   - Bot nomini (`Yosh iste'dodlar — Sherobod 2027`) va username (`yosh_istedodlar_sherobod_bot`) kiriting.
   - Berilgan **BOT_TOKEN** ni saqlab oling.
2. **Admin ID ni olish:**
   - Telegramda `@userinfobot` ga `/start` yuborib, o‘zingizning raqamli ID raqamingizni bilib oling.
3. **Sozlash:**
   - `.env.example` faylidan nusxa olib `.env` nomli fayl yarating.
   - Ichiga `BOT_TOKEN` va `ADMIN_IDS` ni yozing.
4. **Ishga tushirish (Windows PowerShell):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run_bot.ps1
   ```
   *(Agar kompyuterda Python o‘rnatilmagan bo‘lsa, skript uni `winget` orqali o‘rnatishni taklif qiladi.)*
