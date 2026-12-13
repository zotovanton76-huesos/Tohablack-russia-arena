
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
    ContextTypes,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL = "@TohaArena"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

def subscription_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Подписаться на канал", url="https://t.me/TohaArena")],
        [InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subscription")],
    ])

async def is_subscribed(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL,
            user_id=user_id,
        )
        return (
            member.status in ("creator", "administrator", "member")
            or (member.status == "restricted" and member.is_member)
        )
    except Exception:
        logging.exception("Не удалось проверить подписку")
        return False

async def show_subscription(update: Update):
    text = (
        "👋 Добро пожаловать в BLACK RUSSIA ARENA!\n\n"
        "Чтобы пользоваться ботом, подпишись на наш канал "
        "@TohaArena, а затем нажми «Проверить подписку»."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=subscription_keyboard(),
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=subscription_keyboard(),
        )

async def show_main_menu(update: Update):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎮 Выбрать сервер", callback_data="servers")],
        [InlineKeyboardButton("👤 Мой профиль", callback_data="profile")],
    ])

    text = (
        "🔥 BLACK RUSSIA ARENA\n\n"
        "Подписка подтверждена!\n"
        "Добро пожаловать в главное меню."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=keyboard,
        )
    else:
        await update.message.reply_text(
            text,
            reply_markup=keyboard,
        )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if await is_subscribed(user_id, context):
        await show_main_menu(update)
    else:
        await show_subscription(update)

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if query.data == "check_subscription":
        if await is_subscribed(user_id, context):
            await show_main_menu(update)
        else:
            await query.answer(
                "Ты ещё не подписался на канал!",
                show_alert=True,
            )
            await show_subscription(update)

    elif query.data == "servers":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("Ярославль", callback_data="server_yaroslavl")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="back")],
        ])
        await query.edit_message_text(
            "🌍 Выбери сервер Black Russia:",
            reply_markup=keyboard,
        )

    elif query.data == "server_yaroslavl":
        await query.edit_message_text(
            "🏙 Сервер: Ярославль\n\n"
            "Следующим шагом добавим регистрацию игрового ника "
            "и игровые режимы."
        )

    elif query.data == "profile":
        await query.edit_message_text(
            f"👤 Твой Telegram ID: {user_id}"
        )

    elif query.data == "back":
        await show_main_menu(update)

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в переменных Railway")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    logging.info("BLACK RUSSIA ARENA запущен")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await app.updater.idle()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
