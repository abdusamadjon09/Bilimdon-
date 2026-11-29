# -*- coding: utf-8 -*-
"""core.py - umumiy sozlamalar, baza va yordamchi funksiyalar"""
import os, io, csv, json, html, random, sqlite3, threading, time, logging
from datetime import datetime, timedelta
import telebot
from telebot import types

# ============ SOZLAMALAR ============
# Tokenni GitHub'ga YOZMANG! Muhit o'zgaruvchisi orqali bering yoki shu yerga qo'ying (faqat lokal).
TOKEN = os.getenv("BOT_TOKEN") or "BU_YERGA_BOT_TOKEN"
# Admin Telegram ID'lari (vergul bilan): masalan "123456789,987654321"
ADMIN_IDS = [int(x) for x in (os.getenv("ADMIN_IDS") or "123456789").replace(" ", "").split(",") if x]
DB_PATH = os.getenv("DB_PATH") or "ibrat.db"

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(TOKEN, parse_mode="HTML", threaded=True)
lock = threading.Lock()
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.row_factory = sqlite3.Row


# ============ BAZA ============
def run(sql, a=(), fetch=None):
    with lock:
        cur = db.execute(sql, a)
        db.commit()
        if fetch == "one":
            return cur.fetchone()
        if fetch == "all":
            return cur.fetchall()
        return cur.lastrowid


def init_db():
    with lock:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tg_id INTEGER UNIQUE, username TEXT, first_name TEXT, last_name TEXT,
            age INTEGER, score INTEGER DEFAULT 0, sub_until TEXT, banned INTEGER DEFAULT 0,
            registered INTEGER DEFAULT 0, joined TEXT, last_daily TEXT);
        CREATE TABLE IF NOT EXISTS states(tg_id INTEGER PRIMARY KEY, state TEXT, data TEXT);
        CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, title TEXT, content TEXT, premium INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS words(id INTEGER PRIMARY KEY AUTOINCREMENT, lang TEXT, word TEXT, tr TEXT);
        CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY AUTOINCREMENT, q TEXT, a TEXT, b TEXT, c TEXT, d TEXT, correct INTEGER, subject TEXT DEFAULT 'Umumiy');
        CREATE TABLE IF NOT EXISTS sections(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, content TEXT, file_id TEXT, ftype TEXT);
        """)
        db.commit()
        try:
            db.execute("ALTER TABLE questions ADD COLUMN subject TEXT DEFAULT 'Umumiy'")
            db.commit()
        except Exception:
            pass
        # ID'lar 1001 dan boshlansin
        if not db.execute("SELECT 1 FROM sqlite_sequence WHERE name='users'").fetchone():
            db.execute("INSERT INTO sqlite_sequence(name,seq) VALUES('users',1000)")
            db.commit()
    defaults = {"sub_required": "0", "price": "29000", "days": "30",
                "card": "Karta raqami: 0000 0000 0000 0000 (Ism Familiya)",
                "restore": "1", "pts_correct": "10", "pts_daily": "20", "pts_reg": "50"}
    for k, v in defaults.items():
        if get(k, None) is None:
            put(k, v)
    seed()


def seed():
    if not run("SELECT 1 FROM words", fetch="one"):
        data = {
            "Ingliz": [("apple", "olma"), ("book", "kitob"), ("water", "suv"), ("house", "uy"),
                       ("friend", "do'st"), ("school", "maktab"), ("sun", "quyosh"), ("time", "vaqt")],
            "Rus": [("яблоко", "olma"), ("книга", "kitob"), ("вода", "suv"), ("дом", "uy"),
                    ("друг", "do'st"), ("школа", "maktab"), ("солнце", "quyosh"), ("время", "vaqt")],
            "Arab": [("تفاحة", "olma"), ("كتاب", "kitob"), ("ماء", "suv"), ("بيت", "uy"),
                     ("صديق", "do'st"), ("مدرسة", "maktab"), ("شمس", "quyosh"), ("وقت", "vaqt")],
            "Turk": [("elma", "olma"), ("kitap", "kitob"), ("su", "suv"), ("ev", "uy"),
                     ("arkadaş", "do'st"), ("okul", "maktab"), ("güneş", "quyosh"), ("zaman", "vaqt")],
        }
        for lang, ws in data.items():
            for w, t in ws:
                run("INSERT INTO words(lang,word,tr) VALUES(?,?,?)", (lang, w, t))
    if not run("SELECT 1 FROM questions", fetch="one"):
        qs = [("O'zbekiston poytaxti qaysi shahar?", "Toshkent", "Samarqand", "Buxoro", "Xiva", 1),
              ("1 soatda necha daqiqa bor?", "30", "60", "90", "100", 2),
              ("Eng katta okean qaysi?", "Atlantika", "Hind", "Tinch", "Shimoliy Muz", 3),
              ("Alisher Navoiy qaysi asrda yashagan?", "XIV", "XV", "XVI", "XVII", 2),
              ("Quyosh tizimida nechta sayyora bor?", "7", "8", "9", "10", 2),
              ("Suvning kimyoviy formulasi?", "CO2", "O2", "H2O", "NaCl", 3)]
        for q in qs:
            run("INSERT INTO questions(q,a,b,c,d,correct,subject) VALUES(?,?,?,?,?,?,?)", (*q, "Umumiy"))
    if not run("SELECT 1 FROM questions WHERE subject='Geografiya'", fetch="one"):
        subj = {
            "Geografiya": [("Eng baland tog' cho'qqisi qaysi?", "Everest", "K2", "Elbrus", "Kilimanjaro", 1),
                           ("Afrikadagi eng uzun daryo?", "Nil", "Kongo", "Niger", "Zambezi", 1),
                           ("Yaponiya poytaxti?", "Tokio", "Osaka", "Kioto", "Seul", 1),
                           ("Eng katta qit'a qaysi?", "Afrika", "Osiyo", "Yevropa", "Shimoliy Amerika", 2),
                           ("Misr ehromlari qaysi qit'ada?", "Osiyo", "Afrika", "Yevropa", "Avstraliya", 2)],
            "Tarix": [("Amir Temur qaysi yili tug'ilgan?", "1336", "1405", "1220", "1500", 1),
                      ("Birinchi jahon urushi qaysi yilda boshlangan?", "1912", "1914", "1918", "1939", 2),
                      ("Ikkinchi jahon urushi qaysi yilda tugagan?", "1943", "1944", "1945", "1946", 3),
                      ("O'zbekiston mustaqilligi qaysi yili e'lon qilingan?", "1990", "1991", "1992", "1993", 2),
                      ("Mirzo Ulug'bek qaysi fan bilan mashhur?", "Astronomiya", "Tibbiyot", "Jang san'ati", "Rassomlik", 1)],
            "Biologiya": [("Katta odamda nechta suyak bor?", "106", "206", "306", "406", 2),
                          ("Fotosintez uchun nima kerak?", "Quyosh nuri", "Oy nuri", "Shamol", "Qum", 1),
                          ("Odam yuragi necha kamerali?", "2", "3", "4", "5", 3),
                          ("Qonni haydovchi organ qaysi?", "Jigar", "Yurak", "O'pka", "Buyrak", 2),
                          ("Hujayraning 'energiya stansiyasi'?", "Yadro", "Mitoxondriya", "Ribosoma", "Vakuola", 2)],
            "Fizika": [("Yorug'lik tezligi taxminan qancha?", "300 000 km/s", "30 000 km/s", "3 000 km/s", "300 km/s", 1),
                       ("Kuch birligi qaysi?", "Joul", "Nyuton", "Vatt", "Paskal", 2),
                       ("Suv necha °C da qaynaydi (oddiy bosimda)?", "50", "90", "100", "120", 3),
                       ("Erkin tushish tezlanishi taxminan?", "9,8 m/s²", "19,6 m/s²", "4,9 m/s²", "1 m/s²", 1),
                       ("Tovush qaysi muhitda tarqalmaydi?", "Havo", "Suv", "Vakuum", "Po'lat", 3)],
            "Kimyo": [("Oltinning kimyoviy belgisi?", "Ag", "Au", "Fe", "Cu", 2),
                      ("Osh tuzining formulasi?", "NaCl", "KCl", "CaCO3", "H2SO4", 1),
                      ("Eng yengil element qaysi?", "Geliy", "Vodorod", "Litiy", "Kislorod", 2),
                      ("Havoda eng ko'p gaz qaysi?", "Kislorod", "Azot", "Argon", "CO2", 2),
                      ("Temirning kimyoviy belgisi?", "Fe", "Ti", "Zn", "Sn", 1)],
            "Ingliz tili": [("She ___ a student.", "is", "are", "am", "be", 1),
                            ("'Book' so'zining ko'plik shakli?", "books", "bookes", "bookies", "bookz", 1),
                            ("I ___ to school every day.", "go", "goes", "going", "went", 1),
                            ("Yesterday I ___ football.", "play", "played", "plays", "playing", 2),
                            ("'Beautiful' so'zining ma'nosi?", "Chiroyli", "Katta", "Tez", "Eski", 1)],
            "Adabiyot": [("'Boburnoma' muallifi kim?", "Zahiriddin Muhammad Bobur", "Alisher Navoiy", "Abdulla Qodiriy", "Cho'lpon", 1),
                         ("'O'tkan kunlar' romani muallifi?", "Abdulla Qodiriy", "Oybek", "G'afur G'ulom", "Hamza", 1),
                         ("'Xamsa' kimning asari?", "Navoiy", "Bobur", "Fitrat", "Furqat", 1),
                         ("'Kecha va kunduz' romani muallifi?", "Cho'lpon", "Oybek", "Said Ahmad", "Abdulla Oripov", 1)],
        }
        for sj, items in subj.items():
            for q in items:
                run("INSERT INTO questions(q,a,b,c,d,correct,subject) VALUES(?,?,?,?,?,?,?)", (*q, sj))
    if (run("SELECT COUNT(*) c FROM words WHERE lang='Ingliz'", fetch="one")["c"] or 0) < 20:
        more = [("cat", "mushuk"), ("dog", "it"), ("bird", "qush"), ("fish", "baliq"), ("tree", "daraxt"), ("flower", "gul"),
                ("mother", "ona"), ("father", "ota"), ("sister", "opa"), ("brother", "aka"), ("city", "shahar"),
                ("country", "davlat"), ("window", "deraza"), ("door", "eshik"), ("table", "stol"), ("chair", "stul"),
                ("pencil", "qalam"), ("teacher", "o'qituvchi"), ("student", "talaba"), ("morning", "ertalab"),
                ("winter", "qish"), ("summer", "yoz"), ("spring", "bahor"), ("autumn", "kuz"), ("green", "yashil"),
                ("yellow", "sariq"), ("bread", "non"), ("milk", "sut"), ("doctor", "shifokor"), ("music", "musiqa"),
                ("happy", "baxtli"), ("strong", "kuchli"), ("small", "kichik"), ("river", "daryo"), ("mountain", "tog'"),
                ("moon", "oy")]
        for w, t in more:
            if not run("SELECT 1 FROM words WHERE lang='Ingliz' AND word=?", (w,), "one"):
                run("INSERT INTO words(lang,word,tr) VALUES('Ingliz',?,?)", (w, t))
    if not run("SELECT 1 FROM lessons", fetch="one"):
        run("INSERT INTO lessons(category,title,content,premium) VALUES(?,?,?,?)",
            ("Ingliz tili", "Salomlashish", "Hello - Salom\nGood morning - Xayrli tong\nGood evening - Xayrli kech\nHow are you? - Ishlaringiz qalay?", 0))
        run("INSERT INTO lessons(category,title,content,premium) VALUES(?,?,?,?)",
            ("Matematika", "Ko'paytirish jadvali", "2x2=4\n2x3=6\n3x3=9\n4x5=20\n6x7=42\n8x9=72", 0))
        run("INSERT INTO lessons(category,title,content,premium) VALUES(?,?,?,?)",
            ("Rivojlanish", "Samarali o'qish usullari (Premium)", "Pomodoro: 25 daqiqa o'qing, 5 daqiqa dam oling. Har kuni bir vaqtda o'qing.", 1))


def get(k, d=""):
    r = run("SELECT v FROM settings WHERE k=?", (k,), "one")
    return r["v"] if r else d


def put(k, v):
    run("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))


def user(tg):
    return run("SELECT * FROM users WHERE tg_id=?", (tg,), "one")


def uget(x):
    """ID (bot ID) yoki Telegram ID bo'yicha foydalanuvchini topadi."""
    if not str(x).strip().lstrip("-").isdigit():
        return None
    n = int(x)
    return run("SELECT * FROM users WHERE id=? OR tg_id=?", (n, n), "one")


def set_state(tg, st, data=None):
    run("INSERT INTO states(tg_id,state,data) VALUES(?,?,?) ON CONFLICT(tg_id) DO UPDATE SET state=excluded.state,data=excluded.data",
        (tg, st, json.dumps(data or {})))


def get_state(tg):
    r = run("SELECT * FROM states WHERE tg_id=?", (tg,), "one")
    return (r["state"], json.loads(r["data"] or "{}")) if r else ("", {})


def clear(tg):
    run("DELETE FROM states WHERE tg_id=?", (tg,))


def add_score(tg, n):
    run("UPDATE users SET score=score+? WHERE tg_id=?", (n, tg))


def now_s():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def esc(s):
    return html.escape(str(s or ""))


def is_admin(tg):
    return tg in ADMIN_IDS


def has_sub(u):
    if get("sub_required") != "1" or is_admin(u["tg_id"]):
        return True
    return bool(u["sub_until"]) and u["sub_until"] > now_s()


def give_sub(u, days):
    if days <= 0:
        run("UPDATE users SET sub_until=NULL WHERE id=?", (u["id"],))
        return None
    base = datetime.now()
    if u["sub_until"] and u["sub_until"] > now_s():
        base = datetime.strptime(u["sub_until"], "%Y-%m-%d %H:%M:%S")
    new = (base + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    run("UPDATE users SET sub_until=? WHERE id=?", (new, u["id"]))
    return new


def safe_send(tg, text, **kw):
    try:
        return bot.send_message(tg, text, **kw)
    except telebot.apihelper.ApiTelegramException:
        kw["parse_mode"] = None
        return bot.send_message(tg, text, **kw)


# ============ KLAVIATURALAR ============
BTN = {"les": "📚 Darslar", "lang": "🌍 Tillar", "game": "🎮 O'yinlar", "top": "🏆 Reyting",
       "me": "👤 Profil", "sub": "💎 Obuna", "help": "ℹ️ Yordam", "adm": "🛠 Admin panel"}
CANCEL = "❌ Bekor qilish"


def menu(tg):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(BTN["les"], BTN["lang"])
    kb.add(BTN["game"], BTN["top"])
    kb.add(BTN["me"], BTN["sub"])
    secs = [s["title"] for s in run("SELECT title FROM sections ORDER BY id", fetch="all")]
    for i in range(0, len(secs), 2):
        kb.add(*secs[i:i + 2])
    kb.add(BTN["help"])
    if is_admin(tg):
        kb.add(BTN["adm"])
    return kb


def cancel_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(CANCEL)
    return kb


def ikb(rows):
    kb = types.InlineKeyboardMarkup()
    for row in rows:
        kb.row(*[types.InlineKeyboardButton(t, callback_data=d) for t, d in row])
    return kb



def lang_list():
    return [r["lang"] for r in run("SELECT DISTINCT lang FROM words ORDER BY lang", fetch="all")]
