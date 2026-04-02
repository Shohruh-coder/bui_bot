import logging
import asyncio
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiohttp import web  # Yangi qo'shildi
import wikipedia

# Wikipedia tilini o'zbekchaga sozlash
wikipedia.set_lang("uz")

# Bot tokeningiz
API_TOKEN = '8675896985:AAG6toB1UvVckDySrI3w4UB-G8YLBGa8mzg'

# FAQAT Telegram kanallari (obunani tekshirish uchun)
TG_CHANNELS = ["Buxiu_uz"]
# Instagram havola (faqat tugma uchun)
INSTA_URL = "https://www.instagram.com/bui_uz?igsh=ZWlnZzc3anNic2E3"

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher()


# Obunani tekshirish funksiyasi (Faqat Telegram uchun ishlaydi)
async def check_sub(user_id):
    for channel in TG_CHANNELS:
        try:
            chat_member = await bot.get_chat_member(chat_id=f"@{channel}", user_id=user_id)
            if chat_member.status in ['left', 'kicked']:
                return False
        except Exception as e:
            logging.error(f"Tekshirishda xatolik: {e}")
            return False
    return True

async def handle(request):
    return web.Response(text="Bot is running!")

async def on_startup(bot: Bot):
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", 8080)))
    await site.start()
    logging.info("Veb-server ishga tushdi!")

@dp.message(Command("start", "help"))
async def send_welcome(message: types.Message):
    is_sub = await check_sub(message.from_user.id)

    if is_sub:
        text = (
            "🏛 **BUI WikiBot-ga xush kelibsiz!**\n\n"
            "Menga biror kalit so'z yuboring, men uni Wikipedia'dan qidirib beraman.\n"
            "Masalan: *Al-Xorazmiy* yoki *Sun'iy intellekt*"
        )
        await message.reply(text, parse_mode="Markdown")
    else:
        builder = InlineKeyboardBuilder()

        # Telegram kanal tugmasi
        for channel in TG_CHANNELS:
            builder.row(types.InlineKeyboardButton(
                text="Telegram kanalga a'zo bo'lish 📢",
                url=f"https://t.me/{channel}")
            )

        # Instagram tugmasi (bu obunani tekshirmaydi, shunchaki o'tkazadi)
        builder.row(types.InlineKeyboardButton(
            text="Instagram sahifamiz 📸",
            url=INSTA_URL)
        )

        # Tekshirish tugmasi
        builder.row(types.InlineKeyboardButton(
            text="Obunani tekshirish ✅",
            callback_data="check_subscription")
        )

        await message.answer(
            "Botdan foydalanish uchun kanalimizga a'zo bo'ling va Instagram sahifamizni kuzatib boring:",
            reply_markup=builder.as_markup()
        )


@dp.callback_query(F.data == "check_subscription")
async def check_callback(call: types.CallbackQuery):
    if await check_sub(call.from_user.id):
        await call.answer("Rahmat! Endi botdan foydalanishingiz mumkin.", show_alert=True)
        await call.message.delete()
        # Foydalanuvchi obuna bo'lgach start xabarini yuboramiz
        text = (
            "🏛 **Rahmat! Obuna tasdiqlandi.**\n\n"
            "Endi menga istalgan mavzuni yuboring, qidirib beraman."
        )
        await call.message.answer(text, parse_mode="Markdown")
    else:
        await call.answer("Siz hali kanalga a'zo bo'lmadingiz! Iltimos, avval a'zo bo'ling.", show_alert=True)


@dp.message()
async def search_wiki(message: types.Message):
    if not message.text:
        return

    if not await check_sub(message.from_user.id):
        await send_welcome(message)
        return

    msg = await message.answer("🔎 Qidirilmoqda...")

    try:
        # Wikipedia qidiruvi
        result = wikipedia.summary(message.text, sentences=3)
        page = wikipedia.page(message.text)

        response = f"📚 **{page.title}**\n\n{result}\n\n🔗 [Batafsil o'qish]({page.url})"
        await msg.edit_text(response, parse_mode="Markdown", disable_web_page_preview=False)

    except wikipedia.exceptions.DisambiguationError as e:
        options = ", ".join(e.options[:5])
        await msg.edit_text(f"❌ Bir nechta natija topildi. Iltimos, aniqroq yozing.\nMasalan: {options}")
    except wikipedia.exceptions.PageError:
        await msg.edit_text("😔 Afsuski, bunday mavzu topilmadi.")
    except Exception as e:
        logging.error(e)
        await msg.edit_text("⚠️ Ma'lumot topilmadi yoki xatolik yuz berdi.")


async def main():
    # Veb-serverni bot bilan birga parallel ishga tushiramiz
    await on_startup(bot)
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot to'xtatildi")