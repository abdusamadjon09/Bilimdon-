# -*- coding: utf-8 -*-
"""Viktorinalar (fanlar, til, matematika), xotira, XO, tosh-qaychi-qog'oz, sonni top, kunlik bonus."""
from core import *

ANS = {}   # tg -> (to'g'ri_indeks, tur, arg, variantlar)
XO = {}    # tg -> taxta
MEM = {}   # tg -> xotira o'yini holati
EMO = ["🍎", "🚗", "⭐", "🐶", "🎈", "🌙", "🍕", "⚽"]
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
RPS = {"r": "🪨 Tosh", "p": "📄 Qog'oz", "s": "✂️ Qaychi"}
BEATS = {"r": "s", "s": "p", "p": "r"}


def subj_list():
    return [r["subject"] for r in run(
        "SELECT DISTINCT subject FROM questions WHERE subject IS NOT NULL AND subject<>'' ORDER BY subject", fetch="all")]


def _edit(c, text, kb=None):
    try:
        bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=kb)
    except Exception:
        pass


# ---------- viktorina generatorlari ----------
def gen_math():
    a, b = random.randint(2, 20), random.randint(2, 20)
    op = random.choice(["+", "-", "×"])
    c = a + b if op == "+" else a - b if op == "-" else a * b
    opts = {c}
    while len(opts) < 4:
        opts.add(c + random.choice([-10, -5, -3, -2, -1, 1, 2, 3, 5, 10]))
    opts = [str(x) for x in opts]
    random.shuffle(opts)
    return f"🧮 {a} {op} {b} = ?", str(c), opts


def gen_subj(i):
    ss = subj_list()
    if i >= len(ss):
        return None
    r = run("SELECT * FROM questions WHERE subject=? ORDER BY RANDOM() LIMIT 1", (ss[i],), "one")
    if not r:
        return None
    opts = [r["a"], r["b"], r["c"], r["d"]]
    correct = opts[r["correct"] - 1]
    random.shuffle(opts)
    return f"📘 <b>{esc(ss[i])}</b>\n{esc(r['q'])}", correct, opts


def gen_word(i):
    langs = lang_list()
    if i >= len(langs):
        return None
    rows = run("SELECT word,tr FROM words WHERE lang=?", (langs[i],), "all")
    trs = list({r["tr"] for r in rows})
    if len(trs) < 4:
        return None
    w = random.choice(rows)
    wrong = random.sample([x for x in trs if x != w["tr"]], 3)
    opts = wrong + [w["tr"]]
    random.shuffle(opts)
    return f"🌍 [{esc(langs[i])}] <b>{esc(w['word'])}</b> — tarjimasi qaysi?", w["tr"], opts


def send_quiz(chat, tg, kind, arg="0"):
    g = gen_math() if kind == "math" else gen_subj(int(arg)) if kind == "subj" else gen_word(int(arg))
    if not g:
        return bot.send_message(chat, "❗ Hozircha savollar yetarli emas.")
    q, correct, opts = g
    ANS[tg] = (opts.index(correct), kind, arg, opts)
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(*[types.InlineKeyboardButton(str(o)[:60], callback_data=f"ans:{i}") for i, o in enumerate(opts)])
    bot.send_message(chat, q, reply_markup=kb)


# ---------- sonni top ----------
def start_guess(tg):
    set_state(tg, "guess", {"n": random.randint(1, 50), "t": 0})
    bot.send_message(tg, "🔢 1 dan 50 gacha son o'yladim. 6 ta urinishingiz bor. Sonni yozing:", reply_markup=cancel_kb())


def guess_step(m, data):
    tg = m.from_user.id
    t = (m.text or "").strip()
    if not t.isdigit():
        return bot.send_message(tg, "❗ Faqat raqam yozing.")
    n, tries = data["n"], data["t"] + 1
    g = int(t)
    if g == n:
        pts = max(5, 40 - 7 * (tries - 1))
        add_score(tg, pts)
        clear(tg)
        return bot.send_message(tg, f"🎉 To'g'ri! {tries} urinishda topdingiz. +{pts} ball", reply_markup=menu(tg))
    if tries >= 6:
        clear(tg)
        return bot.send_message(tg, f"😔 Urinishlar tugadi. Men {n} sonini o'ylagan edim.", reply_markup=menu(tg))
    set_state(tg, "guess", {"n": n, "t": tries})
    bot.send_message(tg, ("⬆️ Kattaroq son" if g < n else "⬇️ Kichikroq son") + f" (qolgan urinish: {6 - tries})")


# ---------- kunlik bonus ----------
def daily_bonus(tg):
    u = user(tg)
    today = datetime.now().strftime("%Y-%m-%d")
    if u["last_daily"] == today:
        return bot.send_message(tg, "⏳ Bugungi bonusni oldingiz. Ertaga qaytib keling!")
    pts = int(get("pts_daily", "20"))
    run("UPDATE users SET last_daily=?, score=score+? WHERE tg_id=?", (today, pts, tg))
    bot.send_message(tg, f"🎁 Kunlik bonus: +{pts} ball!")


# ---------- xotira ----------
def mem_start(chat, tg, lvl=3):
    seq = [random.randrange(len(EMO)) for _ in range(lvl)]
    MEM[tg] = {"seq": seq, "pos": 0, "lvl": lvl, "on": False}
    m = bot.send_message(chat, f"🧩 <b>Xotira</b> — {lvl}-daraja\n\nEslab qoling:\n\n{' '.join(EMO[i] for i in seq)}\n\n⏳ Tez orada yashiriladi...")
    t = threading.Timer(2 + lvl * 0.6, mem_hide, (chat, m.message_id, tg))
    t.daemon = True
    t.start()


def mem_kb():
    kb = types.InlineKeyboardMarkup(row_width=4)
    kb.add(*[types.InlineKeyboardButton(e, callback_data=f"gm:mem:{i}") for i, e in enumerate(EMO)])
    return kb


def mem_hide(chat, mid, tg):
    st = MEM.get(tg)
    if not st:
        return
    st["on"] = True
    st["mid"] = mid
    try:
        bot.edit_message_text(f"🧩 Shu tartibda bosing (0/{len(st['seq'])}):", chat, mid, reply_markup=mem_kb())
    except Exception:
        pass


def mem_press(c, tg, i):
    st = MEM.get(tg)
    if not st or not st.get("on"):
        return
    n = len(st["seq"])
    if i != st["seq"][st["pos"]]:
        MEM.pop(tg, None)
        _edit(c, f"❌ Xato! Siz {st['lvl']}-darajada to'xtadingiz.", ikb([[("🔁 Qaytadan", "gm:mem:new")]]))
        return
    st["pos"] += 1
    if st["pos"] < n:
        _edit(c, f"🧩 Shu tartibda bosing ({st['pos']}/{n}):", mem_kb())
        return
    pts = st["lvl"] * 2
    add_score(tg, pts)
    MEM.pop(tg, None)
    if st["lvl"] >= 10:
        return _edit(c, f"🏆 Ajoyib! Barcha darajalarni o'tdingiz! +{pts} ball", ikb([[("🔁 Qaytadan", "gm:mem:new")]]))
    _edit(c, f"✅ {st['lvl']}-daraja o'tildi! +{pts} ball")
    mem_start(c.message.chat.id, tg, st["lvl"] + 1)


# ---------- XO ----------
def xo_win(b):
    for a, c, d in LINES:
        if b[a] != " " and b[a] == b[c] == b[d]:
            return b[a]
    return None


def xo_bot(b):
    empt = [i for i in range(9) if b[i] == " "]
    for sym in ("O", "X"):          # avval yutish, keyin to'sish
        for i in empt:
            b[i] = sym
            w = xo_win(b)
            b[i] = " "
            if w == sym:
                b[i] = "O"
                return
    if b[4] == " ":
        b[4] = "O"
        return
    b[random.choice(empt)] = "O"


def xo_kb(b, over=False):
    sym = {"X": "❌", "O": "⭕", " ": "▫️"}
    rows = [[(sym[b[r * 3 + k]], "gm:xo:" + str(r * 3 + k)) for k in range(3)] for r in range(3)]
    if over:
        rows.append([("🔁 Yangi o'yin", "gm:xo:new")])
    return ikb(rows)


def xo_press(c, tg, arg):
    chat = c.message.chat.id
    if arg == "new":
        XO[tg] = [" "] * 9
        return bot.send_message(chat, "❌⭕ <b>XO</b> — siz ❌, bot ⭕. Yuring:", reply_markup=xo_kb(XO[tg]))
    b = XO.get(tg)
    i = int(arg)
    if not b or b[i] != " ":
        return
    b[i] = "X"
    res = None
    if xo_win(b) == "X":
        res = "🎉 Siz yutdingiz! +15 ball"
        add_score(tg, 15)
    elif " " not in b:
        res = "🤝 Durang! +5 ball"
        add_score(tg, 5)
    else:
        xo_bot(b)
        if xo_win(b) == "O":
            res = "😔 Bot yutdi."
        elif " " not in b:
            res = "🤝 Durang! +5 ball"
            add_score(tg, 5)
    if res:
        XO.pop(tg, None)
        _edit(c, "❌⭕ <b>XO</b>\n\n" + res, xo_kb(b, True))
    else:
        _edit(c, "❌⭕ <b>XO</b> — yuring:", xo_kb(b))


# ---------- tosh-qaychi-qog'oz ----------
def rps_kb():
    return ikb([[(v, "gm:rps:" + k) for k, v in RPS.items()]])


def rps_press(c, tg, k):
    chat = c.message.chat.id
    if k == "menu":
        return bot.send_message(chat, "✊ <b>Tosh-qaychi-qog'oz</b> — tanlang:", reply_markup=rps_kb())
    me, bt = k, random.choice(list(RPS))
    if me == bt:
        res = "🤝 Durang!"
    elif BEATS[me] == bt:
        res = "🎉 Siz yutdingiz! +5 ball"
        add_score(tg, 5)
    else:
        res = "😔 Bot yutdi."
    _edit(c, f"Siz: {RPS[me]}\nBot: {RPS[bt]}\n\n{res}\n\nYana tanlang:", rps_kb())


# ---------- marshrut ----------
def route(c, tg, u, d):
    chat = c.message.chat.id
    if d[0] == "ans":
        a = ANS.pop(tg, None)
        if not a:
            return bot.answer_callback_query(c.id, "Savol eskirgan")
        ci, kind, arg, opts = a
        if int(d[1]) == ci:
            pts = int(get("pts_correct", "10"))
            add_score(tg, pts)
            res = f"✅ To'g'ri! +{pts} ball"
        else:
            res = f"❌ Noto'g'ri. To'g'ri javob: {esc(opts[ci])}"
        return _edit(c, esc(c.message.text) + "\n\n" + res, ikb([[("➡️ Keyingisi", f"nx:{kind}:{arg}")]]))
    if d[0] == "nx":
        return send_quiz(chat, tg, d[1], d[2] if len(d) > 2 else "0")
    k = d[1]
    if k == "q":
        send_quiz(chat, tg, d[2], d[3] if len(d) > 3 else "0")
    elif k == "guess":
        start_guess(tg)
    elif k == "daily":
        daily_bonus(tg)
    elif k == "mem":
        if d[2] == "new":
            mem_start(chat, tg, 3)
        else:
            mem_press(c, tg, int(d[2]))
    elif k == "xo":
        xo_press(c, tg, d[2])
    elif k == "rps":
        rps_press(c, tg, d[2])
