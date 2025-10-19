from telegram import Update, ReplyKeyboardMarkup, InputFile
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import datetime
import os

TOKEN = "8475600129:AAFpZgKLZCGjE_ggud4CdQvcV219nhbwMJc"

user_data = {}
HISTORY_FILE = "kredit_tarix.txt"

# Tugmalar menyusi
main_menu = ReplyKeyboardMarkup(
    [
        ["💰 Kreditni hisoblash"],
        ["🧾 Mening hisoblarim"],
        ["ℹ️ Yordam", "❌ Chiqish"]
    ],
    resize_keyboard=True
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    name = user.first_name
    await update.message.reply_text(
        f"Assalomu alaykum, {name}! 👋\n"
        "Men kredit kalkulyatori botman.\n"
        "Iltimos, quyidagi menyudan kerakli bo‘limni tanlang:",
        reply_markup=main_menu
    )
    user_data[update.message.chat_id] = {"step": 0}

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ Botdan foydalanish:\n"
        "1️⃣ '💰 Kreditni hisoblash' tugmasini bosing\n"
        "2️⃣ Kredit summasini kiriting\n"
        "3️⃣ Foiz stavkasini kiriting\n"
        "4️⃣ Muddatni oyda kiriting\n\n"
        "Bot sizga natijani ko‘rsatadi va PDF fayl yuboradi 📄"
    )

async def show_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    user_id = user.id

    if not os.path.exists(HISTORY_FILE):
        await update.message.reply_text("🕔 Siz hali birorta hisob yaratmagansiz.")
        return

    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines() if line.startswith(str(user_id))]

    if not lines:
        await update.message.reply_text("🕔 Siz hali birorta hisob yaratmagansiz.")
        return

    result_text = "📜 Sizning oxirgi hisoblaringiz:\n\n"
    for line in lines[-5:]:
        _, date, summa, foiz, oylar, jami = line.split("|")
        result_text += f"📅 {date} — {summa} so'm, {foiz}%, {oylar} oy, Jami: {jami} so'm\n"

    await update.message.reply_text(result_text)

async def exit_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    if chat_id in user_data:
        del user_data[chat_id]
    await update.message.reply_text("✅ Suhbat tugatildi. Xizmatdan foydalanganingiz uchun rahmat!", reply_markup=main_menu)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    text = update.message.text
    user = update.message.from_user

    if text == "💰 Kreditni hisoblash":
        user_data[chat_id] = {"step": 1}
        await update.message.reply_text("💵 Kredit summasini kiriting (so'mda):")
        return

    if text == "🧾 Mening hisoblarim":
        await show_history(update, context)
        return

    if text == "ℹ️ Yordam":
        await help_command(update, context)
        return

    if text == "❌ Chiqish":
        await exit_command(update, context)
        return

    if chat_id not in user_data or user_data[chat_id]["step"] == 0:
        await update.message.reply_text("Iltimos, menyudan tanlang 👇", reply_markup=main_menu)
        return

    step = user_data[chat_id]["step"]

    if step == 1:
        if not text.isdigit():
            await update.message.reply_text("Iltimos, faqat raqam kiriting. Masalan: 10000000")
            return
        user_data[chat_id]["summa"] = int(text)
        user_data[chat_id]["step"] = 2
        await update.message.reply_text("📈 Endi foiz stavkasini kiriting (%):")
        return

    elif step == 2:
        try:
            foiz = float(text)
        except ValueError:
            await update.message.reply_text("Iltimos, to‘g‘ri foiz kiriting. Masalan: 20")
            return
        user_data[chat_id]["foiz"] = foiz
        user_data[chat_id]["step"] = 3
        await update.message.reply_text("📅 Endi muddatni oyda kiriting (masalan: 12):")
        return

    elif step == 3:
        if not text.isdigit():
            await update.message.reply_text("Iltimos, raqam kiriting. Masalan: 12")
            return

        oylar = int(text)
        summa = user_data[chat_id]["summa"]
        foiz = user_data[chat_id]["foiz"]

        oylik_stavka = foiz / 12 / 100
        oylik_tolov = summa * (oylik_stavka / (1 - (1 + oylik_stavka) ** -oylar))
        jami_tolov = oylik_tolov * oylar

        result = (
            f"📊 Hisob natijalari:\n\n"
            f"💵 Kredit summasi: {summa:,.0f} so'm\n"
            f"📈 Foiz: {foiz}%\n"
            f"🗓 Muddat: {oylar} oy\n\n"
            f"💸 Oylik to‘lov: {oylik_tolov:,.0f} so'm\n"
            f"💰 Umumiy to‘lov: {jami_tolov:,.0f} so'm\n"
        )

        now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(f"{user.id}|{now}|{summa:,.0f}|{foiz}|{oylar}|{jami_tolov:,.0f}\n")

        filename = f"kredit_hisob_{chat_id}.pdf"
        c = canvas.Canvas(filename, pagesize=A4)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, 800, "📄 Kredit Hisoboti")
        c.setFont("Helvetica", 12)
        c.drawString(100, 770, f"Sana: {now}")
        c.drawString(100, 740, f"Foydalanuvchi: {user.first_name}")
        c.drawString(100, 710, f"Kredit summasi: {summa:,.0f} so'm")
        c.drawString(100, 690, f"Foiz stavkasi: {foiz}%")
        c.drawString(100, 670, f"Muddat: {oylar} oy")
        c.drawString(100, 640, f"Oylik to‘lov: {oylik_tolov:,.0f} so'm")
        c.drawString(100, 620, f"Umumiy to‘lov: {jami_tolov:,.0f} so'm")
        c.save()

        await update.message.reply_text(result)
        await update.message.reply_document(InputFile(filename), caption="📄 Sizning kredit hisobot faylingiz tayyor.")
        await update.message.reply_text("🔁 Yana hisoblamoqchimisiz? Menyudan tanlang 👇", reply_markup=main_menu)
        user_data[chat_id]["step"] = 0

# 🔹 Botni ishga tushirish
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("✅ Bot foydalanuvchi logi va PDF hisobot bilan ishga tushdi!")
app.run_polling()
