     
импортировать re
import asyncio
импорт логирования
from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
из обновления импорта телеграммы, ReplyKeyboardMarkup
from telegram.ext import (
    Приложение,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    фильтры,
)

from database import init_db, connect
from security import hash_secret, verify_secret, check_attempt

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN", "").strip()

# ВПИШИ СВОИ ДАННЫЕ АДМИНИСТРАТОРА ПРЯМО ЗДЕСЬ.
# Не публикуйте этот файл в открытой репозитории GitHub.
ADMIN_LOGIN = "FastKassa_support"
ADMIN_PASSWORD = "1323"
ADMIN_PIN = "2313"

ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0") or 0)
TZ = ZoneInfo("Asia/Almaty")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("FastKassa")

sessions = {}
langs = {}
active_admin_uid = None
support_chats = {} # support_id -> business Telegram user id


RU = {
    "start": "Добро пожаловать в FastKassa. Выберите вход:",
    "admin": "🔐 Администратор",
    "business": "🏪 Войти в бизнес",
    "lang": "🌐 Язык / Тіл",
    "login": "Ввести login:",
    "password": "Введите пароль:",
    "pin": "Введите PIN (только цифры):",
    "bad": "Неверные данные."
    "locked": "5 ошибок. Повторите через 15 минут.",
    "adminmenu": "🛡 Админ FastKassa\nВыберите действие:",
    "create": "➕ Создать бизнес",
    "list": "📋 База бизнесов",
    "Выход": "🚪 Выйти",
    "newlogin": "Придумайте новый логин администратора:",
    "newpass": "Придумайте новый пароль (минимум 8 символов):",
    "newpin": "Придумайте новый PIN-код (минимум 4 цифры):",
    "businessmenu": "🏪 Меню FastKassa\nВыберите действие:",
    "blocked": "Этот бизнес заблокирован.",
    "add": "➕ Добавить товар",
    "find": "🔎 Найти товар",
    "all": "📚 Все товары",
    "sales": "🧾 Продать товар",
    "инвентаризация": "📋 Инвентаризация",
    "возвращает": "↩️ Возвраты",
    "support": "🎧 текподпозиция",
    "suggest": "💡 Предложить улучшение",
    "отмена": "❌ Отмена",
    "askarticle": "Ввести артикул:",
    "askname": "Введите название товара:",
    "askcolor": "Введите цвет или '-' :",
    "askprice": "Введите цену за единицу (число):",
    "asksizes": "Введите размеры и результаты, например: 35(2), 36(4), 37(5)",
    "saved": "Товар сохранён."
    "notfound": "Товар не найден.",
    "choose": "Выбрать действие:",
    "askqty": "Ввести количество:",
    "asksize": "Введите размер:",
    "sold": "Продажа обучения. Остаток обновлён.",
    "badnum": "Введите правильное число.",
    "low": "Недостаточно товара на складе.",
    "supportmsg": "Опишите проблему одним сообщением.",
    "suggestmsg": "Напишите предложение одному сообщению.",
    "sent": "Отправлено в службу поддержки FastKassa.",
    "noadmin": "Поддержка временно недоступна. попробуйте позже.",
    "invstart": "Инвентаризация: ввести артикул товара.",
    "invqty": "Введите фактическое количество для размера",
    "invdone": "Остаток заменён фактическим показателем.",
    "rearticle": "Введите статью возвращаемого товара:",
    "retsize": "Введите размер возврата:",
    "retqty": "Введите количество возврата:",
    "retdone": "Возврат изменения, остаток увеличен.",
    "noitems": "Товаров пока нет.",
    "adminreply": "Ответьте команде: Ответить ID обращения. Для завершения: Стоп ID",
    "supportnotice": "🎧 Служба поддержки FastKassa\nВам ответила служба поддержки FastKassa!\nВы можете продолжить диалог прямо здесь.",
}

KK = {
    "start": "FastKassa жүйесіне қош келдіңіз. Кіру түрін таңдаңыз:",
    "admin": "🔐 Әкімші",
    "business": "🏪 Бизнеске кіру",
    "lang": "🌐 Язык / Тіл",
    "login": "Логинді engізіңіз:",
    "password": "Құпиясөзді engізіңіз:",
    "pin": "PIN-коды engізіңіз:",
    "bad": "Деректер қате."
    "locked": "5 қате әрекет. 15 минутстан кейин қайталаңыз.",
    "adminmenu": "🛡 FastKassa әкімші панелі\нӘрекетті таңдаңыз:",
    "create": "➕ Бизнес құру",
    "list": "📋 Бизнес тізімі",
    "logout": "🚪 Шығу",
    "newlogin": "Жаңа әкімші логинін англізіңіз:",
    "newpass": "Жаңа құпиясөз (кемінде 8 таңба):",
    "newpin": "Жа PIN (на 4 сан):",
    "businessmenu": "🏪 FastKassa бизнес мәзірі\нӘрекетті таңдаңыз:",
    "blocked": "Бұл бизнес бұғатталған.",
    "add": "➕ Тауар қосу",
    "find": "🔎 Тауар іздеу",
    "all": "📚 Барлық тауарлар",
    "продажи": "🧾 Сату",
    "inventory": "📋 Түgendeu",
    "возвращает": "↩️ Қайтару",
    "support": "🎧 Қолдау қызметі",
    "suggest": "💡 Ұсыныс жіберу",
    "отмена": "❌ Болдырмау",
    "askarticle": "Артикулды engізіңіз:",
    "askname": "Тауар атауын ингізіңіз:",
    "askcolor": "Этот английский язык немесе '-' :",
    "askprice": "Бағасын engізіңіз:",
    "asksizes": "Өлшемдер мен қалдықтарды англізіңіз: 35(2), 36(4)",
    "saved": "Тауар сақталды."
    "notfound": "Тауар табылмады."
    "choose": "Әрекетті таңдаңыз:",
    "askqty": "Санын engізіңіз:",
    "asksize": "Өлшемді engізіңіз:",
    "продано": "Сату сақталды. Қалдық жаңартылды.",
    "badnum": "Дұрыс сан энгізіңіз.",
    "low": "Қоймада жеткілікти тауар жоқ.",
    "supportmsg": "Мәселені бір хабарламада сипаттаңыз.",
    "suggestmsg": "Ұсынысыңызды жазыңыз."
    "sent": "FastKassa Поддержка қызметіне жіберілді.",
    "noadmin": "Қолдау қызметі уақытша қолжетімсіз.",
    "invstart": "Тексериллетин тауар статьи на английском языке.",
    "invqty": "Нақты санын ангізіңіз: ",
    "invdone": "Қалдық нақты санға ауыстырылды.",
    "rearticle": "Қайтарылатын тауар статьилын англізіңіз:",
    "retsize": "Қайтару өлшемін ангізіңіз:",
    "retqty": "Қайтару санын англізіңіз:",
    "retdone": "Қайтару сақталды, қалдық артты.",
    "noitems": "Әзірге тауар жоқ.",
    "adminreply": "Жауап беру: Ответить ID. Аяқтау: Стоп ID",
    "supportnotice": "🎧 Поддержка FastKassa\nСізге FastKassa қолдау қызметі жауап берді!\nОсы жерде диалоги жалғастыра аласыз.",
}


def tr(uid, key):
    language = langs.get(uid, "ru")
    return (KK if language == "kk" else RU)[key]


def kb(rows):
    return ReplyKeyboardMarkup(
        строк,
        resize_keyboard=True,
        is_persistent=True,
        one_time_keyboard=False,
    )


def main_kb(uid):
    return kb([[tr(uid, "admin")], [tr(uid, "business")], [tr(uid, "lang")]])


def admin_kb(uid):
    return kb([
        [tr(uid, "create")],
        [tr(uid, "list")],
        [tr(uid, "logout")],
    ])


def biz_kb(uid):
    return kb([
        [tr(uid, "add"), tr(uid, "find")],
        [tr(uid, "all"), tr(uid, "sales")],
        [tr(uid, "inventory"), tr(uid, "returns")],
        [tr(uid, "support"), tr(uid, "suggest")],
        [tr(uid, "lang"), tr(uid, "logout")],
    ])


def get_admin():
    with connect() as conn:
        return conn.execute("SELECT * FROM admin WHERE id=1").fetchone()


def get_product(business_id, article):
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM products WHERE business_id=? AND article=?",
            (business_id, article),
        ).fetchone()


def parse_sizes(value):
    result = {}
    for part in value.split(","):
        match = re.fullmatch(r"\s*([^(),]+?)\s*\(\s*(\d+)\s*\)\s*", part)
        Если не найдено совпадение:
            поднять ValueError("Неверный формат")
        размер = match.group(1).strip()
        если размер полученного результата:
            raise ValueError("Размер повторяется")
        result[size] = int(match.group(2))
    Если результат не найден:
        raise ValueError("Нет размер")
    вернуть результат


async def show_admin_menu(update, uid, text=None):
    await update.message.reply_text(
        текст или tr(uid, "adminmenu"),
        reply_markup=admin_kb(uid),
    )


async def show_business_menu(update, uid, text=None):
    await update.message.reply_text(
        текст или tr(uid, "businessmenu"),
        reply_markup=biz_kb(uid),
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    sessions.pop(uid, None)
    await update.message.reply_text(tr(uid, "start"), reply_markup=main_kb(uid))


async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global active_admin_uid

    uid = update.effective_user.id
    msg = (update.message.text or "").strip()
    session = sessions.get(uid)
    если сессия равна None:
        session = {}
        sessions[uid] = сессия

    mode = session.get("mode")
    business_id = session.get("business_id")

    # Глобальная отмена
    if msg in ("/cancel", tr(uid, "cancel")):
        sessions.pop(uid, None)
        await update.message.reply_text(
            tr(uid, "start"),
            reply_markup=main_kb(uid),
        )
        возврат

    # Переключение языка
    if msg == tr(uid, "lang"):
        langs[uid] = "kk" if langs.get(uid, "ru") == "ru" else "ru"
        current_mode = sessions.get(uid, {}).get("mode")
        если current_mode == "admin":
            keyboard = admin_kb(uid)
            текст = tr(uid, "adminmenu")
        elif current_mode == "business":
            keyboard = biz_kb(uid)
            текст = tr(uid, "businessmenu")
        иначе:
            keyboard = main_kb(uid)
            текст = tr(uid, "start")
        await update.message.reply_text(
            «Тил ауыстырылды». if langs[uid] == "kk" else "Язык изменён.",
            reply_markup=keyboard,
        )
        await update.message.reply_text(text, reply_markup=keyboard)
        возврат

    # Выход
    if msg == tr(uid, "logout"):
        sessions.pop(uid, None)
        если active_admin_uid == uid:
            active_admin_uid = None
        await update.message.reply_text(tr(uid, "start"), reply_markup=main_kb(uid))
        возврат

    # Меню ввода
    if msg == tr(uid, "admin"):
        sessions[uid] = {"mode": "admin_login"}
        await update.message.reply_text(tr(uid, "login"), reply_markup=ReplyKeyboardMarkup([["/cancel"]], resize_keyboard=True))
        возврат

    if msg == tr(uid, "business"):
        sessions[uid] = {"mode": "biz_login"}
        await update.message.reply_text(tr(uid, "login"), reply_markup=ReplyKeyboardMarkup([["/cancel"]], resize_keyboard=True))
        возврат

    # Аутентификация администратора
    если mode == "admin_login":
        session["login"] = msg
        session["mode"] = "admin_password"
        await update.message.reply_text(tr(uid, "password"))
        возврат

    если mode == "admin_password":
        admin = get_admin()
        entered_login = session.get("login", "").strip().casefold()
        stored_login = str(admin["login"]).strip().casefold() if admin else ""

        # Корректная проверка: логин сравнивается с логином для базы данных; пароль проверяется отдельно.
        if admin and entered_login == stored_login and verify_secret(msg, admin["password_hash"]):
            session["mode"] = "admin_pin"
            await update.message.reply_text(tr(uid, "pin"))
            возврат

        _, remaining = check_attempt(uid, False)
        sessions.pop(uid, None)
        await update.message.reply_text(
            tr(uid, "locked") if remaining == 900 else tr(uid, "bad"),
            reply_markup=main_kb(uid),
        )
        возврат

    если mode == "admin_pin":
        admin = get_admin()
        Если admin и msg.isdigit() и verify_secret(msg, admin["pin_hash"]):
            check_attempt(uid, True)
            session.clear()
            session["mode"] = "admin"
            active_admin_uid = uid
            await show_admin_menu(update, uid)
            возврат

        _, remaining = check_attempt(uid, False)
        sessions.pop(uid, None)
        await update.message.reply_text(
            tr(uid, "locked") if remaining == 900 else tr(uid, "bad"),
            reply_markup=main_kb(uid),
        )
        возврат

    # Изменение учетных данных при первом входе в систему
    если mode == "change_login":
        если len(msg) < 3:
            await update.message.reply_text("Вход должен содержать минимум 3 символа.")
            возврат
        session["newlogin"] = msg
        session["mode"] = "change_password"
        await update.message.reply_text(tr(uid, "newpass"))
        возврат

    если mode == "change_password":
        если len(msg) < 8:
            await update.message.reply_text(tr(uid, "newpass"))
            возврат
        session["newpass"] = msg
        session["mode"] = "change_pin"
        await update.message.reply_text(tr(uid, "newpin"))
        возврат

    если mode == "change_pin":
        если msg.isdigit() не равно len(msg) < 4:
            await update.message.reply_text(tr(uid, "newpin"))
            возврат
        with connect() as conn:
            conn.execute(
                """
                ОБНОВИТЬ администратор
                SET login=?, password_hash=?, pin_hash=?, must_change=0
                ГДЕ id=1
                """,
                (
                    session["newlogin"],
                    hash_secret(session["newpass"]),
                    hash_secret(msg),
                ),
            )
        session.clear()
        session["mode"] = "admin"
        active_admin_uid = uid
        await show_admin_menu(update, uid, "Данные администратора обновлены.\n" + tr(uid, "adminmenu"))
        возврат

    # Панель администратора
    если режим == "admin":
        if msg == tr(uid, "create"):
            session["mode"] = "biz_name"
            await update.message.reply_text("Название бизнеса:")
            возврат

        if msg == tr(uid, "list"):
            with connect() as conn:
                rows = conn.execute(
                    "SELECT id, name, login, city, blocked FROM businesses ORDER BY id"
                ).fetchall()

            если не строк:
                await update.message.reply_text("Бизнесов пока нет.", Answer_markup=admin_kb(uid))
                возврат

            lines = []
            ids = []
            для строки в строках:
                ids.append(row["id"])
                status = "ЗАБЛОКИРОВАНО" if row["blocked"] else "Активен"
                lines.append(
                    f'{row["id"]}. {row["name"]} | {row["city"] or "-"} | {status}'
                )

            session["business_ids"] = ids
            session["mode"] = "admin_select"
            await update.message.reply_text(
                "\n".join(lines) + "\n\nОтправить ID бизнеса для управления."
            )
            возврат

        Если msg.lower().startswith("ответить"):
            попробуйте:
                support_id = int(msg.split()[1])
            except (ValueError, IndexError):
                await update.message.reply_text("Формат: ID ответа")
                возврат

            with connect() as conn:
                row = conn.execute(
                    "SELECT business_id, status FROM support WHERE id=?",
                    (support_id,),
                ).fetchone()

            if not row or row["status"] == "closed":
                await update.message.reply_text("Обращение не найдено или закрыто.")
                возврат

            target = next(
                (
                    user_id для user_id, user_session в sessions.items()
                    if user_session.get("mode") == "business"
                    и user_session.get("business_id") == row["business_id"]
                ),
                Нет,
            )
            если целевой объект равен None:
                await update.message.reply_text(
                    "Бизнес сейчас не подключен к боту. Попросите его открыть боту и напишите в поддержку."
                )
                возврат

            support_chats[support_id] = target
            session["reply_id"] = support_id
            session["mode"] = "admin_reply"
            await update.message.reply_text(
                f"Отправьте ответ на обращение #{support_id}. "
                f"Для завершения записи: Stop {support_id}"
            )
            возврат

        Если msg.lower().startswith("стоп"):
            попробуйте:
                support_id = int(msg.split()[1])
            except (ValueError, IndexError):
                support_id = 0
            support_chats.pop(support_id, None)
            with connect() as conn:
                conn.execute(
                    "UPDATE support SET status='closed' WHERE id=?",
                    (support_id,),
                )
            await show_admin_menu(update, uid, f"Обращение #{support_id} закрыто.")
            возврат

        await update.message.reply_text(tr(uid, "adminreply"), reply_markup=admin_kb(uid))
        возврат

    # Выберите компанию из списка администраторов
    если mode == "admin_select":
        попробуйте:
            selected_id = int(msg)
        except ValueError:
            await update.message.reply_text("Отредактировать числовой идентификатор из списка.")
            возврат
        if selected_id not in session.get("business_ids", []):
            await update.message.reply_text("Такого идентификатора нет в списке. Отправить идентификатор из списка.")
            возврат
        session["selected_business"] = selected_id
        session["mode"] = "admin_biz_action"
        await update.message.reply_text(
            "Управление бизнеса:\n"
            "1 — Заблокировать\n"
            "2 — Разблокировать\n"
            "3 — Удалить бизнес\n"
            "4 — Открытая информация о бизнесе"
            "5 — Назад"
        )
        возврат

    если mode == "admin_biz_action":
        selected_id = session.get("selected_business")
        если msg == "1":
            with connect() as conn:
                conn.execute("UPDATE businesses SET blocked=1 WHERE id=?", (selected_id,))
            await update.message.reply_text("Бизнес заблокирован.")
        elif msg == "2":
            with connect() as conn:
                conn.execute("UPDATE businesses SET blocked=0 WHERE id=?", (selected_id,))
            await update.message.reply_text("Бизнес разблокировался.")
        elif msg == "3":
            await update.message.reply_text(
                «Удаление бизнеса может удалить соответствующие данные».
                "Для защиты от случайного удаления напишите: УДАЛИТЬ " + str(selected_id)
            )
            session["mode"] = "admin_biz_delete_confirm"
            возврат
        elif msg == "4":
            with connect() as conn:
                business = conn.execute(
                    "SELECT id, name, login, phone, city, blocked FROM businesses WHERE id=?",
                    (selected_id,),
                ).fetchone()
                product_count = conn.execute(
                    "SELECT COUNT(*) AS n FROM products WHERE business_id=?",
                    (selected_id,),
                ).fetchone()["n"]
                sales_count = conn.execute(
                    "SELECT COUNT(*) AS n FROM sales WHERE business_id=?",
                    (selected_id,),
                ).fetchone()["n"]
            если бизнес:
                await update.message.reply_text(
                    f'🏪 {business["name"]}\nID: {business["id"]}\n'
                    f'Логин: {business["login"]}\nГород: {business["city"] или "-"}\n'
                    f'Телефон: {business["phone"] или "-"}\n'
                    f'Товаров: {product_count}\nПродаж: {sales_count}\n'
                    f'Статус: {"Заблокирован" if business["blocked"] else "Активен"}'
                )
            session["mode"] = "admin_biz_action"
            await update.message.reply_text("Выберите действие: 1, 2, 3, 4 или 5.")
            возврат
        elif msg == "5":
            session["mode"] = "admin"
            await show_admin_menu(update, uid)
            возврат
        иначе:
            await update.message.reply_text("Введите 1, 2, 3, 4 или 5.")
            возврат
        session["mode"] = "admin"
        await show_admin_menu(update, uid)
        возврат

    если mode == "admin_biz_delete_confirm":
        selected_id = session.get("selected_business")
        if msg == f"УДАЛИТЬ {selected_id}":
            with connect() as conn:
                conn.execute("DELETE FROM businesses WHERE id=?", (selected_id,))
            session["mode"] = "admin"
            await show_admin_menu(update, uid, "Бизнес удалён.")
        иначе:
            session["mode"] = "admin"
            await show_admin_menu(update, uid, "Удаление отменено.")
        возврат

    # Ответ службы поддержки администратора
    если mode == "admin_reply":
        support_id = session.get("reply_id")
        target = support_chats.get(support_id)

        if msg.lower() == f"стоп {support_id}":
            support_chats.pop(support_id, None)
            with connect() as conn:
                conn.execute(
                    "UPDATE support SET status='closed' WHERE id=?",
                    (support_id,),
                )
            session["mode"] = "admin"
            session.pop("reply_id", None)
            await show_admin_menu(update, uid, f"Диалог #{support_id} закрыт.")
            возврат

        если цель:
            await context.bot.send_message(
                цель,
                tr(target, "supportnotice") + "\n\n" + msg,
            )
            with connect() as conn:
                conn.execute(
                    "UPDATE support SET status='working' WHERE id=?",
                    (support_id,),
                )
            await update.message.reply_text("Отправлено.")
        иначе:
            await update.message.reply_text("Диалог не активен.")
        возврат

    # Вход для бизнеса
    если mode == "biz_login":
        session["login"] = msg
        session["mode"] = "biz_password"
        await update.message.reply_text("Введите пароль бизнеса:")
        возврат

    если mode == "biz_password":
        with connect() as conn:
            business = conn.execute(
                "SELECT * FROM businesses WHERE login=?",
                (session.get("login"),),
            ).fetchone()

        если не бизнес:
            check_attempt(uid, False)
            sessions.pop(uid, None)
            await update.message.reply_text(tr(uid, "bad"), reply_markup=main_kb(uid))
            возврат

        # Для старых предприятий без сохранения пароля, введенного при первом входе.
        if not business["password_hash"]:
            with connect() as conn:
                conn.execute(
                    "ОБНОВИТЬ данные о компаниях SET password_hash=? WHERE id=?",
                    (hash_secret(msg), business["id"]),
                )
        elif not verify_secret(msg, business["password_hash"]):
            _, remaining = check_attempt(uid, False)
            sessions.pop(uid, None)
            await update.message.reply_text(
                tr(uid, "locked") if remaining == 900 else tr(uid, "bad"),
                reply_markup=main_kb(uid),
            )
            возврат

        session["mode"] = "biz_pin"
        await update.message.reply_text(tr(uid, "pin"))
        возврат

    если mode == "biz_pin":
        with connect() as conn:
            business = conn.execute(
                "SELECT * FROM businesses WHERE login=?",
                (session.get("login"),),
            ).fetchone()

        если (
            не для бизнеса
            или нет msg.isdigit()
            или не проверять секретный ключ (msg, business["pin_hash"])
        ):
            _, remaining = check_attempt(uid, False)
            sessions.pop(uid, None)
            await update.message.reply_text(
                tr(uid, "locked") if remaining == 900 else tr(uid, "bad"),
                reply_markup=main_kb(uid),
            )
            возврат

        если business["blocked"]:
            sessions.pop(uid, None)
            await update.message.reply_text(tr(uid, "blocked"), reply_markup=main_kb(uid))
            возврат

        check_attempt(uid, True)
        sessions[uid] = {
            "режим": "бизнес",
            "business_id": business["id"],
            "business_name": business["name"],
        }
        await show_business_menu(update, uid)
        возврат

    # Создать бизнес
    если mode == "biz_name":
        session["name"] = msg
        session["mode"] = "biz_login_new"
        await update.message.reply_text("Логин бизнес:")
        возврат

    если mode == "biz_login_new":
        если len(msg) < 3:
            await update.message.reply_text("Вход должен содержать минимум 3 символа.")
            возврат
        session["bizlogin"] = msg
        session["mode"] = "biz_password_new"
        await update.message.reply_text("Придумайте пароль бизнеса (минимум 8 символов):")
        возврат

    если mode == "biz_password_new":
        если len(msg) < 8:
            await update.message.reply_text("Пароль должен сохранить минимум 8 символов. Попробуйте ещё раз:")
            возврат
        session["bizpassword"] = msg
        session["mode"] = "biz_pin_new"
        await update.message.reply_text("Придумайте PIN-код бизнеса (минимум 4 цифры):")
        возврат

    если mode == "biz_pin_new":
        если msg.isdigit() не равно len(msg) < 4:
            await update.message.reply_text("ПИН-код должен содержать минимум 4 цифры.")
            возврат
        попробуйте:
            with connect() as conn:
                conn.execute(
                    """
                    INSERT INTO businesses(name, login, password_hash, pin_hash, phone, city)
                    ЦЕННОСТИ(?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session["name"],
                        session["bizlogin"],
                        hash_secret(session["bizpassword"]),
                        hash_secret(msg),
                        "",
                        "",
                    ),
                )
            session.clear()
            session["mode"] = "admin"
            await show_admin_menu(update, uid, «Бизнес успешно создан!\nНазвание, логин, пароль и PIN-код сохранены.»)
        кроме исключения:
            log.exception("Создание бизнеса не удалось")
            session["mode"] = "admin"
            await show_admin_menu(
                обновление, uid,
                "Не удалось создать бизнес. Проверьте, не занят ли такой логин.",
            )
        возврат

    # Бизнес-меню
    если режим == "бизнес":
        business_id = session.get("business_id")

        active_support_id = next(
            (sid для sid, target в support_chats.items(), если target == uid),
            Нет,
        )
        если active_support_id не равен None:
            если active_admin_uid:
                await context.bot.send_message(
                    active_admin_uid,
                    f"Сообщение бизнеса по применению #{active_support_id}:\n{msg}",
                )
            иначе:
                await update.message.reply_text("Поддержка FastKassa пока не в сети.")
            возврат

        if msg == tr(uid, "add"):
            session["mode"] = "p_article"
            await update.message.reply_text(tr(uid, "askarticle"))
            возврат

        if msg == tr(uid, "find"):
            session["mode"] = "find_article"
            await update.message.reply_text(tr(uid, "askarticle"))
            возврат

        if msg == tr(uid, "all"):
            with connect() as conn:
                products = conn.execute(
                    """
                    ВЫБРАТЬ * ИЗ продуктов
                    ГДЕ business_id=? И archived=0
                    Сортировать по статье
                    """,
                    (business_id,),
                ).fetchall()

                если не товары:
                    await update.message.reply_text(tr(uid, "noitems"), reply_markup=biz_kb(uid))
                    возврат

                lines = []
                для товара в товарах:
                    sizes = conn.execute(
                        "SELECT size, quantity FROM sizes WHERE product_id=? ORDER BY size",
                        (product["id"],),
                    ).fetchall()
                    stock_text = ", ".join(
                        f'{row["size"]}: {row["quantity"]}' for row in sizes
                    )
                    lines.append(
                        f'{product["article"]} — {product["name"]}; '
                        f'цена {product["price"]:g}; {stock_text}'
                    )

            await update.message.reply_text("\n".join(lines), reply_markup=biz_kb(uid))
            возврат

        if msg == tr(uid, "sales"):
            session["mode"] = "sale_article"
            await update.message.reply_text(tr(uid, "askarticle"))
            возврат

        if msg == tr(uid, "inventory"):
            session["mode"] = "inv_article"
            await update.message.reply_text(tr(uid, "invstart"))
            возврат

        if msg == tr(uid, "returns"):
            session["mode"] = "ret_article"
            await update.message.reply_text(tr(uid, "retarticle"))
            возврат

        if msg == tr(uid, "support"):
            session["mode"] = "support_text"
            await update.message.reply_text(tr(uid, "supportmsg"))
            возврат

        if msg == tr(uid, "suggest"):
            session["mode"] = "suggest_text"
            await update.message.reply_text(tr(uid, "suggestmsg"))
            возврат

        await update.message.reply_text(tr(uid, "choose"), reply_markup=biz_kb(uid))
        возврат

    # Мастер добавления продукта
    если mode == "p_article":
        session["article"] = msg
        session["mode"] = "p_name"
        await update.message.reply_text(tr(uid, "askname"))
        возврат

    если mode == "p_name":
        session["pname"] = msg
        session["mode"] = "p_color"
        await update.message.reply_text(tr(uid, "askcolor"))
        возврат

    если mode == "p_color":
        session["color"] = "" if msg == "-" else msg
        session["mode"] = "p_price"
        await update.message.reply_text(tr(uid, "askprice"))
        возврат

    если режим == "p_price":
        попробуйте:
            цена = float(msg.replace(",", "."))
            если цена < 0:
                вызвать ValueError
            session["price"] = price
        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            возврат
        session["mode"] = "p_sizes"
        await update.message.reply_text(tr(uid, "asksizes"))
        возврат

    если mode == "p_sizes":
        попробуйте:
            sizes_map = parse_sizes(msg)
        except ValueError:
            await update.message.reply_text("Формат: 35(2), 36(4), 37(5)")
            возврат

        попробуйте:
            with connect() as conn:
                inserted = conn.execute(
                    """
                    ВСТАВИТЬ В продукты
                    (business_id, article, name, color, price, archived)
                    ЗНАЧЕНИЯ(?, ?, ?, ?, ?, 0)
                    ВОЗВРАЩАЕТ id
                    """,
                    (
                        business_id,
                        session["article"],
                        session["pname"],
                        session["color"],
                        session["price"],
                    ),
                ).fetchone()
                product_id = inserted["id"]

                для размера и количества в sizes_map.items():
                    conn.execute(
                        "INSERT INTO sizes(product_id, size, quantity) VALUES(?, ?, ?)",
                        (product_id, size, quantity),
                    )

            session["mode"] = "business"
            await show_business_menu(update, uid, tr(uid, "saved"))
        кроме исключения:
            log.exception("Создание продукта не удалось")
            session["mode"] = "business"
            await show_business_menu(
                обновление, uid,
                "Не удалось добавить товар. Проверьте, не занят ли этот артикул.",
            )
        возврат

    # Поиск / продажа / инвентаризация / возврат: шаг по поиску товара
    if mode in ("find_article", "sale_article", "inv_article", "ret_article"):
        продукт = get_product(business_id, msg)
        Если это не продукт:
            session["mode"] = "business"
            await show_business_menu(update, uid, tr(uid, "notfound"))
            возврат

        session["product_id"] = product["id"]
        session["article"] = msg

        with connect() as conn:
            size_rows = conn.execute(
                "SELECT size, quantity FROM sizes WHERE product_id=? ORDER BY size",
                (product["id"],),
            ).fetchall()

        описание = (
            f'{product["article"]} — {product["name"]}\n'
            f'Цена: {product["price"]:g}\n'
            + ", ".join(f'{row["size"]}: {row["quantity"]}' for row in size_rows)
        )

        если mode == "find_article":
            session["mode"] = "business"
            await update.message.reply_text(description, reply_markup=biz_kb(uid))
            возврат

        если mode == "sale_article":
            session["mode"] = "sale_size"
            await update.message.reply_text(description + "\n\n" + tr(uid, "asksize"))
            возврат

        если mode == "inv_article":
            if not size_rows:
                session["mode"] = "business"
                await show_business_menu(update, uid, "У товара нет размеров.")
                возврат
            session["inv_sizes"] = [row["size"] for row in size_rows]
            session["inv_index"] = 0
            session["mode"] = "inv_qty"
            await update.message.reply_text(tr(uid, "invqty") + str(size_rows[0]["size"]))
            возврат

        если mode == "ret_article":
            session["mode"] = "ret_size"
            await update.message.reply_text(tr(uid, "retsize"))
            возврат

    # Распродажа: размер
    если mode == "sale_size":
        with connect() as conn:
            row = conn.execute(
                "SELECT quantity FROM sizes WHERE product_id=? AND size=?",
                (session["product_id"], msg),
            ).fetchone()

        если не строка:
            await update.message.reply_text(tr(uid, "notfound"))
            возврат
        если row["quantity"] <= 0:
            await update.message.reply_text(tr(uid, "low"))
            возврат

        session["size"] = msg
        session["available"] = row["quantity"]
        session["mode"] = "sale_qty"
        await update.message.reply_text(
            f'{tr(uid, "askqty")} Доступно: {row["quantity"]}'
        )
        возврат

    # Распродажа: количество
    если mode == "sale_qty":
        попробуйте:
            quantity = int(msg)
            если количество <= 0 или количество > сессия["доступно"]:
                вызвать ValueError
        except ValueError:
            await update.message.reply_text(
                tr(uid, "low") if msg.isdigit() else tr(uid, "badnum")
            )
            возврат

        with connect() as conn:
            продукт = conn.execute(
                "SELECT price FROM products WHERE id=? AND business_id=?",
                (session["product_id"], business_id),
            ).fetchone()
            Если это не продукт:
                session["mode"] = "business"
                await show_business_menu(update, uid, tr(uid, "notfound"))
                возврат

            conn.execute(
                """
                ОБНОВИТЬ размеры УСТАНОВИТЬ количество=количество-?
                ГДЕ product_id=? И size=? И quantity>=?
                """,
                (quantity, session["product_id"], session["size"], quantity),
            )
            conn.execute(
                """
                INSERT INTO sales(business_id, product_id, size, quantity, unit_price)
                ЦЕННОСТИ(?, ?, ?, ?, ?)
                """,
                (
                    business_id,
                    session["product_id"],
                    session["size"],
                    количество,
                    продукт["цена"],
                ),
            )
            total = conn.execute(
                "SELECT SUM(quantity) AS n FROM sizes WHERE product_id=?",
                (session["product_id"],),
            ).fetchone()["n"] или 0
            если total == 0:
                conn.execute(
                    "UPDATE products SET archived=1 WHERE id=?",
                    (session["product_id"],),
                )

        session["mode"] = "business"
        await show_business_menu(update, uid, tr(uid, "sold"))
        возврат

    # Инвентарь
    если mode == "inv_qty":
        попробуйте:
            quantity = int(msg)
            если количество < 0:
                вызвать ValueError
        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            возврат

        размер = session["inv_sizes"][session["inv_index"]]
        with connect() as conn:
            conn.execute(
                "UPDATE sizes SET quantity=? WHERE product_id=? AND size=?",
                (quantity, session["product_id"], size),
            )

        session["inv_index"] += 1
        if session["inv_index"] >= len(session["inv_sizes"]):
            with connect() as conn:
                total = conn.execute(
                    "SELECT SUM(quantity) AS n FROM sizes WHERE product_id=?",
                    (session["product_id"],),
                ).fetchone()["n"] или 0
                conn.execute(
                    "ОБНОВИТЬ продукты SET archived=? WHERE id=?",
                    (1, если total == 0, иначе 0, session["product_id"]),
                )
            session["mode"] = "business"
            await show_business_menu(update, uid, tr(uid, "invdone"))
        иначе:
            next_size = session["inv_sizes"][session["inv_index"]]
            await update.message.reply_text(tr(uid, "invqty") + str(next_size))
        возврат

    # Возвращаемое значение: размер
    если mode == "ret_size":
        with connect() as conn:
            row = conn.execute(
                "SELECT id FROM sizes WHERE product_id=? AND size=?",
                (session["product_id"], msg),
            ).fetchone()
        если не строка:
            await update.message.reply_text(tr(uid, "notfound"))
            возврат
        session["size"] = msg
        session["mode"] = "ret_qty"
        await update.message.reply_text(tr(uid, "retqty"))
        возврат

    # Возвращаемое значение: количество
    если mode == "ret_qty":
        попробуйте:
            quantity = int(msg)
            если количество <= 0:
                вызвать ValueError
        except ValueError:
            await update.message.reply_text(tr(uid, "badnum"))
            возврат

        with connect() as conn:
            conn.execute(
                """
                ОБНОВИТЬ размеры УСТАНОВИТЬ количество = количество + ?
                ГДЕ product_id=? И size=?
                """,
                (quantity, session["product_id"], session["size"]),
            )
            conn.execute(
                """
                INSERT INTO returns(business_id, product_id, size, quantity, reason)
                ЦЕННОСТИ(?, ?, ?, ?, ?)
                """,
                (
                    business_id,
                    session["product_id"],
                    session["size"],
                    количество,
                    "",
                ),
            )
            conn.execute(
                "UPDATE products SET archived=0 WHERE id=?",
                (session["product_id"],),
            )

        session["mode"] = "business"
        await show_business_menu(update, uid, tr(uid, "retdone"))
        возврат

    # Поддержка / предложения
    if mode in ("support_text", "suggest_text"):
        kind = "support" if mode == "support_text" else "suggestion"
        with connect() as conn:
            inserted = conn.execute(
                """
                INSERT INTO support(business_id, kind, message, status)
                VALUES(?, ?, ?, 'waiting')
                ВОЗВРАЩАЕТ id
                """,
                (business_id, kind, msg),
            ).fetchone()
            support_id = inserted["id"]

        target = ADMIN_TELEGRAM_ID или active_admin_uid
        если цель:
            await context.bot.send_message(
                цель,
                f"📩 FastKassa {kind}\n"
                f"Обращение #{support_id}\n"
                f"Бизнес: {session['business_name']} (ID {business_id})\n\n"
                f"{msg}\n\n"
                f"Ответить: Ответить {support_id}\n"
                f"Закрыть: Стоп {support_id}",
            )
            session["mode"] = "business"
            await show_business_menu(update, uid, tr(uid, "sent"))
        иначе:
            session["mode"] = "business"
            await show_business_menu(update, uid, tr(uid, "noadmin"))
        возврат

    # Неизвестное состояние: восстановить с помощью правильной основной клавиатуры.
    sessions.pop(uid, None)
    await update.message.reply_text(
        tr(uid, "start"),
        reply_markup=main_kb(uid),
    )


async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        «Распознание этикеток по фото пока не подключено».
        «Введите артикул вручную через «Найти товар».»
    )


async def post_init(app: Application):
    init_db()

    если (
        не ADMIN_LOGIN
        или len(ADMIN_PASSWORD) < 8
        или нет ADMIN_PIN.isdigit()
        или len(ADMIN_PIN) < 4
        или ADMIN_PASSWORD == "CHANGE_THIS_ADMIN_PASSWORD"
        или ADMIN_PIN == "CHANGE_THIS_ADMIN_PIN"
    ):
        вызвать RuntimeError(
            «Открой bot.py и задай ADMIN_LOGIN, ADMIN_PASSWORD и ADMIN_PIN в начале файла».
        )

    with connect() as conn:
        # Добавляем колонку для существующей базы без удаления данных.
        columns = conn.execute("PRAGMA table_info(businesses)").fetchall()
        column_names = {row["name"] for row in columns}
        если "password_hash" не содержится в column_names:
            conn.execute("ALTER TABLE businesses ADD COLUMN password_hash TEXT")

        admin = conn.execute("SELECT * FROM admin WHERE id=1").fetchone()
        Если администратор:
            conn.execute(
                "UPDATE admin SET login=?, password_hash=?, pin_hash=?, must_change=0 WHERE id=1",
                (ADMIN_LOGIN, hash_secret(ADMIN_PASSWORD), hash_secret(ADMIN_PIN)),
            )
        иначе:
            conn.execute(
                """
                INSERT INTO admin(id, login, password_hash, pin_hash, must_change)
                ЗНАЧЕНИЯ (1, ?, ?, ?, 0)
                """,
                (ADMIN_LOGIN, hash_secret(ADMIN_PASSWORD), hash_secret(ADMIN_PIN)),
            )

    log.info("База данных FastKassa инициализирована; учетные данные администратора загружены из файла bot.py."


async def run_bot():
    приложение = (
        Application.builder()
        .token(TOKEN)
        .build()
    )

    await app.initialize()
    await post_init(app)

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", lambda update, context: start(update, context)))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))

    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    log.info("Бот FastKassa запущен.")

    попробуйте:
        await asyncio.Event().wait()
    наконец:
        если app.updater и app.updater.running:
            await app.updater.stop()
        если приложение запущено:
            await app.stop()
        await app.shutdown()


def main():
    если не TOKEN:
        поднять RuntimeError("Не задан BOT_TOKEN в среде рендеринга.")
    asyncio.run(run_bot())


если __name__ == "__main__":
    main()
async def error_handler(update, context):
    import logging
    logging.exception(
        "Ошибка при обработке Telegram update:",
        exc_info=context.error
    )
