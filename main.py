import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "9269903440:AAEkzBCTPJox9N7-Da8tCrpnYL8gFO5bwiw"
ADMIN_ID = 1849284864
WEBHOOK_URL = "https://milikane.onrender.com/webhook"   # <-- обязательно /webhook на конце

# Куда пишем (чат обсуждения "милликейн Chat Helper"). Вставь ЧИСЛОВОЙ ID, см. инструкцию ниже.
FRIEND_CHANNEL_ID = -1004398058067

# Текст НАД картинкой. "" = без текста (как ты и хотел, без "заходи к нам").
CAPTION = ""

# Кнопки в нужном порядке (как на фото)
FRIEND_LINKS = [
    ("chat 💬",        "https://t.me/+h0UwxXm_kgtiZjdi"),          # <-- ЭТОЙ ССЫЛКИ У ТЕБЯ НЕ БЫЛО
    ("boost ⚡",        "https://t.me/boost/millicane"),
    ("TikTok",         "https://www.tiktok.com/@millicane2?_r=1&_t=ZN-9CJ4wB68jwM"),
    ("inst",           "https://www.instagram.com/millicane2?cnvx=bmF6eXhrMzlvMDF6&utm_source=qr"),
    ("SoundCloud",     "https://on.soundcloud.com/43jtk66zqjA8h1nqTw"),
    ("LIVE CHANNEL",   "https://t.me/millicane2lifechannel"),
]

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def get_keyboard():
    """2 кнопки в ряд, потом по одной (как на скрине)"""
    kb = []
    for i in range(0, min(4, len(FRIEND_LINKS)), 2):
        row = [InlineKeyboardButton(text=FRIEND_LINKS[i][0], url=FRIEND_LINKS[i][1])]
        if i + 1 < len(FRIEND_LINKS):
            row.append(InlineKeyboardButton(text=FRIEND_LINKS[i+1][0], url=FRIEND_LINKS[i+1][1]))
        kb.append(row)
    for i in range(4, len(FRIEND_LINKS)):
        kb.append([InlineKeyboardButton(text=FRIEND_LINKS[i][0], url=FRIEND_LINKS[i][1])])
    return InlineKeyboardMarkup(inline_keyboard=kb)


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Доступ запрещён")
        return
    await message.answer(
        "👋 Бот канала друга готов.\n\n"
        "/send — отправить картинку с кнопками в канал\n"
        "/test — проверить связь с каналом"
    )


@dp.message(Command("test"))
async def cmd_test(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌")
        return
    try:
        await bot.send_message(chat_id=FRIEND_CHANNEL_ID, text="🧪 Тест")
        await message.answer(f"✅ Связь с {FRIEND_CHANNEL_ID} есть")
    except Exception as e:
        await message.answer(f"❌ {e}\n\nБот должен быть админом чата + проверь ID")


@dp.message(Command("send"))
async def cmd_send(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌")
        return
    keyboard = get_keyboard()
    image_path = "friend_ad.png"   # PNG
    try:
        if os.path.exists(image_path):
            await bot.send_photo(
                chat_id=FRIEND_CHANNEL_ID,
                photo=FSInputFile(image_path),
                caption=CAPTION if CAPTION else None,
                reply_markup=keyboard
            )
        elif CAPTION:
            await bot.send_message(chat_id=FRIEND_CHANNEL_ID, text=CAPTION, reply_markup=keyboard)
        else:
            await message.answer("❌ Нет friend_ad.png и CAPTION пустой")
            return
        await message.answer(f"✅ Отправлено в {FRIEND_CHANNEL_ID}")
    except Exception as e:
        await message.answer(f"❌ {e}\n\nБот должен быть админом чата!")


# ===== ЗАПУСК =====
async def main():
    await bot.set_webhook(WEBHOOK_URL)
    logging.info(f"✅ Webhook установлен: {WEBHOOK_URL}")

    app = web.Application()
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")

    async def health(request):
        return web.Response(text="Bot is alive!")
    app.router.add_get("/", health)

    setup_application(app, dp, bot=bot)

    port = int(os.environ.get("PORT", 8080))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    logging.info(f"🚀 Сервер на порту {port}")
    await site.start()

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()
        await bot.session.close()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Остановлен")
