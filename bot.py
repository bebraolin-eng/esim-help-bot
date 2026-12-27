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
            f"Телефон: {context.user_data['phone']}\n"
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
            "оплатите счет ниже,после чего вам будут отправлены куар коды.",
            reply_markup=MENU,
        )


application.add_handler(CommandHandler("start", start))
application.add_handler(
    CallbackQueryHandler(
        product_selected,
        pattern=r"^product_"
    )
)
application.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text)
)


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


api = FastAPI(lifespan=lifespan)


@api.get("/")
async def health():
    return {"status": "ok", "bot": "eSIM HELP"}


@api.post("/telegram")
async def telegram_webhook(request: Request):
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    data = await request.json()
    update = Update.de_json(data, application.bot)

    await application.update_queue.put(update)

    return JSONResponse({"ok": True})
