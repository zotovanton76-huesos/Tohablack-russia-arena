
import os
import re
import sqlite3
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL = "@TohaArena"
ADMIN_ID = 1391583910
GUARANTOR = "Pahan_Winstonov"
DB_PATH = os.getenv("DB_PATH", "arena.db")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

SERVERS = [
    "RED", "GREEN", "BLUE", "YELLOW", "ORANGE", "PURPLE",
    "LIME", "PINK", "CHERRY", "BLACK", "INDIGO", "WHITE",
    "MAGENTA", "CRIMSON", "GOLD", "AZURE", "PLATINUM",
    "AQUA", "GRAY", "ICE", "CHILLI", "CHOCO",
    "MOSCOW", "SPB", "UFA", "SOCHI", "KAZAN", "SAMARA",
    "ROSTOV", "ANAPA", "EKB", "KRASNODAR", "ARZAMAS",
    "NOVOSIB", "GROZNY", "SARATOV", "OMSK", "IRKUTSK",
    "VOLGOGRAD", "VORONEZH", "BELGOROD", "MAKHACHKALA",
    "VLADIKAVKAZ", "VLADIVOSTOK", "KALININGRAD",
    "CHELYABINSK", "KRASNOYARSK", "CHEBOKSARY",
    "KHABAROVSK", "PERM", "TULA", "RYAZAN", "MURMANSK",
    "PENZA", "KURSK", "ARKHANGELSK", "ORENBURG", "KIROV",
    "KEMEROVO", "TYUMEN", "TOLYATTI", "IVANOVO",
    "STAVROPOL", "SMOLENSK", "PSKOV", "BRYANSK", "OREL",
    "YAROSLAVL", "BARNAUL", "LIPETSK", "ULYANOVSK",
    "YAKUTSK", "TAMBOV", "BRATSK", "ASTRAKHAN", "CHITA",
    "KOSTROMA", "VLADIMIR", "KALUGA", "NOVGOROD",
    "TAGANROG", "VOLOGDA", "TVER", "TOMSK", "IZHEVSK",
    "SURGUT", "PODOLSK", "MAGADAN", "CHEREPOVETS",
    "NORILSK", "ASTANA", "TASHKENT", "MINSK"
]

LOCATIONS = [
    "Бусаево — FH 5112",
    "Центральный банк",
]

PAGE_SIZE = 12


def db():
    return sqlite3.connect(DB_PATH)


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER NOT NULL,
                server_id INTEGER NOT NULL,
                nickname TEXT NOT NULL,
                PRIMARY KEY (user_id, server_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                creator_id INTEGER NOT NULL,
                creator_nick TEXT NOT NULL,
                server_id INTEGER NOT NULL,
                mode TEXT NOT NULL,
                amount TEXT NOT NULL,
                location TEXT NOT NULL,
                conditions TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                joiner_id INTEGER,
                joiner_nick TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                nickname TEXT NOT NULL,
                server_id INTEGER NOT NULL,
                rating INTEGER NOT NULL,
                review_text TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def get_nickname(user_id, server_id):
    with db() as conn:
        row = conn.execute(
            "SELECT nickname FROM players WHERE user_id=? AND server_id=?",
            (user_id, server_id),
        ).fetchone()
    return row[0] if row else None


def save_nickname(user_id, server_id, nickname):
    with db() as conn:
        conn.execute("""
            INSERT INTO players (user_id, server_id, nickname)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, server_id)
            DO UPDATE SET nickname=excluded.nickname
        """, (user_id, server_id, nickname))


def get_server_name(server_id):
    if 1 <= server_id <= len(SERVERS):
        return SERVERS[server_id - 1]
    return "Неизвестный сервер"

def format_money(value):
    return f"{int(value):,}".replace(",", " ")


def prize_calculation(stake):
    stake = int(stake)
    total_bank = stake * 2
    guarantor_fee = total_bank * 10 // 100
    winner_receives = total_bank - guarantor_fee
    return total_bank, guarantor_fee, winner_receives


def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎮 Выбрать сервер", callback_data="servers:0")],
        [InlineKeyboardButton("⭐ Отзывы", callback_data="reviews")],
        [InlineKeyboardButton("👤 Мой профиль", callback_data="profile")],
    ])


def server_keyboard(page):
    start = page * PAGE_SIZE
    end = min(start + PAGE_SIZE, len(SERVERS))

    buttons = []
    for i in range(start, end):
        buttons.append([
            InlineKeyboardButton(
                f"№{i + 1} — {SERVERS[i]}",
                callback_data=f"server:{i + 1}",
            )
        ])

    nav = []
    if page > 0:
        nav.append(
            InlineKeyboardButton("⬅️", callback_data=f"servers:{page - 1}")
        )
    if end < len(SERVERS):
        nav.append(
            InlineKeyboardButton("➡️", callback_data=f"servers:{page + 1}")
        )
    if nav:
        buttons.append(nav)

    buttons.append([
        InlineKeyboardButton("🔎 Найти сервер", callback_data="searchservers")
    ])
    buttons.append([
        InlineKeyboardButton("🏠 Главное меню", callback_data="home")
    ])

    return InlineKeyboardMarkup(buttons)


def search_results_keyboard(results):
    buttons = []

    for server_id in results:
        buttons.append([
            InlineKeyboardButton(
                f"№{server_id} — {get_server_name(server_id)}",
                callback_data=f"server:{server_id}",
            )
        ])

    buttons.append([
        InlineKeyboardButton("🔎 Искать ещё", callback_data="searchservers")
    ])
    buttons.append([
        InlineKeyboardButton("⬅️ К списку серверов", callback_data="servers:0")
    ])

    return InlineKeyboardMarkup(buttons)


def location_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "📍 Бусаево — FH 5112",
            callback_data="location:0"
        )],
        [InlineKeyboardButton(
            "🏦 Центральный банк",
            callback_data="location:1"
        )],
        [InlineKeyboardButton("❌ Отмена", callback_data="home")],
    ])


def server_menu(server_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🪙 Монетка", callback_data=f"mode:coin:{server_id}")],
        [InlineKeyboardButton("⚔️ Дуэль 1 на 1", callback_data=f"mode:duel:{server_id}")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="servers:0")],
    ])


def mode_keyboard(mode, server_id):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Создать игру", callback_data=f"create:{mode}:{server_id}")],
        [InlineKeyboardButton("🎮 Играть", callback_data=f"rooms:{mode}:{server_id}")],
        [InlineKeyboardButton("⬅️ Назад", callback_data=f"server:{server_id}")],
    ])


def room_keyboard(room_id, creator_id, user_id):
    buttons = []

    if creator_id == user_id:
        buttons.append([
            InlineKeyboardButton(
                "❌ Отменить игру",
                callback_data=f"cancelroom:{room_id}"
            )
        ])
    else:
        buttons.append([
            InlineKeyboardButton(
                "✅ Присоединиться",
                callback_data=f"joinroom:{room_id}"
            )
        ])

    buttons.append([
        InlineKeyboardButton("⬅️ К списку игр", callback_data="backrooms")
    ])

    return InlineKeyboardMarkup(buttons)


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


def subscription_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "📢 Подписаться на канал",
            url="https://t.me/TohaArena"
        )],
        [InlineKeyboardButton(
            "✅ Проверить подписку",
            callback_data="check_subscription"
        )],
    ])


async def show_subscription(update):
    text = (
        "👋 Добро пожаловать в BLACK RUSSIA ARENA!\n\n"
        "Для доступа подпишись на канал @TohaArena "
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


async def show_home(update):
    text = "🔥 BLACK RUSSIA ARENA\n\nВыбирай действие:"

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text, reply_markup=main_keyboard()
        )
    else:
        await update.message.reply_text(
            text, reply_markup=main_keyboard()
        )


async def show_server(update, server_id):
    name = get_server_name(server_id)
    text = (
        f"🏙 СЕРВЕР: {name}\n\n"
        f"🛡 ГАРАНТ\n{GUARANTOR}\n\n"
        "Выбери игровой режим:"
    )
    await update.callback_query.edit_message_text(
        text, reply_markup=server_menu(server_id)
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if await is_subscribed(update.effective_user.id, context):
        await show_home(update)
    else:
        await show_subscription(update)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Действие отменено.")
    await show_home(update)


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data
    if data == "reviews":
        keyboard = [
            [InlineKeyboardButton("✍️ Оставить отзыв", callback_data="review_add")],
            [InlineKeyboardButton("📖 Посмотреть все отзывы", callback_data="review_list:0")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="home")]
        ]
        await query.edit_message_text(
            "⭐ ОТЗЫВЫ ИГРОКОВ\n\n"
            "Здесь игроки делятся своим мнением о BLACK RUSSIA ARENA.\n"
            "Ты можешь оставить свой отзыв или прочитать отзывы других игроков.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if data == "review_add":
        keyboard = [
            [InlineKeyboardButton("⭐ 1", callback_data="review_rate:1"),
             InlineKeyboardButton("⭐⭐ 2", callback_data="review_rate:2")],
            [InlineKeyboardButton("⭐⭐⭐ 3", callback_data="review_rate:3")],
            [InlineKeyboardButton("⭐⭐⭐⭐ 4", callback_data="review_rate:4")],
            [InlineKeyboardButton("⭐⭐⭐⭐⭐ 5", callback_data="review_rate:5")],
            [InlineKeyboardButton("⬅️ Назад", callback_data="reviews")]
        ]
        await query.edit_message_text(
            "✍️ ОСТАВИТЬ ОТЗЫВ\n\nСначала поставь оценку от 1 до 5 звёзд:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if data.startswith("review_rate:"):
        rating = int(data.split(":")[1])
        context.user_data["review_rating"] = rating
        context.user_data["flow"] = "review_text"
        await query.edit_message_text(
            f"⭐ Твоя оценка: {rating}/5\n\nТеперь напиши текст своего отзыва:"
        )
        return

    if data.startswith("review_list:"):
        offset = int(data.split(":")[1])
        offset = max(0, offset)

        with db() as conn:
            total = conn.execute(
                "SELECT COUNT(*) FROM reviews"
            ).fetchone()[0]

            reviews = conn.execute(
                """
                SELECT nickname, server_id, rating, review_text, created_at
                FROM reviews
                ORDER BY id DESC
                LIMIT 10 OFFSET ?
                """,
                (offset,)
            ).fetchall()

        if not reviews:
            await query.edit_message_text(
                "📖 Пока отзывов нет.\n\n"
                "Будь первым, кто оставит отзыв!",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⬅️ Назад", callback_data="reviews")]
                ])
            )
            return

        message = "⭐ ОТЗЫВЫ ИГРОКОВ\n"
        message += f"Всего отзывов: {total}\n\n"

        for nickname, server_id, rating, review_text, created_at in reviews:
            stars = "⭐" * rating
            server_name = get_server_name(server_id)

            message += (
                f"👤 {nickname}\n"
                f"🏙 Сервер: {server_name}\n"
                f"Оценка: {stars} ({rating}/5)\n"
                f"💬 {review_text}\n"
                f"📅 {created_at}\n"
                "━━━━━━━━━━━━━━\n"
            )

        keyboard = []

        navigation = []

        if offset > 0:
            navigation.append(
                InlineKeyboardButton(
                    "⬅️ Назад",
                    callback_data=f"review_list:{max(0, offset - 10)}"
                )
            )

        if offset + 10 < total:
            navigation.append(
                InlineKeyboardButton(
                    "Вперёд ➡️",
                    callback_data=f"review_list:{offset + 10}"
                )
            )

        if navigation:
            keyboard.append(navigation)

        keyboard.append([
            InlineKeyboardButton("⬅️ В меню отзывов", callback_data="reviews")
        ])

        await query.edit_message_text(
            message,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
        
            if data == "check_subscription":
        if await is_subscribed(user_id, context):
            await query.answer("Подписка подтверждена!")
            await show_home(update)
        else:
            await query.answer(
                "Сначала подпишись на канал!",
                show_alert=True
            )
        return

    if not await is_subscribed(user_id, context):
        await query.answer(
            "Нужна подписка на @TohaArena",
            show_alert=True
        )
        await show_subscription(update)
        return

    await query.answer()

    if data == "home":
        context.user_data.clear()
        await show_home(update)
        return

    if data == "searchservers":
        context.user_data.clear()
        context.user_data["flow"] = "search_server"
        await query.edit_message_text(
            "🔎 НАЙТИ СЕРВЕР\n\n"
            "Напиши название сервера или его номер.\n"
            "Например: ASTANA или 92."
        )
        return

    if data.startswith("servers:"):
        page = int(data.split(":")[1])
        context.user_data.clear()
        await query.edit_message_text(
            "🌍 Выбери сервер Black Russia:",
            reply_markup=server_keyboard(page)
        )
        return

    if data.startswith("server:"):
        server_id = int(data.split(":")[1])
        context.user_data.clear()
        context.user_data["server_id"] = server_id

        nickname = get_nickname(user_id, server_id)
        if nickname:
            await show_server(update, server_id)
        else:
            await query.edit_message_text(
                f"🏙 Сервер: {get_server_name(server_id)}\n\n"
                "✍️ Напиши свой игровой ник на этом сервере:"
            )
            context.user_data["flow"] = "nickname"
        return

    if data == "profile":
        with db() as conn:
            rows = conn.execute(
                "SELECT server_id, nickname FROM players WHERE user_id=?",
                (user_id,)
            ).fetchall()

        if rows:
            lines = ["👤 ТВОЙ ПРОФИЛЬ\n"]
            for sid, nick in rows:
                lines.append(f"🏙 {get_server_name(sid)} — {nick}")
            text = "\n".join(lines)
        else:
            text = "👤 Профиль пока пуст. Сначала выбери сервер."

        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="home")]
            ])
        )
        return

    if data.startswith("mode:"):
        _, mode, sid = data.split(":")
        server_id = int(sid)
        context.user_data["server_id"] = server_id
        context.user_data["mode"] = mode

        mode_name = "🪙 МОНЕТКА" if mode == "coin" else "⚔️ ДУЭЛЬ 1 НА 1"

        await query.edit_message_text(
            f"{mode_name}\n\nЧто хочешь сделать?",
            reply_markup=mode_keyboard(mode, server_id)
        )
        return

    if data.startswith("create:"):
        _, mode, sid = data.split(":")
        server_id = int(sid)
        nickname = get_nickname(user_id, server_id)

        if not nickname:
            await query.edit_message_text(
                "Сначала выбери сервер и укажи игровой ник."
            )
            return

        context.user_data.clear()
        context.user_data["server_id"] = server_id
        context.user_data["mode"] = mode
        context.user_data["flow"] = "location"

        await query.edit_message_text(
            "➕ СОЗДАНИЕ ИГРЫ\n\n"
            "📍 Выбери место встречи в игре:",
            reply_markup=location_keyboard()
        )
        return

    if data.startswith("location:"):
        location_id = int(data.split(":")[1])

        if location_id < 0 or location_id >= len(LOCATIONS):
            await query.answer("Такого места нет.", show_alert=True)
            return

        context.user_data["location"] = LOCATIONS[location_id]
        context.user_data["flow"] = "amount"

        await query.edit_message_text(
            f"✅ Место встречи: {LOCATIONS[location_id]}\n\n"
            "💰 Теперь укажи сумму игровой валюты "
            "(виртуальные рубли Black Russia).\n\n"
            "Например: 100000"
        )
        return

    if data.startswith("rooms:"):
        _, mode, sid = data.split(":")
        server_id = int(sid)
        context.user_data["server_id"] = server_id
        context.user_data["mode"] = mode
        await show_rooms(update, server_id, mode)
        return

    if data == "backrooms":
        server_id = context.user_data.get("server_id")
        mode = context.user_data.get("mode")
        if server_id and mode:
            await show_rooms(update, server_id, mode)
        else:
            await show_home(update)
        return

    if data.startswith("viewroom:"):
        room_id = int(data.split(":")[1])
        await show_room_details(update, room_id)
        return

    if data.startswith("cancelroom:"):
        room_id = int(data.split(":")[1])
        with db() as conn:
            conn.execute(
                "UPDATE rooms SET status='cancelled' "
                "WHERE id=? AND creator_id=? AND status='open'",
                (room_id, user_id)
            )
        await query.edit_message_text("❌ Игра отменена.")
        return

    if data.startswith("joinroom:"):
        room_id = int(data.split(":")[1])

        with db() as conn:
            room = conn.execute(
                "SELECT creator_id, creator_nick, server_id, mode, "
                "amount, location, conditions "
                "FROM rooms WHERE id=? AND status='open'",
                (room_id,)
            ).fetchone()

            if not room:
                await query.edit_message_text(
                    "Эта игра уже недоступна."
                )
                return

            creator_id, creator_nick, server_id, mode, amount, location, conditions = room

            if creator_id == user_id:
                await query.edit_message_text(
                    "Нельзя присоединиться к собственной игре."
                )
                return

            joiner_nick = get_nickname(user_id, server_id)
            if not joiner_nick:
                await query.edit_message_text(
                    "Сначала выбери этот сервер и укажи свой игровой ник."
                )
                return

            cursor = conn.execute(
                "UPDATE rooms SET status='joined', joiner_id=?, joiner_nick=? "
                "WHERE id=? AND status='open'",
                (user_id, joiner_nick, room_id)
            )

            if cursor.rowcount == 0:
                await query.edit_message_text(
                    "Эта игра уже недоступна."
                )
                return

        await query.edit_message_text(
            "✅ Ты присоединился к игре!\n\n"
            f"Сервер: {get_server_name(server_id)}\n"
            f"Создатель: {creator_nick}\n"
            f"Твой ник: {joiner_nick}\n\n"
            "Создателю отправлено уведомление. "
            "Согласуйте дальнейшие действия."
        )

        try:
            await context.bot.send_message(
                creator_id,
                f"🎮 К твоей игре №{room_id} присоединился игрок!\n\n"
                f"Ник: {joiner_nick}\n"
                f"Сервер: {get_server_name(server_id)}"
            )
        except Exception:
            logger.warning("Не удалось отправить уведомление создателю")

        return


async def show_rooms(update, server_id, mode):
    mode_name = "Монетка" if mode == "coin" else "Дуэль 1 на 1"

    with db() as conn:
        rows = conn.execute(
            "SELECT id, creator_nick, amount FROM rooms "
            "WHERE server_id=? AND mode=? AND status='open' "
            "ORDER BY id DESC LIMIT 10",
            (server_id, mode)
        ).fetchall()

    buttons = []
    lines = [
        f"🎮 ИГРЫ: {mode_name}",
        f"🏙 Сервер: {get_server_name(server_id)}",
        "",
    ]

    if not rows:
        lines.append("Пока нет открытых игр.")
    else:
        lines.append("Выбери игру, чтобы посмотреть подробности:")
        for room_id, creator_nick, amount in rows:
            bank, fee, payout = prize_calculation(amount)
            lines.append(
                f"\n#{room_id} — {creator_nick} — ставка "
                f"{format_money(amount)} виртуальных ₽ · банк "
                f"{format_money(bank)} виртуальных ₽"
            )
            buttons.append([
                InlineKeyboardButton(
                    f"Игра #{room_id} — {creator_nick}",
                    callback_data=f"viewroom:{room_id}"
                )
            ])

    buttons.append([
        InlineKeyboardButton(
            "⬅️ Назад",
            callback_data=f"mode:{mode}:{server_id}"
        )
    ])

    await update.callback_query.edit_message_text(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(buttons)
    )


async def show_room_details(update, room_id):
    with db() as conn:
        row = conn.execute(
            "SELECT creator_id, creator_nick, server_id, mode, amount, "
            "location, conditions, status FROM rooms WHERE id=?",
            (room_id,)
        ).fetchone()

    if not row:
        await update.callback_query.edit_message_text("Игра не найдена.")
        return

    creator_id, creator_nick, server_id, mode, amount, location, conditions, status = row

    mode_name = "Монетка" if mode == "coin" else "Дуэль 1 на 1"

    text = (
    f"🎮 ИГРА №{room_id}\n\n"
    f"Режим: {mode_name}\n"
    f"Сервер: {get_server_name(server_id)}\n"
    f"Создатель: {creator_nick}\n\n"
    f"💰 СТАВКА КАЖДОГО ИГРОКА: {format_money(amount)} виртуальных ₽\n"
    f"🏦 ОБЩИЙ БАНК (2 игрока): {format_money(bank)} виртуальных ₽\n"
    f"🛡 КОМИССИЯ ГАРАНТА (10%): {format_money(fee)} виртуальных ₽\n"
    f"🏆 ПОБЕДИТЕЛЬ ПОЛУЧИТ: {format_money(payout)} виртуальных ₽\n\n"
    f"📍 Место встречи: {location}\n"
    f"📝 Дополнительные условия: {conditions}\n\n"
    f"🛡 Гарант: {GUARANTOR}\n"
    f"Статус: {status}\n\n"
    "⚠️ Расчёт предварительный. Бот не принимает и не переводит игровую валюту; "
    "участники должны самостоятельно согласовать передачу валюты и комиссию гаранта."
)

    await update.callback_query.edit_message_text(
        text,
        reply_markup=room_keyboard(
            room_id, creator_id, update.effective_user.id
        )
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    flow = context.user_data.get("flow")

    if not flow:
        return

    if not await is_subscribed(user_id, context):
        context.user_data.clear()
        await show_subscription(update)
        return

    value = update.message.text.strip()

    if flow == "review_text":
        if len(value) < 5 or len(value) > 1000:
            await update.message.reply_text(
                "❌ Отзыв должен содержать от 5 до 1000 символов. Попробуй ещё раз."
            )
            return

        with db() as conn:
            player = conn.execute(
                "SELECT server_id, nickname FROM players "
                "WHERE user_id=? ORDER BY rowid DESC LIMIT 1",
                (user_id,)
            ).fetchone()

        if not player:
            context.user_data.pop("flow", None)
            context.user_data.pop("review_rating", None)
            await update.message.reply_text(
                "Сначала выбери сервер и укажи свой игровой ник."
            )
            return

        server_id, nickname = player
        rating = context.user_data.get("review_rating")

        if not rating:
            context.user_data.pop("flow", None)
            await update.message.reply_text(
                "Не удалось определить оценку. Начни оформление отзыва заново."
            )
            return

        with db() as conn:
            conn.execute(
                """
                INSERT INTO reviews (user_id, nickname, server_id, rating, review_text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, nickname, server_id, rating, value)
            )

        context.user_data.pop("flow", None)
        context.user_data.pop("review_rating", None)

        await update.message.reply_text(
            "✅ Твой отзыв опубликован!\n\n"
            f"👤 Ник: {nickname}\n"
            f"🏙 Сервер: {get_server_name(server_id)}\n"
            f"⭐ Оценка: {rating}/5\n\n"
            "Спасибо за отзыв!"
        )
        return

    


    if flow == "search_server":
        if value.isdigit():
            server_id = int(value)
            if 1 <= server_id <= len(SERVERS):
                context.user_data.clear()
                await update.message.reply_text(
                    f"✅ Найден сервер №{server_id} — "
                    f"{get_server_name(server_id)}",
                    reply_markup=search_results_keyboard([server_id])
                )
            else:
                await update.message.reply_text(
                    f"Сервера с номером {server_id} нет в списке. "
                    f"Введи номер от 1 до {len(SERVERS)}."
                )
            return

        results = [
            i + 1 for i, name in enumerate(SERVERS)
            if value.casefold() in name.casefold()
        ]

        if not results:
            await update.message.reply_text(
                "❌ Ничего не найдено. Попробуй другое название."
            )
            return

        context.user_data.clear()
        await update.message.reply_text(
            f"🔎 Найдено серверов: {len(results)}",
            reply_markup=search_results_keyboard(results[:20])
        )
        return

    if flow == "nickname":
        if len(value) < 3 or len(value) > 24:
            await update.message.reply_text(
                "Ник должен содержать от 3 до 24 символов. Попробуй ещё раз."
            )
            return

        server_id = context.user_data["server_id"]
        save_nickname(user_id, server_id, value)
        context.user_data.pop("flow", None)

        await update.message.reply_text(
            f"✅ Ник сохранён: {value}\n"
            f"🏙 Сервер: {get_server_name(server_id)}"
        )

        await update.message.reply_text(
            f"🏙 СЕРВЕР: {get_server_name(server_id)}\n\n"
            f"🛡 ГАРАНТ\n{GUARANTOR}\n\n"
            "Выбери игровой режим:",
            reply_markup=server_menu(server_id)
        )
        return

    if flow == "amount":
        if not re.fullmatch(r"\d{1,15}", value):
            await update.message.reply_text(
                "Введи сумму только цифрами, например 100000."
            )
            return

        context.user_data["amount"] = value
        context.user_data["flow"] = "conditions"

        await update.message.reply_text(
            "📝 Напиши дополнительные условия игры.\n\n"
            "Если условий нет, напиши: Нет"
        )
        return

    if flow == "conditions":
        if len(value) > 500:
            await update.message.reply_text(
                "Слишком длинный текст. Максимум 500 символов."
            )
            return

        server_id = context.user_data["server_id"]
        mode = context.user_data["mode"]
        amount = context.user_data["amount"]
        location = context.user_data["location"]
        conditions = value if value.lower() != "нет" else "Не указаны"
        nickname = get_nickname(user_id, server_id)

        with db() as conn:
            cursor = conn.execute(
                "INSERT INTO rooms "
                "(creator_id, creator_nick, server_id, mode, amount, location, conditions) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    user_id, nickname, server_id, mode,
                    amount, location, conditions
                )
            )
            room_id = cursor.lastrowid

        context.user_data.clear()

        bank, fee, payout = prize_calculation(amount)

        await update.message.reply_text(
    f"✅ ИГРА №{room_id} СОЗДАНА!\n\n"
    f"🏙 Сервер: {get_server_name(server_id)}\n"
    f"🎮 Режим: {'Монетка' if mode == 'coin' else 'Дуэль 1 на 1'}\n"
    f"👤 Создатель: {nickname}\n"
    f"📍 Место: {location}\n"
    f"📝 Условия: {conditions}\n\n"
    "💰 ФИНАНСОВЫЙ РАСЧЁТ\n"
    f"Ставка каждого игрока: {format_money(amount)} виртуальных ₽\n"
    f"🏦 Общий банк: {format_money(bank)} виртуальных ₽\n"
    f"🛡 Комиссия гаранта (10%): {format_money(fee)} виртуальных ₽\n"
    f"🏆 Победитель получит: {format_money(payout)} виртуальных ₽\n\n"
    f"🛡 Гарант: {GUARANTOR}\n\n"
    "Другие игроки могут найти игру в разделе «Играть».\n"
    "⚠️ Расчёт предварительный: бот не принимает и не переводит игровую валюту."
)


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в Railway Variables")

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text)
    )

    logger.info("BLACK RUSSIA ARENA запущен")
    app.run_polling()


if __name__ == "__main__":
    main()
