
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


def location_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📍 Бусаево — FH 5112", callback_data="location:0")],
        [InlineKeyboardButton("🏦 Центральный банк", callback_data="location:1")],
    ])
