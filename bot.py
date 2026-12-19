import os, logging, re
from datetime import datetime
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from database import init_db, connect
from security import hash_secret, verify_secret, check_attempt

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
BOOT_LOGIN = os.getenv("ADMIN_BOOTSTRAP_LOGIN", "FastKassa_Admin").strip()
BOOT_PASSWORD = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "").strip()
BOOT_PIN = os.getenv("ADMIN_BOOTSTRAP_PIN", "").strip()
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0") or 0)
TZ = ZoneInfo("Asia/Almaty")
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("FastKassa")

sessions, langs = {}, {}
active_admin_uid = None
support_chats = {}  # support_id -> business telegram id

RU = {
"start":"Добро пожаловать в FastKassa. Выберите вход:",
"admin":"🔐 Администратор","business":"🏪 Войти в бизнес","lang":"🌐 Язык / Тіл",
"login":"Введите логин:","password":"Введите пароль:","pin":"Введите PIN (только цифры):",
"bad":"Неверные данные.","locked":"5 ошибок. Попробуйте через 15 минут.",
"adminmenu":"🛡 FastKassa Admin","create":"➕ Создать бизнес","list":"📋 База бизнесов",
"logout":"🚪 Выйти","newlogin":"Придумайте новый логин администратора:",
"newpass":"Придумайте новый пароль (минимум 8 символов):","newpin":"Придумайте новый PIN (минимум 4 цифры):",
"businessmenu":"🏪 Меню FastKassa","blocked":"Этот бизнес заблокирован.",
"products":"📦 Товары","add":"➕ Добавить товар","find":"🔎 Найти товар","all":"📚 Все товары",
"sales":"🧾 Продать товар","inventory":"📋 Инвентаризация","returns":"↩️ Возвраты",
"support":"🎧 Техподдержка","suggest":"💡 Предложить улучшение","cancel":"❌ Отмена",
"askarticle":"Введите артикул:","askname":"Введите название товара:","askcolor":"Введите цвет или '-' :",
"askprice":"Введите цену за единицу (число):","asksizes":"Введите размеры и остатки, например: 35(2), 36(4), 37(5)",
"saved":"Товар сохранён.","notfound":"Товар не найден.","choose":"Выберите действие:",
"askqty":"Введите количество:","asksize":"Введите размер:","sold":"Продажа записана. Остаток обновлён.",
"stock":"Остатки:","badnum":"Введите корректное число.","low":"Недостаточно товара на складе.",
"supportmsg":"Опишите проблему одним сообщением. Оно будет отправлено в FastKassa Support.",
"suggestmsg":"Напишите предложение одним сообщением.",
"sent":"Отправлено в FastKassa Support.","noadmin":"Поддержка временно недоступна. Попробуйте позже.",
"invstart":"Инвентаризация: введите артикул товара, который проверяете.",
"invqty":"Введите фактическое количество для размера ","invdone":"Остаток заменён фактическим количеством.",
"retarticle":"Введите артикул возвращаемого товара:","retsize":"Введите размер возврата:",
"retqty":"Введите количество возврата:","retdone":"Возврат записан, остаток увеличен.",
"help":"Для входа используйте логин и PIN, выданные администратором.",
"noitems":"Товаров пока нет.","adminreply":"Ответьте командой: Ответить ID обращения. Для завершения: Стоп ID",
"supportnotice":"🎧 FastKassa Support\nВам ответила служба поддержки FastKassa!\nВы можете продолжить диалог прямо здесь."
}
KK = {
"start":"FastKassa жүйесіне қош келдіңіз. Кіру түрін таңдаңыз:",
"admin":"🔐 Әкімші","business":"🏪 Бизнеске кіру","lang":"🌐 Язык / Тіл",
"login":"Логинді енгізіңіз:","password":"Құпиясөзді енгізіңіз:","pin":"PIN-кодты енгізіңіз:",
"bad":"Деректер қате.","locked":"5 қате әрекет. 15 минуттан кейін қайталаңыз.",
"adminmenu":"🛡 FastKassa әкімші панелі","create":"➕ Бизнес құру","list":"📋 Бизнес тізімі",
"logout":"🚪 Шығу","newlogin":"Жаңа әкімші логинін енгізіңіз:","newpass":"Жаңа құпиясөз (кемінде 8 таңба):",
"newpin":"Жаңа PIN (кемінде 4 сан):","businessmenu":"🏪 FastKassa бизнес мәзірі",
"blocked":"Бұл бизнес бұғатталған.","products":"📦 Тауарлар","add":"➕ Тауар қосу",
"find":"🔎 Тауар іздеу","all":"📚 Барлық тауарлар","sales":"🧾 Сату",
"inventory":"📋 Түгендеу","returns":"↩️ Қайтару","support":"🎧 Қолдау қызметі",
"suggest":"💡 Ұсыныс жіберу","cancel":"❌ Болдырмау","askarticle":"Артикулды енгізіңіз:",
"askname":"Тауар атауын енгізіңіз:","askcolor":"Түсін енгізіңіз немесе '-' :",
"askprice":"Бағасын енгізіңіз:","asksizes":"Өлшемдер мен қалдықтарды енгізіңіз: 35(2), 36(4)",
"saved":"Тауар сақталды.","notfound":"Тауар табылмады.","choose":"Әрекетті таңдаңыз:",
"askqty":"Санын енгізіңіз:","asksize":"Өлшемді енгізіңіз:","sold":"Сату сақталды. Қалдық жаңартылды.",
"stock":"Қалдықтар:","badnum":"Дұрыс сан енгізіңіз.","low":"Қоймада жеткілікті тауар жоқ.",
"supportmsg":"Мәселені бір хабарламада сипаттаңыз.","suggestmsg":"Ұсынысыңызды жазыңыз.",
"sent":"FastKassa Support қызметіне жіберілді.","noadmin":"Қолдау қызметі уақытша қолжетімсіз.",
"invstart":"Тексерілетін тауар артикулын енгізіңіз.","invqty":"Нақты санын енгізіңіз: ",
"invdone":"Қалдық нақты санға ауыстырылды.","retarticle":"Қайтарылатын тауар артикулын енгізіңіз:",
"retsize":"Қайтару өлшемін енгізіңіз:","retqty":"Қайтару санын енгізіңіз:",
"retdone":"Қайтару сақталды, қалдық артты.","help":"Әкімші берген логин мен PIN арқылы кіріңіз.",
"noitems":"Әзірге тауар жоқ.","adminreply":"Жауап беру: Ответить ID. Аяқтау: Стоп ID",
"supportnotice":"🎧 FastKassa Support\nСізге FastKassa қолдау қызметі жауап берді!\nОсы жерде диалогты жалғастыра аласыз."
}
def tr(uid, key): return (KK if langs.get(uid,"ru")=="kk" else RU)[key]
def kb(rows): return ReplyKeyboardMarkup(rows, resize_keyboard=True)
def main_kb(uid): return kb([[tr(uid,"admin")],[tr(uid,"business")],[tr(uid,"lang")]])
def admin_kb(uid): return kb([[tr(uid,"create")],[tr(uid,"list")],[tr(uid,"logout")]])
def biz_kb(uid): return kb([[tr(uid,"add"),tr(uid,"find")],[tr(uid,"all"),tr(uid,"sales")],[tr(uid,"inventory"),tr(uid,"returns")],[tr(uid,"support"),tr(uid,"suggest")],[tr(uid,"lang"),tr(uid,"logout")]])
def get_admin():
    with connect() as c: return c.execute("SELECT * FROM admin WHERE id=1").fetchone()
def get_product(bid, article):
    with connect() as c: return c.execute("SELECT * FROM products WHERE business_id=? AND article=?",(bid,article)).fetchone()
def parse_sizes(s):
    out={}
    for part in s.split(","):
        m=re.fullmatch(r"\s*([^(),]+?)\s*\(\s*(\d+)\s*\)\s*",part)
        if not m: raise ValueError()
        out[m.group(1).strip()]=int(m.group(2))
    if not out: raise ValueError()
    return out

async def start(update, context):
    uid=update.effective_user.id
    sessions.pop(uid,None)
    await update.message.reply_text(tr(uid,"start"),reply_markup=main_kb(uid))

async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global active_admin_uid
    uid=update.effective_user.id
    msg=(update.message.text or "").strip()
    s=sessions.get(uid,{})
    mode=s.get("mode")
    if msg=="/cancel" or msg==tr(uid,"cancel"):
        sessions.pop(uid,None)
        await update.message.reply_text(tr(uid,"choose"),reply_markup=main_kb(uid)); return
    if msg=="🌐 Язык / Тіл" or msg==tr(uid,"lang"):
        langs[uid]="kk" if langs.get(uid,"ru")=="ru" else "ru"
        ss=sessions.get(uid,{})
        await update.message.reply_text("Тіл ауыстырылды." if langs[uid]=="kk" else "Язык изменён.",reply_markup=admin_kb(uid) if ss.get("mode")=="admin" else biz_kb(uid) if ss.get("mode")=="business" else main_kb(uid)); return
    if msg==tr(uid,"logout"):
        sessions.pop(uid,None)
        if active_admin_uid==uid: active_admin_uid=None
        await update.message.reply_text(tr(uid,"start"),reply_markup=main_kb(uid)); return
    if msg==tr(uid,"admin"):
        sessions[uid]={"mode":"admin_login"}; await update.message.reply_text(tr(uid,"login")); return
    if msg==tr(uid,"business"):
        sessions[uid]={"mode":"biz_login"}; await update.message.reply_text(tr(uid,"login")); return
    if mode=="admin_login":
        s["login"]=msg; s["mode"]="admin_password"; await update.message.reply_text(tr(uid,"password")); return
    if mode=="admin_password":
        a=get_admin()
        if a and msg==s.get("login") and verify_secret(update.message.text,a["password_hash"]):
            s["mode"]="admin_pin"; await update.message.reply_text(tr(uid,"pin")); return
        ok,left=check_attempt(uid,False); sessions.pop(uid,None)
        await update.message.reply_text(tr(uid,"locked") if left==900 else tr(uid,"bad")); return
    if mode=="admin_pin":
        a=get_admin()
        if a and msg.isdigit() and verify_secret(msg,a["pin_hash"]):
            check_attempt(uid,True)
            if a["must_change"]:
                s["mode"]="change_login"; await update.message.reply_text(tr(uid,"newlogin")); return
            s["mode"]="admin"; active_admin_uid=uid
            await update.message.reply_text(tr(uid,"adminmenu"),reply_markup=admin_kb(uid)); return
        ok,left=check_attempt(uid,False); sessions.pop(uid,None)
        await update.message.reply_text(tr(uid,"locked") if left==900 else tr(uid,"bad")); return
    if mode=="change_login":
        s["newlogin"]=msg; s["mode"]="change_password"; await update.message.reply_text(tr(uid,"newpass")); return
    if mode=="change_password":
        if len(msg)<8: await update.message.reply_text(tr(uid,"newpass")); return
        s["newpass"]=msg; s["mode"]="change_pin"; await update.message.reply_text(tr(uid,"newpin")); return
    if mode=="change_pin":
        if not msg.isdigit() or len(msg)<4: await update.message.reply_text(tr(uid,"newpin")); return
        with connect() as c: c.execute("UPDATE admin SET login=?,password_hash=?,pin_hash=?,must_change=0 WHERE id=1",(s["newlogin"],hash_secret(s["newpass"]),hash_secret(msg)))
        s["mode"]="admin"; active_admin_uid=uid
        await update.message.reply_text(tr(uid,"adminmenu"),reply_markup=admin_kb(uid)); return
    if mode=="admin":
        if msg==tr(uid,"create"):
            s["mode"]="biz_name"; await update.message.reply_text("Название бизнеса:"); return
        if msg==tr(uid,"list"):
            with connect() as c: rows=c.execute("SELECT id,name,login,city,blocked FROM businesses ORDER BY id").fetchall()
            await update.message.reply_text("\n".join([f'{r["id"]}. {r["name"]} | {r["city"] or "-"} | '+("БЛОК" if r["blocked"] else "Активен") for r in rows]) or "Бизнесов пока нет."); return
        if msg.lower().startswith("ответить "):
            try: sid=int(msg.split()[1])
            except: await update.message.reply_text("Формат: Ответить ID"); return
            with connect() as c: row=c.execute("SELECT business_id,status FROM support WHERE id=?",(sid,)).fetchone()
            if not row or row["status"]=="closed": await update.message.reply_text("Обращение не найдено или закрыто."); return
            with connect() as c: biz=c.execute("SELECT name FROM businesses WHERE id=?",(row["business_id"],)).fetchone()
            # Find latest known Telegram user for this business from current sessions.
            target=next((u for u,v in sessions.items() if v.get("mode")=="business" and v.get("business_id")==row["business_id"]),None)
            if not target: await update.message.reply_text("Бизнес сейчас не подключён к боту. Попросите его написать новое сообщение поддержки."); return
            support_chats[sid]=target; s["reply_id"]=sid; s["mode"]="admin_reply"
            await update.message.reply_text(f"Отправляйте сообщения для обращения #{sid}. Команда «Стоп {sid}» завершит диалог."); return
        if msg.lower().startswith("стоп "):
            try: sid=int(msg.split()[1])
            except: sid=0
            support_chats.pop(sid,None)
            with connect() as c: c.execute("UPDATE support SET status='closed' WHERE id=?",(sid,))
            s.pop("reply_id",None); await update.message.reply_text(f"Обращение #{sid} закрыто."); return
        await update.message.reply_text(tr(uid,"adminreply")); return
    if mode=="admin_select":
        if not msg.isdigit() or int(msg) not in s.get("business_ids",[]):
            await update.message.reply_text("Отправьте ID из списка."); return
        s["selected_business"]=int(msg); s["mode"]="admin_biz_action"
        await update.message.reply_text("1 — Заблокировать\\n2 — Разблокировать\\n3 — Удалить бизнес\\n4 — Назад"); return
    if mode=="admin_biz_action":
        bid=s["selected_business"]
        if msg=="1":
            with connect() as c: c.execute("UPDATE businesses SET blocked=1 WHERE id=?",(bid,))
            await update.message.reply_text("Бизнес заблокирован.")
        elif msg=="2":
            with connect() as c: c.execute("UPDATE businesses SET blocked=0 WHERE id=?",(bid,))
            await update.message.reply_text("Бизнес разблокирован.")
        elif msg=="3":
            with connect() as c: c.execute("DELETE FROM businesses WHERE id=?",(bid,))
            await update.message.reply_text("Бизнес и его данные удалены.")
        else:
            await update.message.reply_text("Возврат в админ-панель.",reply_markup=admin_kb(uid))
        s["mode"]="admin"; return
    if mode=="admin_reply":
        sid=s.get("reply_id"); target=support_chats.get(sid)
        if msg.lower()==f"стоп {sid}":
            support_chats.pop(sid,None)
            with connect() as c: c.execute("UPDATE support SET status='closed' WHERE id=?",(sid,))
            s["mode"]="admin"; s.pop("reply_id",None); await update.message.reply_text("Диалог закрыт.",reply_markup=admin_kb(uid)); return
        if target:
            await context.bot.send_message(target, f"🎧 FastKassa Support\nВам ответила служба поддержки FastKassa!\n\n{msg}")
            with connect() as c: c.execute("UPDATE support SET status='working' WHERE id=?",(sid,))
            await update.message.reply_text("Ответ отправлен.")
        else: await update.message.reply_text("Диалог не активен.")
        return
    if mode=="biz_login":
        s["login"]=msg; s["mode"]="biz_pin"; await update.message.reply_text(tr(uid,"pin")); return
    if mode=="biz_pin":
        with connect() as c: row=c.execute("SELECT * FROM businesses WHERE login=?",(s["login"],)).fetchone()
        if not row or not msg.isdigit() or not verify_secret(msg,row["pin_hash"]):
            ok,left=check_attempt(uid,False); sessions.pop(uid,None)
            await update.message.reply_text(tr(uid,"locked") if left==900 else tr(uid,"bad")); return
        if row["blocked"]: sessions.pop(uid,None); await update.message.reply_text(tr(uid,"blocked")); return
        check_attempt(uid,True); sessions[uid]={"mode":"business","business_id":row["id"],"business_name":row["name"]}
        await update.message.reply_text(tr(uid,"businessmenu"),reply_markup=biz_kb(uid)); return
    if mode=="biz_name":
        s["name"]=msg; s["mode"]="biz_login_new"; await update.message.reply_text("Логин бизнеса:"); return
    if mode=="biz_login_new":
        s["bizlogin"]=msg; s["mode"]="biz_pin_new"; await update.message.reply_text("PIN бизнеса (цифры):"); return
    if mode=="biz_pin_new":
        if not msg.isdigit(): await update.message.reply_text("PIN должен содержать только цифры."); return
        s["bizpin"]=msg; s["mode"]="biz_phone"; await update.message.reply_text("Телефон:"); return
    if mode=="biz_phone":
        s["phone"]=msg; s["mode"]="biz_city"; await update.message.reply_text("Город:"); return
    if mode=="biz_city":
        try:
            with connect() as c: c.execute("INSERT INTO businesses(name,login,pin_hash,phone,city) VALUES(?,?,?,?,?)",(s["name"],s["bizlogin"],hash_secret(s["bizpin"]),s["phone"],msg))
            await update.message.reply_text("Бизнес создан.",reply_markup=admin_kb(uid))
        except Exception: await update.message.reply_text("Не удалось создать бизнес: возможно, логин занят.")
        s["mode"]="admin"; return
    if mode=="business":
        bid=s["business_id"]
        active_sid=next((k for k,v in support_chats.items() if v==uid),None)
        if active_sid is not None:
            if active_admin_uid:
                await context.bot.send_message(active_admin_uid,f"Сообщение бизнеса по обращению #{active_sid}:\\n{msg}")
            else:
                await update.message.reply_text("FastKassa Support пока не в сети.")
            return
        if msg==tr(uid,"add"):
            s["mode"]="p_article"; await update.message.reply_text(tr(uid,"askarticle")); return
        if msg==tr(uid,"find"):
            s["mode"]="find_article"; await update.message.reply_text(tr(uid,"askarticle")); return
        if msg==tr(uid,"all"):
            with connect() as c: rows=c.execute("SELECT * FROM products WHERE business_id=? AND archived=0 ORDER BY article",(bid,)).fetchall()
            if not rows: await update.message.reply_text(tr(uid,"noitems")); return
            lines=[]
            with connect() as c:
                for p in rows:
                    sizes=c.execute("SELECT size,quantity FROM sizes WHERE product_id=?",(p["id"],)).fetchall()
                    lines.append(f'{p["article"]} — {p["name"]}; цена {p["price"]:g}; '+", ".join(f'{x["size"]}: {x["quantity"]}' for x in sizes))
            await update.message.reply_text("\n".join(lines)); return
        if msg==tr(uid,"sales"):
            s["mode"]="sale_article"; await update.message.reply_text(tr(uid,"askarticle")); return
        if msg==tr(uid,"inventory"):
            s["mode"]="inv_article"; await update.message.reply_text(tr(uid,"invstart")); return
        if msg==tr(uid,"returns"):
            s["mode"]="ret_article"; await update.message.reply_text(tr(uid,"retarticle")); return
        if msg==tr(uid,"support"):
            s["mode"]="support_text"; await update.message.reply_text(tr(uid,"supportmsg")); return
        if msg==tr(uid,"suggest"):
            s["mode"]="suggest_text"; await update.message.reply_text(tr(uid,"suggestmsg")); return
        await update.message.reply_text(tr(uid,"choose"),reply_markup=biz_kb(uid)); return
    if mode=="p_article":
        s["article"]=msg; s["mode"]="p_name"; await update.message.reply_text(tr(uid,"askname")); return
    if mode=="p_name":
        s["pname"]=msg; s["mode"]="p_color"; await update.message.reply_text(tr(uid,"askcolor")); return
    if mode=="p_color":
        s["color"]="" if msg=="-" else msg; s["mode"]="p_price"; await update.message.reply_text(tr(uid,"askprice")); return
    if mode=="p_price":
        try: s["price"]=float(msg.replace(",",".")); assert s["price"]>=0
        except: await update.message.reply_text(tr(uid,"badnum")); return
        s["mode"]="p_sizes"; await update.message.reply_text(tr(uid,"asksizes")); return
    if mode=="p_sizes":
        try: sizes=parse_sizes(msg)
        except: await update.message.reply_text("Формат: 35(2), 36(4), 37(5)"); return
        try:
            with connect() as c:
                cur=c.execute("INSERT INTO products(business_id,article,name,color,price,archived) VALUES(?,?,?,?,?,0) RETURNING id",(bid,s["article"],s["pname"],s["color"],s["price"]))
                product_id=cur.fetchone()["id"]
                for size,q in sizes.items(): c.execute("INSERT INTO sizes(product_id,size,quantity) VALUES(?,?,?)",(product_id,size,q))
            s["mode"]="business"; await update.message.reply_text(tr(uid,"saved"),reply_markup=biz_kb(uid))
        except: s["mode"]="business"; await update.message.reply_text("Артикул уже существует. Используйте поиск.",reply_markup=biz_kb(uid))
        return
    if mode in ("find_article","sale_article","inv_article","ret_article"):
        p=get_product(bid,msg)
        if not p: s["mode"]="business"; await update.message.reply_text(tr(uid,"notfound"),reply_markup=biz_kb(uid)); return
        s["product_id"]=p["id"]; s["article"]=msg
        with connect() as c: sizes=c.execute("SELECT size,quantity FROM sizes WHERE product_id=? ORDER BY size",(p["id"],)).fetchall()
        desc=f'{p["article"]} — {p["name"]}\nЦена: {p["price"]:g}\n'+", ".join(f'{x["size"]}: {x["quantity"]}' for x in sizes)
        if mode=="find_article":
            s["mode"]="business"; await update.message.reply_text(desc,reply_markup=biz_kb(uid)); return
        if mode=="sale_article":
            s["mode"]="sale_size"; await update.message.reply_text(desc+"\n\n"+tr(uid,"asksize")); return
        if mode=="inv_article":
            s["inv_sizes"]=[x["size"] for x in sizes]; s["inv_index"]=0
            if not sizes: s["mode"]="business"; await update.message.reply_text("Нет размеров."); return
            s["mode"]="inv_qty"; await update.message.reply_text(tr(uid,"invqty")+sizes[0]["size"]); return
        if mode=="ret_article":
            s["mode"]="ret_size"; await update.message.reply_text(tr(uid,"retsize")); return
    if mode=="sale_size":
        with connect() as c: row=c.execute("SELECT quantity FROM sizes WHERE product_id=? AND size=?",(s["product_id"],msg)).fetchone()
        if not row: await update.message.reply_text(tr(uid,"notfound")); return
        if row["quantity"]<=0: await update.message.reply_text(tr(uid,"low")); return
        s["size"]=msg; s["available"]=row["quantity"]; s["mode"]="sale_qty"; await update.message.reply_text(f'{tr(uid,"askqty")} Доступно: {row["quantity"]}'); return
    if mode=="sale_qty":
        try: q=int(msg); assert q>0 and q<=s["available"]
        except: await update.message.reply_text(tr(uid,"badnum") if msg.isdigit() else tr(uid,"low")); return
        with connect() as c:
            p=c.execute("SELECT price FROM products WHERE id=? AND business_id=?",(s["product_id"],bid)).fetchone()
            c.execute("UPDATE sizes SET quantity=quantity-? WHERE product_id=? AND size=?",(q,s["product_id"],s["size"]))
            c.execute("INSERT INTO sales(business_id,product_id,size,quantity,unit_price) VALUES(?,?,?,?,?)",(bid,s["product_id"],s["size"],q,p["price"]))
            total=c.execute("SELECT SUM(quantity) n FROM sizes WHERE product_id=?",(s["product_id"],)).fetchone()["n"] or 0
            if total==0: c.execute("UPDATE products SET archived=1 WHERE id=?",(s["product_id"],))
        s["mode"]="business"; await update.message.reply_text(tr(uid,"sold"),reply_markup=biz_kb(uid)); return
    if mode=="inv_qty":
        try: q=int(msg); assert q>=0
        except: await update.message.reply_text(tr(uid,"badnum")); return
        size=s["inv_sizes"][s["inv_index"]]
        with connect() as c: c.execute("UPDATE sizes SET quantity=? WHERE product_id=? AND size=?",(q,s["product_id"],size))
        s["inv_index"]+=1
        if s["inv_index"]>=len(s["inv_sizes"]):
            with connect() as c:
                total=c.execute("SELECT SUM(quantity) n FROM sizes WHERE product_id=?",(s["product_id"],)).fetchone()["n"] or 0
                if total==0: c.execute("UPDATE products SET archived=1 WHERE id=?",(s["product_id"],))
                else: c.execute("UPDATE products SET archived=0 WHERE id=?",(s["product_id"],))
            s["mode"]="business"; await update.message.reply_text(tr(uid,"invdone"),reply_markup=biz_kb(uid))
        else: await update.message.reply_text(tr(uid,"invqty")+s["inv_sizes"][s["inv_index"]])
        return
    if mode=="ret_size":
        with connect() as c: row=c.execute("SELECT id FROM sizes WHERE product_id=? AND size=?",(s["product_id"],msg)).fetchone()
        if not row: await update.message.reply_text(tr(uid,"notfound")); return
        s["size"]=msg; s["mode"]="ret_qty"; await update.message.reply_text(tr(uid,"retqty")); return
    if mode=="ret_qty":
        try: q=int(msg); assert q>0
        except: await update.message.reply_text(tr(uid,"badnum")); return
        with connect() as c:
            c.execute("UPDATE sizes SET quantity=quantity+? WHERE product_id=? AND size=?",(q,s["product_id"],s["size"]))
            c.execute("INSERT INTO returns(business_id,product_id,size,quantity,reason) VALUES(?,?,?,?,?)",(bid,s["product_id"],s["size"],q,""))
            c.execute("UPDATE products SET archived=0 WHERE id=?",(s["product_id"],))
        s["mode"]="business"; await update.message.reply_text(tr(uid,"retdone"),reply_markup=biz_kb(uid)); return
    if mode in ("support_text","suggest_text"):
        kind="support" if mode=="support_text" else "suggestion"
        with connect() as c:
            cur=c.execute("INSERT INTO support(business_id,kind,message,status) VALUES(?,?,?,'waiting') RETURNING id",(s["business_id"],kind,msg))
            sid=cur.fetchone()["id"]
        target=ADMIN_TELEGRAM_ID or active_admin_uid
        if target:
            await context.bot.send_message(target,f"📩 FastKassa {kind}\nОбращение #{sid}\nБизнес: {s['business_name']} (ID {s['business_id']})\n\n{msg}\n\nОтветить: Ответить {sid}\nЗакрыть: Стоп {sid}")
            s["mode"]="business"; await update.message.reply_text(tr(uid,"sent"),reply_markup=biz_kb(uid))
        else:
            await update.message.reply_text(tr(uid,"noadmin")); s["mode"]="business"
        return
    if mode=="business" and uid in support_chats.values():
        sid=next((k for k,v in support_chats.items() if v==uid),None)
        if sid:
            if active_admin_uid: await context.bot.send_message(active_admin_uid,f"Сообщение бизнеса по обращению #{sid}:\n{msg}")
            return
    await update.message.reply_text(tr(uid,"choose"),reply_markup=main_kb(uid))

async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid=update.effective_user.id
    await update.message.reply_text("Распознавание этикеток по фото пока не подключено. Введите артикул вручную через «Найти товар».")

async def post_init(app):
    init_db()
    with connect() as c:
        row=c.execute("SELECT * FROM admin WHERE id=1").fetchone()
        if not row:
            if not BOOT_PASSWORD or not BOOT_PIN or BOOT_PASSWORD=="CHANGE_ME_NOW" or BOOT_PIN=="CHANGE_ME_NOW":
                raise RuntimeError("Заполни ADMIN_BOOTSTRAP_PASSWORD и ADMIN_BOOTSTRAP_PIN")
            c.execute("INSERT INTO admin(id,login,password_hash,pin_hash,must_change) VALUES(1,?,?,?,1)",(BOOT_LOGIN,hash_secret(BOOT_PASSWORD),hash_secret(BOOT_PIN)))
    log.info("FastKassa initialized")

def main():
    import asyncio

    if not TOKEN:
        raise RuntimeError("Заполни BOT_TOKEN в Environment")

    async def run_bot():
        app = Application.builder().token(TOKEN).post_init(post_init).build()

        app.add_handler(CommandHandler("start", start))
        app.add_handler(MessageHandler(filters.PHOTO, photo))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))

        await app.initialize()
        await app.start()
        await app.updater.start_polling()

        try:
            await asyncio.Event().wait()
        finally:
            await app.updater.stop()
            await app.stop()
            await app.shutdown()

    asyncio.run(run_bot())


if __name__ == "__main__":
    main()

if __name__ == "__main__":
    import asyncio

    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())

    main()
