
import os
import logging
import re
import asyncio

from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from database import init_db, connect
from security import hash_secret, verify_secret, check_attempt

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN", "").strip()
BOOT_LOGIN = os.getenv("ADMIN_BOOTSTRAP_LOGIN", "FastKassa_Admin").strip()
BOOT_PASSWORD = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "").strip()
BOOT_PIN = os.getenv("ADMIN_BOOTSTRAP_PIN", "").strip()
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0") or 0)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
log = logging.getLogger("FastKassa")

sessions = {}
langs = {}
active_admin_uid = None
support_chats = {}


RU = {
    "start": "Добро пожаловать в FastKassa. Выберите вход:",
    "admin": "🔐 Администратор",
    "business": "🏪 Войти в бизнес",
    "lang": "🌐 Язык / Тіл",
    "login": "Введите логин:",
    "password": "Введите пароль:",
    "pin": "Введите PIN (только цифры):",
    "bad": "Неверные данные.",
    "locked": "5 ошибок. Попробуйте через 15 минут.",
    "adminmenu": "🛡 FastKassa Admin",
    "create": "➕ Создать бизнес",
    "list": "📋 База бизнесов",
    "logout": "🚪 Выйти",
    "newlogin": "Придумайте новый логин администратора:",
    "newpass": "Придумайте новый пароль (минимум 8 символов):",
    "newpin": "Придумайте новый PIN (минимум 4 цифры):",
    "businessmenu": "🏪 Меню FastKassa",
    "blocked": "Этот бизнес заблокирован.",
    "add": "➕ Добавить товар",
    "find": "🔎 Найти товар",
    "all": "📚 Все товары",
    "sales": "🧾 Продать товар",
    "inventory": "📋 Инвентаризация",
    "returns": "↩️ Возвраты",
    "support": "🎧 Техподдержка",
    "suggest": "💡 Предложить улучшение",
    "cancel": "❌ Отмена",
    "askarticle": "Введите артикул:",
    "askname": "Введите название товара:",
    "askcolor": "Введите цвет или '-' :",
    "askprice": "Введите цену за единицу (число):",
    "asksizes": "Введите размеры и остатки, например: 35(2), 36(4), 37(5)",
    "saved": "Товар сохранён.",
    "notfound": "Товар не найден.",
    "choose": "Выберите действие:",
    "askqty": "Введите количество:",
    "asksize": "Введите размер:",
    "sold": "Продажа записана. Остаток обновлён.",
    "badnum": "Введите корректное число.",
    "low": "Недостаточно товара на складе.",
    "supportmsg": "Опишите проблему одним сообщением.",
    "suggestmsg": "Напишите предложение одним сообщением.",
    "sent": "Отправлено в FastKassa Support.",
    "noadmin": "Поддержка временно недоступна.",
    "invstart": "Инвентаризация: введите артикул товара.",
    "invqty": "Введите фактическое количество для размера ",
    "invdone": "Остаток заменён фактическим количеством.",
    "retarticle": "Введите артикул возвращаемого товара:",
    "retsize": "Введите размер возврата:",
    "retqty": "Введите количество возврата:",
    "retdone": "Возврат записан, остаток увеличен.",
    "noitems": "Товаров пока нет.",
    "adminreply": "Ответьте командой: Ответить ID обращения."
}

KK = {
    "start": "FastKassa жүйесіне қош келдіңіз. Кіру түрін таңдаңыз:",
    "admin": "🔐 Әкімші",
    "business": "🏪 Бизнеске кіру",
    "lang": "🌐 Язык / Тіл",
    "login": "Логинді енгізіңіз:",
    "password": "Құпиясөзді енгізіңіз:",
    "pin": "PIN-кодты енгізіңіз:",
    "bad": "Деректер қате.",
    "locked": "5 қате әрекет. 15 минуттан кейін қайталаңыз.",
    "adminmenu": "🛡 FastKassa әкімші панелі",
    "create": "➕ Бизнес құру",
    "list": "📋 Бизнес тізімі",
    "logout": "🚪 Шығу",
    "newlogin": "Жаңа әкімші логинін енгізіңіз:",
    "newpass": "Жаңа құпиясөз (кемінде 8 таңба):",
    "newpin": "Жаңа PIN (кемінде 4 сан):",
    "businessmenu": "🏪 FastKassa бизнес мәзірі",
    "blocked": "Бұл бизнес бұғатталған.",
    "add": "➕ Тауар қосу",
    "find": "🔎 Тауар іздеу",
    "all": "📚 Барлық тауарлар",
    "sales": "🧾 Сату",
    "inventory": "📋 Түгендеу",
    "returns": "↩️ Қайтару",
    "support": "🎧 Қолдау қызметі",
    "suggest": "💡 Ұсыныс жіберу",
    "cancel": "❌ Болдырмау",
    "askarticle": "Артикулды енгізіңіз:",
    "askname": "Тауар атауын енгізіңіз:",
    "askcolor": "Түсін енгізіңіз немесе '-' :",
    "askprice": "Бағасын енгізіңіз:",
    "asksizes": "Өлшемдер мен қалдықтарды енгізіңіз: 35(2), 36(4)",
    "saved": "Тауар сақталды.",
    "notfound": "Тауар табылмады.",
    "choose": "Әрекетті таңдаңыз:",
    "askqty": "Санын енгізіңіз:",
    "asksize": "Өлшемді енгізіңіз:",
    "sold": "Сату сақталды. Қалдық жаңартылды.",
    "badnum": "Дұрыс сан енгізіңіз.",
    "low": "Қоймада жеткілікті тауар жоқ.",
    "supportmsg": "Мәселені бір хабарламада сипаттаңыз.",
    "suggestmsg": "Ұсынысыңызды жазыңыз.",
    "sent": "FastKassa Support қызметіне жіберілді.",
    "noadmin": "Қолдау қызметі уақытша қолжетімсіз.",
    "invstart": "Тексерілетін тауар артикулын енгізіңіз.",
    "invqty": "Нақты санын енгізіңіз: ",
    "invdone": "Қалдық нақты санға ауыстырылды.",
    "retarticle": "Қайтарылатын тауар артикулын енгізіңіз:",
    "retsize": "Қайтару өлшемін енгізіңіз:",
    "retqty": "Қайтару санын енгізіңіз:",
    "retdone": "Қайтару сақталды, қалдық артты.",
    "noitems": "Әзірге тауар жоқ.",
    "adminreply": "Жауап беру: Ответить ID."
}


def tr(uid, key):
    language = langs.get(uid, "ru")
    return (KK if language == "kk" else RU)[key]


def kb(rows):
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def main_kb(uid):
    return kb([
        [tr(uid, "admin")],
        [tr(uid, "business")],
        [tr(uid, "lang")]
    ])


def admin_kb(uid):
    return kb([
        [tr(uid, "create")],
        [tr(uid, "list")],
        [tr(uid, "logout")]
    ])


def biz_kb(uid):
    return kb([
        [tr(uid, "add"), tr(uid, "find")],
        [tr(uid, "all"), tr(uid, "sales")],
        [tr(uid, "inventory"), tr(uid, "returns")],
        [tr(uid, "support"), tr(uid, "suggest")],
        [tr(uid, "lang"), tr(uid, "logout")]
    ])


def get_admin():
    with connect() as c:
        return c.execute(
            "SELECT * FROM admin WHERE id=1"
        ).fetchone()


def get_product(bid, article):
    with connect() as c:
        return c.execute(
            "SELECT * FROM products WHERE business_id=? AND article=?",
            (bid, article)
        ).fetchone()


def parse_sizes(value):
    result = {}

    for part in value.split(","):
        match = re.fullmatch(
            r"\s*([^(),]+?)\s*\(\s*(\d+)\s*\)\s*",
            part
        )

        if not match:
            raise ValueError()

        result[match.group(1).strip()] = int(match.group(2))

    if not result:
        raise ValueError()

    return result


async def start(update, context):
    uid = update.effective_user.id
    sessions.pop(uid, None)

    await update.message.reply_text(
        tr(uid, "start"),
        reply_markup=main_kb(uid)
    )


async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global active_admin_uid

    uid = update.effective_user.id
    msg = (update.message.text or "").strip()

    s = sessions.get(uid, {})
    mode = s.get("mode")
    bid = s.get("business_id")

    # Отмена
    if msg == "/cancel" or msg == tr(uid, "cancel"):
        sessions.pop(uid, None)

        await update.message.reply_text(
            tr(uid, "choose"),
            reply_markup=main_kb(uid)
        )
        return

    # Смена языка
    if msg == tr(uid, "lang"):
        langs[uid] = "kk" if langs.get(uid, "ru") == "ru" else "ru"

        ss = sessions.get(uid, {})

        if ss.get("mode") == "admin":
            keyboard = admin_kb(uid)
        elif ss.get("mode") == "business":
            keyboard = biz_kb(uid)
        else:
            keyboard = main_kb(uid)

        await update.message.reply_text(
            "Тіл ауыстырылды." if langs[uid] == "kk" else "Язык изменён.",
            reply_markup=keyboard
        )
        return

    # Выход
    if msg == tr(uid, "logout"):
        sessions.pop(uid, None)

        if active_admin_uid == uid:
            active_admin_uid = None

        await update.message.reply_text(
            tr(uid, "start"),
            reply_markup=main_kb(uid)
        )
        return

    # Выбор администратора
    if msg == tr(uid, "admin"):
        sessions[uid] = {"mode": "admin_login"}

        await update.message.reply_text(tr(uid, "login"))
        return

    # Выбор бизнеса
    if msg == tr(uid, "business"):
        sessions[uid] = {"mode": "biz_login"}

        await update.message.reply_text(tr(uid, "login"))
        return

    # Логин администратора
    if mode == "admin_login":
        s["login"] = msg
        s["mode"] = "admin_password"

        await update.message.reply_text(tr(uid, "password"))
        return

    # ПАРОЛЬ АДМИНИСТРАТОРА
    if mode == "admin_password":
        a = get_admin()

        # ИСПРАВЛЕНИЕ: сравниваем логин с логином из базы,
        # а введённый пароль проверяем отдельно.
        if (
            a
            and a["login"].strip() == s.get("login", "").strip()
            and verify_secret(msg, a["password_hash"])
        ):
            s["mode"] = "admin_pin"

            await update.message.reply_text(tr(uid, "pin"))
            return

        ok, left = check_attempt(uid, False)
        sessions.pop(uid, None)

        await update.message.reply_text(
            tr(uid, "locked") if left == 900 else tr(uid, "bad")
        )
        return

    # PIN администратора
    if mode == "admin_pin":
        a = get_admin()

        if a and msg.isdigit() and verify_secret(msg, a["pin_hash"]):
            check_attempt(uid, True)

            if a["must_change"]:
                s["mode"] = "change_login"

                await update.message.reply_text(tr(uid, "newlogin"))
                return

            s["mode"] = "admin"
            active_admin_uid = uid

            await update.message.reply_text(
                tr(uid, "adminmenu"),
                reply_markup=admin_kb(uid)
            )
            return

        ok, left = check_attempt(uid, False)
        sessions.pop(uid, None)

        await update.message.reply_text(
            tr(uid, "locked") if left == 900 else tr(uid, "bad")
        )
        return

    # Смена данных администратора
    if mode == "change_login":
        if not msg:
            await update.message.reply_text(tr(uid, "newlogin"))
            return

        s["newlogin"] = msg
        s["mode"] = "change_password"

        await update.message.reply_text(tr(uid, "newpass"))
        return

    if mode == "change_password":
        if len(msg) < 8:
            await update.message.reply_text(tr(uid, "newpass"))
            return

        s["newpass"] = msg
        s["mode"] = "change_pin"

        await update.message.reply_text(tr(uid, "newpin"))
        return

    if mode == "change_pin":
        if not msg.isdigit() or len(msg) < 4:
            await update.message.reply_text(tr(uid, "newpin"))
            return

        with connect() as c:
            c.execute(
                """
                UPDATE admin
                SET login=?, password_hash=?, pin_hash=?, must_change=0
                WHERE id=1
                """,
                (
                    s["newlogin"],
                    hash_secret(s["newpass"]),
                    hash_secret(msg)
                )
            )

        s["mode"] = "admin"
        active_admin_uid = uid

        await update.message.reply_text(
            tr(uid, "adminmenu"),
            reply_markup=admin_kb(uid)
        )
        return

    # Меню администратора
    if mode == "admin":

        if msg == tr(uid, "create"):
            s["mode"] = "biz_name"

            await update.message.reply_text("Название бизнеса:")
            return

        if msg == tr(uid, "list"):
            with connect() as c:
                rows = c.execute(
                    """
                    SELECT id, name, login, city, blocked
                    FROM businesses
                    ORDER BY id
                    """
                ).fetchall()

            lines = []

            for r in rows:
                status = "БЛОК" if r["blocked"] else "Активен"

                lines.append(
                    f'{r["id"]}. {r["name"]} | '
                    f'{r["city"] or "-"} | {status}'
                )

            await update.message.reply_text(
                "\n".join(lines) if lines else "Бизнесов пока нет."
            )
            return

        # Ответ на обращение
        if msg.lower().startswith("ответить "):
            try:
                sid = int(msg.split()[1])
            except (ValueError, IndexError):
                await update.message.reply_text("Формат: Ответить ID")
                return

            with connect() as c:
                row = c.execute(
                    "SELECT business_id, status FROM support WHERE id=?",
                    (sid,)
                ).fetchone()

            if not row or row["status"] == "closed":
                await update.message.reply_text(
                    "Обращение не найдено или закрыто."
                )
                return

            target = next(
                (
                    user_id
                    for user_id, session in sessions.items()
                    if session.get("mode") == "business"
                    and session.get("business_id") == row["business_id"]
                ),
                None
            )

            if not target:
                await update.message.reply_text(
                    "Бизнес сейчас не подключён к боту."
                )
                return

            support_chats[sid] = target
            s["reply_id"] = sid
            s["mode"] = "admin_reply"

            await update.message.reply_text(
                f"Отправляйте сообщения для обращения #{sid}. "
                f"Команда «Стоп {sid}» завершит диалог."
            )
            return

        if msg.lower().startswith("стоп "):
            try:
                sid = int(msg.split()[1])
            except (ValueError, IndexError):
                sid = 0

            support_chats.pop(sid, None)

            with connect() as c:
                c.execute(
                    "UPDATE support SET status='closed' WHERE id=?",
                    (sid,)
                )

            s.pop("reply_id", None)

            await update.message.reply_text(
                f"Обращение #{sid} закрыто.",
                reply_markup=admin_kb(uid)
            )
            return

        await update.message.reply_text(tr(uid, "adminreply"))
        return

    # Ответ администратора бизнесу
    if mode == "admin_reply":
        sid = s.get("reply_id")
        target = support_chats.get(sid)

        if msg.lower() == f"стоп {sid}":
            support_chats.pop(sid, None)

            with connect() as c:
                c.execute(
                    "UPDATE support SET status='closed' WHERE id=?",
                    (sid,)
                )

            s["mode"] = "admin"
            s.pop("reply_id", None)

            await update.message.reply_text(
                "Диалог закрыт.",
                reply_markup=admin_kb(uid)
            )
            return

        if target:
            await context.bot.send_message(
                target,
                "🎧 FastKassa Support\n"
                "Вам ответила служба поддержки FastKassa!\n\n"
                + msg
            )

            with connect() as c:
                c.execute(
                    "UPDATE support SET status='working' WHERE id=?",
                    (sid,)
                )

            await update.message.reply_text("Ответ отправлен.")
        else:
            await update.message.reply_text("Диалог не активен.")

        return

    # Вход бизнеса
    if mode == "biz_login":
        s["login"] = msg
        s["mode"] = "biz_pin"

        await update.message.reply_text(tr(uid, "pin"))
        return

    if mode == "biz_pin":
        with connect() as c:
            row = c.execute(
                "SELECT * FROM businesses WHERE login=?",
                (s["login"],)
            ).fetchone()

        if (
            not row
            or not msg.isdigit()
            or not verify_secret(msg, row["pin_hash"])
        ):
            ok, left = check_attempt(uid, False)
            sessions.pop(uid, None)

            await update.message.reply_text(
                tr(uid, "locked") if left == 900 else tr(uid, "bad")
            )
            return

        if row["blocked"]:
            sessions.pop(uid, None)

            await update.message.reply_text(tr(uid, "blocked"))
            return

        check_attempt(uid, True)

        sessions[uid] = {
            "mode": "business",
            "business_id": row["id"],
            "business_name": row["name"]
        }

        await update.message.reply_text(
            tr(uid, "businessmenu"),
            reply_markup=biz_kb(uid)
        )
        return

    # Создание бизнеса
    if mode == "biz_name":
        s["name"] = msg
        s["mode"] = "biz_login_new"

        await update.message.reply_text("Логин бизнеса:")
        return

    if mode == "biz_login_new":
        s["bizlogin"] = msg
        s["mode"] = "biz_pin_new"

        await update.message.reply_text("PIN бизнеса (цифры):")
        return

    if mode == "biz_pin_new":
        if not msg.isdigit():
            await update.message.reply_text(
                "PIN должен содержать только цифры."
            )
            return

        s["bizpin"] = msg
        s["mode"] = "biz_phone"

        await update.message.reply_text("Телефон:")
        return

    if mode == "biz_phone":
        s["phone"] = msg
        s["mode"] = "biz_city"

        await update.message.reply_text("Город:")
        return

    if mode == "biz_city":
        try:
            with connect() as c:
                c.execute(
                    """
                    INSERT INTO businesses
                    (name, login, pin_hash, phone, city)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        s["name"],
                        s["bizlogin"],
                        hash_secret(s["bizpin"]),
                        s["phone"],
                        msg
                    )
                )

            await update.message.reply_text(
                "Бизнес создан.",
                reply_markup=admin_kb(uid)
            )

        except Exception:
            log.exception("Business creation error")

            await update.message.reply_text(
                "Не удалось создать бизнес. Возможно, логин занят."
            )

        s["mode"] = "admin"
        return

    # Меню бизнеса
    if mode == "business":
        bid = s["business_id"]

        active_sid = next(
            (k for k, v in support_chats.items() if v == uid),
            None
        )

        if active_sid is not None:
            if active_admin_uid:
                await context.bot.send_message(
                    active_admin_uid,
                    f"Сообщение бизнеса по обращению #{active_sid}:\n{msg}"
                )
            else:
                await update.message.reply_text(
                    "FastKassa Support пока не в сети."
                )
            return

        if msg == tr(uid, "add"):
            s["mode"] = "p_article"

            await update.message.reply_text(tr(uid, "askarticle"))
            return

        if msg == tr(uid, "find"):
            s["mode"] = "find_article"

            await update.message.reply_text(tr(uid, "askarticle"))
            return

        if msg == tr(uid, "all"):
            with connect() as c:
                rows = c.execute(
                    """
                    SELECT * FROM products
                    WHERE business_id=? AND archived=0
                    ORDER BY article
                    """,
                    (bid,)
                ).fetchall()

            if not rows:
                await update.message.reply_text(tr(uid, "noitems"))
                return

            lines = []

            with connect() as c:
                for p in rows:
                    sizes = c.execute(
                        "SELECT size, quantity FROM sizes WHERE product_id=?",
                        (p["id"],)
                    ).fetchall()

                    stock = ", ".join(
                        f'{x["size"]}: {x["quantity"]}'
                        for x in sizes
                    )

                    lines.append(
                        f'{p["article"]} — {p["name"]}; '
                        f'цена {p["price"]:g}; {stock}'
                    )

            await update.message.reply_text("\n".join(lines))
            return

        if msg == tr(uid, "sales"):
            s["mode"] = "sale_article"

            await update.message.reply_text(tr(uid, "askarticle"))
            return

        if msg == tr(uid, "inventory"):
            s["mode"] = "inv_article"

            await update.message.reply_text(tr(uid, "invstart"))
            return

        if msg == tr(uid, "returns"):
            s["mode"] = "ret_article"

            await update.message.reply_text(tr(uid, "retarticle"))
            return

        if msg == tr(uid, "support"):
            s["mode"] = "support_text"

            await update.message.reply_text(tr(uid, "supportmsg"))
            return

        if msg == tr(uid, "suggest"):
            s["mode"] = "suggest_text"

            await update.message.reply_text(tr(uid, "suggestmsg"))
            return

        await update.message.reply_text(
            tr(uid, "choose"),
            reply_markup=biz_kb(uid)
        )
        return

    # Добавление товара
    if mode == "p_article":
        s["article"] = msg
        s["mode"] = "p_name"

        await update.message.reply_text(tr(uid, "askname"))
        return

    if mode == "p_name":
        s["pname"] = msg
        s["mode"] = "p_color"

        await update.message.reply_text(tr(uid, "askcolor"))
        return

    if mode == "p_color":
        s["color"] = "" if msg == "-" else msg
        s["mode"] = "p_price"

        await update.message.reply_text(tr(uid, "askprice"))
        return

    if mode == "p_price":
        try:
            price = float(msg.replace(",", "."))

            if price < 0:
                raise ValueError()

            s["price"] = price

        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            return

        s["mode"] = "p_sizes"

        await update.message.reply_text(tr(uid, "asksizes"))
        return

    if mode == "p_sizes":
        try:
            sizes = parse_sizes(msg)
        except ValueError:
            await update.message.reply_text(
                "Формат: 35(2), 36(4), 37(5)"
            )
            return

        try:
            with connect() as c:
                cur = c.execute(
                    """
                    INSERT INTO products
                    (business_id, article, name, color, price, archived)
                    VALUES (?, ?, ?, ?, ?, 0)
                    RETURNING id
                    """,
                    (
                        bid,
                        s["article"],
                        s["pname"],
                        s["color"],
                        s["price"]
                    )
                )

                product_id = cur.fetchone()["id"]

                for size, quantity in sizes.items():
                    c.execute(
                        """
                        INSERT INTO sizes(product_id, size, quantity)
                        VALUES (?, ?, ?)
                        """,
                        (product_id, size, quantity)
                    )

            s["mode"] = "business"

            await update.message.reply_text(
                tr(uid, "saved"),
                reply_markup=biz_kb(uid)
            )

        except Exception:
            log.exception("Product creation error")

            s["mode"] = "business"

            await update.message.reply_text(
                "Артикул уже существует или произошла ошибка.",
                reply_markup=biz_kb(uid)
            )

        return

    # Поиск, продажа, инвентаризация, возврат
    if mode in (
        "find_article",
        "sale_article",
        "inv_article",
        "ret_article"
    ):
        p = get_product(bid, msg)

        if not p:
            s["mode"] = "business"

            await update.message.reply_text(
                tr(uid, "notfound"),
                reply_markup=biz_kb(uid)
            )
            return

        s["product_id"] = p["id"]
        s["article"] = msg

        with connect() as c:
            sizes = c.execute(
                """
                SELECT size, quantity FROM sizes
                WHERE product_id=? ORDER BY size
                """,
                (p["id"],)
            ).fetchall()

        desc = (
            f'{p["article"]} — {p["name"]}\n'
            f'Цена: {p["price"]:g}\n'
            + ", ".join(
                f'{x["size"]}: {x["quantity"]}'
                for x in sizes
            )
        )

        if mode == "find_article":
            s["mode"] = "business"

            await update.message.reply_text(
                desc,
                reply_markup=biz_kb(uid)
            )
            return

        if mode == "sale_article":
            s["mode"] = "sale_size"

            await update.message.reply_text(
                desc + "\n\n" + tr(uid, "asksize")
            )
            return

        if mode == "inv_article":
            s["inv_sizes"] = [x["size"] for x in sizes]
            s["inv_index"] = 0

            if not sizes:
                s["mode"] = "business"

                await update.message.reply_text("Нет размеров.")
                return

            s["mode"] = "inv_qty"

            await update.message.reply_text(
                tr(uid, "invqty") + sizes[0]["size"]
            )
            return

        if mode == "ret_article":
            s["mode"] = "ret_size"

            await update.message.reply_text(tr(uid, "retsize"))
            return

    # Выбор размера продажи
    if mode == "sale_size":
        with connect() as c:
            row = c.execute(
                """
                SELECT quantity FROM sizes
                WHERE product_id=? AND size=?
                """,
                (s["product_id"], msg)
            ).fetchone()

        if not row:
            await update.message.reply_text(tr(uid, "notfound"))
            return

        if row["quantity"] <= 0:
            await update.message.reply_text(tr(uid, "low"))
            return

        s["size"] = msg
        s["available"] = row["quantity"]
        s["mode"] = "sale_qty"

        await update.message.reply_text(
            f'{tr(uid, "askqty")} Доступно: {row["quantity"]}'
        )
        return

    # Количество продажи
    if mode == "sale_qty":
        try:
            q = int(msg)

            if q <= 0 or q > s["available"]:
                raise ValueError()

        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            return

        with connect() as c:
            p = c.execute(
                """
                SELECT price FROM products
                WHERE id=? AND business_id=?
                """,
                (s["product_id"], bid)
            ).fetchone()

            if not p:
                await update.message.reply_text(tr(uid, "notfound"))
                return

            c.execute(
                """
                UPDATE sizes SET quantity=quantity-?
                WHERE product_id=? AND size=?
                """,
                (q, s["product_id"], s["size"])
            )

            c.execute(
                """
                INSERT INTO sales
                (business_id, product_id, size, quantity, unit_price)
                VALUES (?, ?, ?, ?, ?)
                """,
                (bid, s["product_id"], s["size"], q, p["price"])
            )

            total = c.execute(
                """
                SELECT SUM(quantity) AS n FROM sizes
                WHERE product_id=?
                """,
                (s["product_id"],)
            ).fetchone()["n"] or 0

            if total == 0:
                c.execute(
                    "UPDATE products SET archived=1 WHERE id=?",
                    (s["product_id"],)
                )

        s["mode"] = "business"

        await update.message.reply_text(
            tr(uid, "sold"),
            reply_markup=biz_kb(uid)
        )
        return

    # Инвентаризация
    if mode == "inv_qty":
        try:
            q = int(msg)

            if q < 0:
                raise ValueError()

        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            return

        size = s["inv_sizes"][s["inv_index"]]

        with connect() as c:
            c.execute(
                """
                UPDATE sizes SET quantity=?
                WHERE product_id=? AND size=?
                """,
                (q, s["product_id"], size)
            )

        s["inv_index"] += 1

        if s["inv_index"] >= len(s["inv_sizes"]):
            with connect() as c:
                total = c.execute(
                    """
                    SELECT SUM(quantity) AS n FROM sizes
                    WHERE product_id=?
                    """,
                    (s["product_id"],)
                ).fetchone()["n"] or 0

                c.execute(
                    "UPDATE products SET archived=? WHERE id=?",
                    (1 if total == 0 else 0, s["product_id"])
                )

            s["mode"] = "business"

            await update.message.reply_text(
                tr(uid, "invdone"),
                reply_markup=biz_kb(uid)
            )
        else:
            await update.message.reply_text(
                tr(uid, "invqty") + s["inv_sizes"][s["inv_index"]]
            )

        return

    # Размер возврата
    if mode == "ret_size":
        with connect() as c:
            row = c.execute(
                """
                SELECT id FROM sizes
                WHERE product_id=? AND size=?
                """,
                (s["product_id"], msg)
            ).fetchone()

        if not row:
            await update.message.reply_text(tr(uid, "notfound"))
            return

        s["size"] = msg
        s["mode"] = "ret_qty"

        await update.message.reply_text(tr(uid, "retqty"))
        return

    # Количество возврата
    if mode == "ret_qty":
        try:
            q = int(msg)

            if q <= 0:
                raise ValueError()

        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            return

        with connect() as c:
            c.execute(
                """
                UPDATE sizes SET quantity=quantity+?
                WHERE product_id=? AND size=?
                """,
                (q, s["product_id"], s["size"])
            )

            c.execute(
                """
                INSERT INTO returns
                (business_id, product_id, size, quantity, reason)
                VALUES (?, ?, ?, ?, ?)
                """,
                (bid, s["product_id"], s["size"], q, "")
            )

            c.execute(
                "UPDATE products SET archived=0 WHERE id=?",
                (s["product_id"],)
            )

        s["mode"] = "business"

        await update.message.reply_text(
            tr(uid, "retdone"),
            reply_markup=biz_kb(uid)
        )
        return

    # Техподдержка и предложения
    if mode in ("support_text", "suggest_text"):
        kind = "support" if mode == "support_text" else "suggestion"

        with connect() as c:
            cur = c.execute(
                """
                INSERT INTO support
                (business_id, kind, message, status)
                VALUES (?, ?, ?, 'waiting')
                RETURNING id
                """,
                (bid, kind, msg)
            )

            sid = cur.fetchone()["id"]

        target = ADMIN_TELEGRAM_ID or active_admin_uid

        if target:
            await context.bot.send_message(
                target,
                f"📩 FastKassa {kind}\n"
                f"Обращение #{sid}\n"
                f"Бизнес: {s['business_name']} (ID {bid})\n\n"
                f"{msg}\n\n"
                f"Ответить: Ответить {sid}\n"
                f"Закрыть: Стоп {sid}"
            )

            await update.message.reply_text(
                tr(uid, "sent"),
                reply_markup=biz_kb(uid)
            )
        else:
            await update.message.reply_text(tr(uid, "noadmin"))

        s["mode"] = "business"
        return

    await update.message.reply_text(
        tr(uid, "choose"),
        reply_markup=main_kb(uid)
    )


async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Распознавание этикеток по фото пока не подключено. "
        "Введите артикул вручную через «Найти товар»."
    )


async def post_init(app):
    init_db()

    with connect() as c:
        row = c.execute(
            "SELECT * FROM admin WHERE id=1"
        ).fetchone()

        if not row:
            if (
                not BOOT_LOGIN
                or not BOOT_PASSWORD
                or not BOOT_PIN
                or BOOT_PASSWORD == "CHANGE_ME_NOW"
                or BOOT_PIN == "CHANGE_ME_NOW"
            ):
                raise RuntimeError(
                    "Заполни ADMIN_BOOTSTRAP_LOGIN, "
                    "ADMIN_BOOTSTRAP_PASSWORD и ADMIN_BOOTSTRAP_PIN"
                )

            c.execute(
                """
                INSERT INTO admin
                (id, login, password_hash, pin_hash, must_change)
                VALUES (1, ?, ?, ?, 1)
                """,
                (
                    BOOT_LOGIN,
                    hash_secret(BOOT_PASSWORD),
                    hash_secret(BOOT_PIN)
                )
            )

            log.info("ADMIN CHECK: administrator created")

        else:
            log.info(
                "ADMIN CHECK: administrator exists; must_change=%s",
                row["must_change"]
            )

    log.info("FastKassa initialized")


def main():
    if not TOKEN:
        raise RuntimeError("Заполни BOT_TOKEN в Environment")

    async def run_bot():
        app = (
            Application.builder()
            .token(TOKEN)
            .post_init(post_init)
            .build()
        )

        app.add_handler(CommandHandler("start", start))
        app.add_handler(MessageHandler(filters.PHOTO, photo))
        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, handle)
        )

        await app.initialize()
        await app.start()
        await app.updater.start_polling()

        log.info("FastKassa bot is running")

        try:
            await asyncio.Event().wait()
        finally:
            if app.updater.running:
                await app.updater.stop()

            await app.stop()
            await app.shutdown()

    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
