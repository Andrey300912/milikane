import os
import logging
import asyncio
import time
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

# ===== НАСТРОЙКИ =====
BOT_TOKEN = "9269903440:AAEkzBCTPJox9N7-Da8tCrpnYL8gFO5bwiw"
ADMIN_ID = 1849284864
WEBHOOK_URL = "https://milikane.onrender.com/webhook"   # /webhook на конце обязательно

# ДВА РАЗНЫХ ID:
CHANNEL_ID = -1004367100118     # <-- ID КАНАЛА (откуда ловим новые посты). Бери из ссылки на пост: t.me/c/1234567890/... -> -1001234567890
CHAT_ID = -1004398058067         # <-- ID ЧАТА обсуждения (куда пишем блок с кнопками). Это то, что у тебя уже работает

# Текст НАД картинкой. "" = без текста
CAPTION = ""

# Кнопки (как на фото). Ссылку на chat ты не давал — впиши сам!
FRIEND_LINKS = [
    ("chat 💬",      "https://t.me/+h0UwxXm_kgtiZjdi"),
    ("boost ⚡",      "https://t.me/boost/millicane"),
    ("TikTok",       "https://www.tiktok.com/@millicane2?_r=1&_t=ZN-9CJ4wB68jwM"),
    ("inst",         "https://www.instagram.com/millicane2?cnvx=bmF6eXhrMzlvMDF6&utm_source=qr"),
    ("SoundCloud",   "https://on.soundcloud.com/43jtk66zqjA8h1nqTw"),
    ("LIVE CHANNEL", "https://t.me/millicane2lifechannel"),
]

# ПРЕДОХРАНИТЕЛЬ ОТ ФЛУДА. 0 = под каждый пост (как просил).
# Если бот начнёт спамить при серии постов — поставь, например, 60 (сек).
COOLDOWN = 0

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
_last = {"ts": 0}


def get_keyboard():
    kb = []
    for i in range(0, min(4, len(FRIEND_LINKS)), 2):
        row = [InlineKeyboardButton(text=FRIEND_LINKS[i][0], url=FRIEND_LINKS[i][1])]
        if i + 1 < len(FRIEND_LINKS):
            row.append(InlineKeyboardButton(text=FRIEND_LINKS[i+1][0], url=FRIEND_LINKS[i+1][1]))
        kb.append(row)
    for i in range(4, len(FRIEND_LINKS)):
        kb.append([InlineKeyboardButton(text=FRIEND_LINKS[i][0], url=FRIEND_LINKS[i][1])])
    return InlineKeyboardMarkup(inline_keyboard=kb)


# ===== ГЛАВНОЕ: ловим новый пост в канале =====
@dp.channel_post()
async def on_new_post(post: types.ChannelPost):
    if post.chat.id != CHANNEL_ID:
        return

    now = time.time()
    if COOLDOWN and (now - _last["ts"]) < COOLDOWN:
        logging.info(f"Пропущен пост {post.message_id} (cooldown)")
        return
    _last["ts"] = now

    keyboard = get_keyboard()
    image_path = "friend_ad.png"

    # КЛЮЧЕВАЯ СТРОКА: thread_id = id поста в канале -> сообщение станет комментарием под ним
    thread = post.message_id

    try:
        if os.path.exists(image_path):
            await bot.send_photo(
                chat_id=CHAT_ID,
                photo=FSInputFile(image_path),
                caption=CAPTION if CAPTION else None,
                reply_markup=keyboard,
                message_thread_id=thread          # <-- вот это крепит под пост
            )
        else:
            await bot.send_message(
                chat_id=CHAT_ID,
                text=CAPTION if CAPTION else "🔥",
                reply_markup=keyboard,
                message_thread_id=thread          # <-- и тут
            )
        logging.info(f"✅ Комментарий под постом {post.message_id} отправлен")
    except Exception as e:
        logging.error(f"❌ Ошибка авто-комментария: {e}")


# ===== РУЧНЫЕ КОМАНДЫ (для проверки) =====
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Доступ запрещён")
        return
    await message.answer(
        "👋 Бот канала друга готов.\n\n"
        "/send — отправить блок вручную в чат\n"
        "/test — проверить связь с чатом\n"
        "/check — показать, ловит ли бот посты канала"
    )


@dp.message(Command("test"))
async def cmd_test(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌")
        return
    try:
        await bot.send_message(chat_id=CHAT_ID, text="🧪 Тест чата")
        await message.answer(f"✅ Чат {CHAT_ID} доступен")
    except Exception as e:
        await message.answer(f"❌ Чат: {e}")
    try:
        await bot.send_message(chat_id=CHANNEL_ID, text="🧪 Тест канала")
        await message.answer(f"✅ Канал {CHANNEL_ID} доступен (бот админ)")
    except Exception as e:
        await message.answer(f"❌ Канал: {e}\n\nБот должен быть админом канала!")


@dp.message(Command("check"))
async def cmd_check(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌")
        return
    # Просим пользователя выложить пост в канал и посмотреть логи
    await message.answer(
        f"Бот слушает канал {CHANNEL_ID}.\n"
        f"Выложи тестовый пост в канал — и в чат {CHAT_ID} должен упасть блок с кнопками.\n"
        f"Если не упал — смотри Logs на Render: там будет 'Пропущен' или 'Ошибка' или ничего (значит пост не долетает)."
    )


@dp.message(Command("send"))
async def cmd_send(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌")
        return
    keyboard = get_keyboard()
    image_path = "friend_ad.png"
    try:
        if os.path.exists(image_path):
            await bot.send_photo(chat_id=CHAT_ID, photo=FSInputFile(image_path),
                                 caption=CAPTION if CAPTION else None, reply_markup=keyboard)
        else:
            await bot.send_message(chat_id=CHAT_ID, text=CAPTION if CAPTION else "🔥", reply_markup=keyboard)
        await message.answer(f"✅ Отправлено в {CHAT_ID}")
    except Exception as e:
        await message.answer(f"❌ {e}")

@dp.channel_post()
async def debug_any_post(post: types.ChannelPost):
    logging.info(f"🔍 ПОЙМАЛ POST: chat.id={post.chat.id} msg_id={post.message_id}")
    try:
        await bot.send_message(
            ADMIN_ID,
            f"🔍 Поймал пост из канала.\nchat.id = {post.chat.id}\nВпиши его в CHANNEL_ID, если не совпадает с текущим."
        )
    except Exception as e:
        logging.error(f"debug notify err: {e}")

# ===== ЗАПУСК =====
async def main():
    # Явно разрешаем channel_post, иначе посты не долетят
    await bot.set_webhook(
        WEBHOOK_URL,
        allowed_updates=["message", "channel_post", "edited_channel_post"]
    )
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
