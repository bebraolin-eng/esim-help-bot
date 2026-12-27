
import os
import logging
import hmac
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# SETTINGS
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_CHAT_ID")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing")

if not ADMIN_ID:
    raise RuntimeError("ADMIN_CHAT_ID is missing")

if not WEBHOOK_URL:
    raise RuntimeError("WEBHOOK_URL is missing")

if not WEBHOOK_SECRET:
    raise RuntimeError("WEBHOOK_SECRET is missing")

if not (1 <= len(WEBHOOK_SECRET) <= 256):
    raise RuntimeError("Invalid WEBHOOK_SECRET length")

if not all(
    c.isalnum() or c in "_-"
    for c in WEBHOOK_SECRET
):
    raise RuntimeError("Invalid WEBHOOK_SECRET characters")

# TELEGRAM APPLICATION
bot_app = (
    Application.builder()
    .token(TOKEN)
    .updater(None)
    .build()
)


def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "🛒 Заказать услугу",
                callback_data="order"
            ),
            InlineKeyboardButton(
                "📋 Каталог",
                callback_data="catalog"
            ),
        ],
        [
            InlineKeyboardButton(
                "⚙️ Настройка eSIM",
                callback_data="setup"
            ),
            InlineKeyboardButton(
                "❓ Помощь",
                callback_data="help"
            ),
        ],
        [
            InlineKeyboardButton(
                "👨‍💻 Связаться с нами",
                url="https://t.me/zhiznbvoram"
            )
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "💙 Добро пожаловать в eSIM HELP!\n\n"
        "Поможем с установкой и настройкой eSIM.\n\n"
        "Выберите нужный раздел:",
        reply_markup=main_menu()
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "catalog":
        await query.edit_message_text(
            "📋 КАТАЛОГ eSIM HELP\n\n"
            "1. Консультация по eSIM\n"
            "2. Помощь с установкой\n"
            "3. Настройка интернета\n"
            "4. Перенос eSIM",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "🛒 Заказать услугу",
                    callback_data="order"
                )],
                [InlineKeyboardButton(
                    "⬅️ Главное меню",
                    callback_data="home"
                )]
            ])
        )

    elif query.data == "setup":
        await query.edit_message_text(
            "⚙️ ПОМОЩЬ С НАСТРОЙКОЙ eSIM\n\n"
            "Мы поможем разобраться с установкой eSIM.\n"
            "Для обращения оставьте заявку.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton(
                    "🛒 Оставить заявку",
                    callback_data="order"
                )],
                [InlineKeyboardButton(
                    "⬅️ Главное меню",
                    callback_data="home"
                )]
            ])
        )

    elif query.data == "help":
        await query.edit_message_text(
            "❓ НУЖНА ПОМОЩЬ?\n\n"
            "Напишите администратору: @zhiznbvoram",
            reply_markup=main_menu()
        )

    elif query.data == "order":
        context.user_data["waiting_order"] = True

        keyboard = [
            [InlineKeyboardButton("📱 Установка eSIM", callback_data="service_install")],
            [InlineKeyboardButton("🌐 Настройка интернета", callback_data="service_internet")],
            [InlineKeyboardButton("🔄 Перенос eSIM", callback_data="service_transfer")],
            [InlineKeyboardButton("💬 Консультация", callback_data="service_consult")],
        ]

        await query.edit_message_text(
            "🛒 ОФОРМЛЕНИЕ ЗАЯВКИ\n\n"
            "Выберите услугу:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data.startswith("service_"):
        services = {
            "service_install": "Установка eSIM",
            "service_internet": "Настройка интернета",
            "service_transfer": "Перенос eSIM",
            "service_consult": "Консультация",
        }

        context.user_data["service"] = services[query.data]
        context.user_data["waiting_order"] = True

        await query.edit_message_text(
            f"Вы выбрали: {services[query.data]}\n\n"
            "Напишите одним сообщением:\n"
            "1. Ваше имя\n"
            "2. Модель телефона\n"
            "3. Что необходимо сделать\n\n"
            "Не отправляйте пароли, QR-коды "
            "или секретные коды активации."
        )

    elif query.data == "home":
        context.user_data.clear()

        await query.edit_message_text(
            "💙 eSIM HELP\n\nВыберите раздел:",
            reply_markup=main_menu()
        )


async def receive_order(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not context.user_data.get("waiting_order"):
        return

    user = update.effective_user
    service = context.user_data.get("service", "Не указана")
    details = update.message.text

    admin_message = (
        "🔔 НОВАЯ ЗАЯВКА eSIM HELP\n\n"
        f"👤 Клиент: {user.full_name}\n"
        f"🆔 Telegram ID: {user.id}\n"
        f"📦 Услуга: {service}\n"
        f"📝 Детали: {details}"
    )

    try:
        await context.bot.send_message(
            chat_id=int(ADMIN_ID),
            text=admin_message
        )
    except Exception:
        logger.exception("Admin notification failed")

        await update.message.reply_text(
            "⚠️ Не удалось отправить заявку.\n"
            "Напишите @zhiznbvoram."
        )
        return

    context.user_data.clear()

    await update.message.reply_text(
        "✅ Ваша заявка отправлена!\n"
        "Администратор свяжется с вами.",
        reply_markup=main_menu()
    )


async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    context.user_data.clear()

    await update.message.reply_text(
        "Заявка отменена.",
        reply_markup=main_menu()
    )


bot_app.add_handler(CommandHandler("start", start))
bot_app.add_handler(CommandHandler("cancel", cancel))
bot_app.add_handler(CallbackQueryHandler(buttons))
bot_app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, receive_order)
)


# WEBHOOK LIFECYCLE
@asynccontextmanager
async def lifespan(app: FastAPI):
    await bot_app.initialize()
    await bot_app.start()

    await bot_app.bot.set_webhook(
        url=f"{WEBHOOK_URL}/telegram",
        secret_token=WEBHOOK_SECRET,
        allowed_updates=Update.ALL_TYPES
    )

    logger.info("eSIM HELP webhook started")

    try:
        yield
    finally:
        await bot_app.stop()
        await bot_app.shutdown()


api = FastAPI(lifespan=lifespan)


@api.get("/")
async def health():
    return {"status": "ok", "bot": "eSIM HELP"}


@api.post("/telegram")
async def telegram_webhook(request: Request):
    supplied_secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token", ""
    )

    if not hmac.compare_digest(
        supplied_secret,
        WEBHOOK_SECRET
    ):
        raise HTTPException(
            status_code=403,
            detail="Forbidden"
        )

    try:
        data = await request.json()
        update = Update.de_json(data, bot_app.bot)
        await bot_app.process_update(update)
    except Exception:
        logger.exception("Webhook update processing failed")
        raise HTTPException(
            status_code=500,
            detail="Update processing failed"
        )

    return PlainTextResponse("OK")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "bot:api",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "10000"))
    )
