
import os
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL = "@TohaArena"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def subscription_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Подписаться на канал", url="https://t.me/TohaArena")],
        [InlineKeyboardButton("✅ Проверить подписку", callback_data="check_subscription")],
    ])


async def is_subscribed(user_id, context):
    try:
        member = await context.bot.get_chat_member(CHANNEL, user_id)
        return (
            member.status in ("creator", "administrator", "member")
            or (member.status == "restricted" and member.is_member)
        )
    except Exception:
        logger.exception("Ошибка проверки подписки")
        return False


async def show_subscription(update):
    text = (
        "👋 Добро пожаловать в BLACK RUSSIA ARENA!\n\n"
        "Для доступа к боту подпишись на канал @TohaArena "
        "и нажми «Проверить подписку»."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, reply_markup=subscription_keyboard()
        )
    else:
        await update.message.reply_text(
            text, reply_markup=subscription_keyboard()
        )


async def show_main_menu(update):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🎮 Выбрать сервер", callback_data="servers")],
        [InlineKeyboardButton("👤 Мой профиль", callback_data="profile")],
    ])

    text = (
        "🔥 BLACK RUSSIA ARENA\n\n"
        "✅ Подписка подтверждена!\n"
        "Добро пожаловать в главное меню."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, reply_markup=keyboard
        )
    else:
        await update.message.reply_text(text, reply_markup=keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if await is_subscribed(user_id, context):
        await show_main_menu(update)
    else:
        await show_subscription(update)


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id

    if query.data == "check_subscription":
        if await is_subscribed(user_id, context):
            await query.answer("Подписка подтверждена!")
            await show_main_menu(update)
        else:
            await query.answer(
                "Ты ещё не подписался на канал!",
                show_alert=True,
            )
        return

    await query.answer()

    if not await is_subscribed(user_id, context):
        await show_subscription(update)
        return

    if query.data == "servers":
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
            "Следующим шагом добавим игровой ник и режимы."
        )

    elif query.data == "profile":
        await query.edit_message_text(
            f"👤 Твой Telegram ID: {user_id}"
        )

    elif query.data == "back":
        await show_main_menu(update)


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в Railway Variables")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    logger.info("BLACK RUSSIA ARENA запущен")
    app.run_polling()


if __name__ == "__main__":
    main()
