
import os
import logging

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

# НАСТРОЙКИ
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_CHAT_ID")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# ГЛАВНОЕ МЕНЮ
def main_menu():
    keyboard = [
        [
            InlineKeyboardButton("🛒 Заказать услугу", callback_data="order"),
            InlineKeyboardButton("📋 Каталог", callback_data="catalog"),
        ],
        [
            InlineKeyboardButton("⚙️ Настройка eSIM", callback_data="setup"),
            InlineKeyboardButton("❓ Помощь", callback_data="help"),
        ],
        [
            InlineKeyboardButton(
                "👨‍💻 Связаться с нами",
                url="https://t.me/zhiznbvoram"
            )
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


# ЗАПУСК
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "💙 Добро пожаловать в eSIM HELP!\n\n"
        "Поможем с подключением, установкой "
        "и настройкой eSIM.\n\n"
        "Выберите нужный раздел:",
        reply_markup=main_menu()
    )


# ОБРАБОТКА КНОПОК
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "catalog":
        await query.edit_message_text(
            "📋 КАТАЛОГ eSIM HELP\n\n"
            "1. Консультация по eSIM\n"
            "2. Помощь с установкой\n"
            "3. Настройка интернета\n"
            "4. Перенос eSIM\n\n"
            "Для оформления заявки нажмите Заказать услугу.",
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
            "Мы поможем разобраться с установкой eSIM.\n\n"
            "Укажите модель вашего телефона "
            "и опишите проблему через раздел заказа.",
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
            "Напишите нам:\n"
            "@zhiznbvoram",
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
            "Выберите нужную услугу:",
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
            "3. Что вам необходимо сделать\n\n"
            "Не отправляйте пароли, QR-коды "
            "или секретные коды активации."
        )

    elif query.data == "home":
        context.user_data.clear()
        await query.edit_message_text(
            "💙 eSIM HELP\n\nВыберите раздел:",
            reply_markup=main_menu()
        )


# ПРИЁМ ЗАЯВОК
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
        f"👤 Имя пользователя: {user.full_name}\n"
        f"🆔 Telegram ID: {user.id}\n"
        f"📦 Услуга: {service}\n"
        f"📝 Детали: {details}"
    )

    if ADMIN_ID:
        try:
            await context.bot.send_message(
                chat_id=int(ADMIN_ID),
                text=admin_message
            )
        except Exception:
            logging.exception("Не удалось отправить заявку администратору")
            await update.message.reply_text(
                "⚠️ Не удалось передать заявку администратору. "
                "Напишите @zhiznbvoram."
            )
            return
    else:
        logging.warning("ADMIN_CHAT_ID не настроен. Заявка не отправлена.")

        await update.message.reply_text(
            "⚠️ Приём заявок пока настраивается.\n"
            "Свяжитесь с администратором: @zhiznbvoram"
        )
        context.user_data.clear()
        return

    context.user_data.clear()

    await update.message.reply_text(
        "✅ Ваша заявка отправлена!\n\n"
        "Администратор свяжется с вами.",
        reply_markup=main_menu()
    )


# ОТМЕНА
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Заявка отменена.",
        reply_markup=main_menu()
    )


# ЗАПУСК БОТА
def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, receive_order)
    )

    print("eSIM HELP BOT запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
