
import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)


# НАСТРОЙКИ
BOT_TOKEN = os.environ["BOT_TOKEN"].strip()
ADMIN_CHAT_ID = int(os.environ["ADMIN_CHAT_ID"].strip())
WEBHOOK_URL = os.environ["WEBHOOK_URL"].strip().rstrip("/")

WEBHOOK_SECRET = (
    os.environ["WEBHOOK_SECRET"]
    .strip()
    .strip('"')
    .strip("'")
)

if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", WEBHOOK_SECRET):
    raise ValueError(
        "Invalid WEBHOOK_SECRET: use only English letters, numbers, _ and -"
    )


CONTACT = "https://t.me/zhiznbvoram"


# КАТАЛОГ ТОВАРОВ
PRODUCTS = {
    "alfa": ("eSIM Альфа-Банка", "45 $"),
    "vtb": ("eSIM ВТБ", "35 $"),
}


# ГЛАВНОЕ МЕНЮ
MENU = ReplyKeyboardMarkup(
    [
        [
            KeyboardButton("🛍 Каталог"),
            KeyboardButton("📱 купить eSIM"),
        ],
        [
            KeyboardButton("❓ Помощь"),
            KeyboardButton("☎️ Связаться"),
        ],
    ],
    resize_keyboard=True,
)


# СОЗДАНИЕ TELEGRAM APPLICATION
application = (
    Application.builder()
    .token(BOT_TOKEN)
    .updater(None)
    .build()
)


# КОМАНДА START
async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    context.user_data.clear()

    await update.message.reply_text(
        "Добро пожаловать в eSIM buy! 📱\n\n"
        "Здесь ты можешь выбрать eSIM и оставить заявку.",
        reply_markup=MENU,
    )


# ПОКАЗ КАТАЛОГА
async def show_catalog(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    keyboard = []

    for key, (name, price) in PRODUCTS.items():
        keyboard.append([
            InlineKeyboardButton(
                f"{name} — {price}",
                callback_data=f"product_{key}",
            )
        ])

    await update.message.reply_text(
        "📱 Наш каталог eSIM:\n\nВыбери нужный вариант:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ВЫБОР ТОВАРА
async def product_selected(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    query = update.callback_query
    await query.answer()

    key = query.data.replace("product_", "")

    if key not in PRODUCTS:
        await query.message.reply_text("Товар не найден.")
        return

    name, price = PRODUCTS[key]

    context.user_data.clear()
    context.user_data["product"] = name
    context.user_data["price"] = price
    context.user_data["step"] = "name"

    await query.message.reply_text(
        f"Вы выбрали: {name}\n"
        f"Цена: {price}\n\n"
        "Как вас зовут?"
    )


# ОБРАБОТКА СООБЩЕНИЙ
async def handle_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    message = update.message
    text = message.text.strip()

    if text == "🛍 Каталог":
        await show_catalog(update, context)
        return

    if text == "📱 Заказать eSIM":
        await show_catalog(update, context)
        return

    if text == "❓ Помощь":
        await message.reply_text(
            "Чтобы оформить заявку:\n"
            "1. Открой каталог.\n"
            "2. Выбери eSIM.\n"
            "3. оставь данные для связи.\n\n"
            "Если нужна помощь, нажми «Связаться».",
            reply_markup=MENU,
        )
        return

    if text == "☎️ Связаться":
        await message.reply_text(
            f"Связаться с нами: {CONTACT}",
            reply_markup=MENU,
        )
        return

    step = context.user_data.get("step")

    if not step:
        await message.reply_text(
            "Выбери действие в меню 👇",
            reply_markup=MENU,
        )
        return

    # ИМЯ
    if step == "name":
        context.user_data["name"] = text
        context.user_data["step"] = "phone"

        await message.reply_text(
            "Укажи модель своего телефона:"
        )
        return

    # МОДЕЛЬ ТЕЛЕФОНА
    if step == "phone":
        context.user_data["phone"] = text
        context.user_data["step"] = "task"

        await message.reply_text(
            "Что именно тебе нужно?\n"
            "Например: помощь с установкой eSIM."
        )
        return

    # ЗАВЕРШЕНИЕ ЗАЯВКИ
    if step == "task":
        context.user_data["task"] = text

        user = update.effective_user

        username = (
            f"@{user.username}"
            if user.username
            else "не указан"
        )

        order = (
            "📥 НОВАЯ ЗАЯВКА eSIM HELP\n\n"
            f"Товар: {context.user_data['product']}\n"
            f"Цена: {context.user_data['price']}\n"
            f"Имя: {context.user_data['name']}\n"
            f"Модель телефона: {context.user_data['phone']}\n"
            f"Запрос: {context.user_data['task']}\n"
            f"Telegram: {username}\n"
            f"ID клиента: {user.id}"
        )

        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=order,
        )

        context.user_data.clear()

        await message.reply_text(
            "✅ Заявка отправлена!\n"
            "Администратор свяжется с тобой "
            "для дальнейшего оформления.",
            reply_markup=MENU,
        )
        return


# РЕГИСТРАЦИЯ ОБРАБОТЧИКОВ
application.add_handler(
    CommandHandler("start", start)
)

application.add_handler(
    CallbackQueryHandler(
        product_selected,
        pattern=r"^product_",
    )
)

application.add_handler(
    MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_text,
    )
)


# ЗАПУСК WEBHOOK
@asynccontextmanager
async def lifespan(api: FastAPI):
    await application.initialize()
    await application.start()

    await application.bot.set_webhook(
        url=f"{WEBHOOK_URL}/telegram",
        secret_token=WEBHOOK_SECRET,
        allowed_updates=Update.ALL_TYPES,
    )

    yield

    await application.stop()
    await application.shutdown()


# FASTAPI
api = FastAPI(lifespan=lifespan)


@api.get("/")
async def health():
    return {
        "status": "ok",
        "bot": "eSIM HELP",
    }


@api.post("/telegram")
async def telegram_webhook(request: Request):
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    data = await request.json()

    update = Update.de_json(
        data,
        application.bot,
    )

    await application.update_queue.put(update)

    return JSONResponse({"ok": True})
