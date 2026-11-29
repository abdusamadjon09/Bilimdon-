# -*- coding: utf-8 -*-
"""So'z o'yinlari: Wordle, So'z topish (dar), So'z yasash."""
from core import *
from collections import Counter

WORDS5 = """apple house water bread light green happy music river plant mouse chair table money train beach cloud dream
earth fruit glass heart juice knife lemon night ocean paper queen radio sheep smile stone tiger uncle voice whale young
zebra horse tower story sleep clock brain dance eagle field giant honey image jelly laugh magic noise olive party quiet
robot sugar tooth video world youth pizza snake shirt bench candy flame grape hotel""".split()

HM = {}  # tg -> so'z topish holati
WB = {}  # tg -> so'z yasash holati


def pick_words(minl, maxl):
    rows = run("SELECT word,tr FROM words WHERE lang='Ingliz'", fetch="all")
    ok = [(r["word"].lower(), r["tr"]) for r in rows
          if r["word"].isascii() and r["word"].isalpha() and minl <= len(r["word"]) <= maxl]
    return ok or [(w, "") for w in WORDS5 if minl <= len(w) <= maxl]


def _edit(c, text, kb=None):
    try:
        bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=kb)
    except Exception:
        pass


# ================= WORDLE =================
def wl_score(guess, secret):
    res = ["⬛"] * 5
    pool = Counter(secret[i] for i in range(5) if guess[i] != secret[i])
    for i in range(5):
        if guess[i] == secret[i]:
            res[i] = "🟩"
    for i in range(5):
        if res[i] != "🟩" and pool[guess[i]] > 0:
            res[i] = "🟨"
            pool[guess[i]] -= 1
    return "".join(res)


def wordle_start(tg):
    set_state(tg, "gm_wordle", {"w": random.choice(WORDS5), "g": []})
    bot.send_message(tg, "🟩 <b>Wordle</b>\n\nMen 5 harfli inglizcha so'z o'yladim. 6 ta urinish!\n"
                         "🟩 — harf to'g'ri joyda\n🟨 — harf bor, lekin joyi boshqa\n⬛ — bunday harf yo'q\n\n"
                         "Inglizcha 5 harfli so'z yozing:", reply_markup=cancel_kb())


def wordle_step(m, data):
    tg = m.from_user.id
    g = (m.text or "").strip().lower()
    if len(g) != 5 or not g.isalpha() or not g.isascii():
        return bot.send_message(tg, "❗ Faqat 5 ta lotin harfidan iborat so'z yozing.")
    rows = data["g"] + [wl_score(g, data["w"]) + "  " + g.upper()]
    board_txt = "\n".join(rows)
    if g == data["w"]:
        pts = max(10, 70 - 10 * (len(rows) - 1))
        add_score(tg, pts)
        clear(tg)
        return bot.send_message(tg, f"{board_txt}\n\n🎉 Topdingiz! +{pts} ball", reply_markup=menu(tg))
    if len(rows) >= 6:
        clear(tg)
        return bot.send_message(tg, f"{board_txt}\n\n😔 Tugadi. So'z: <b>{data['w'].upper()}</b>", reply_markup=menu(tg))
    set_state(tg, "gm_wordle", {"w": data["w"], "g": rows})
    bot.send_message(tg, f"{board_txt}\n\nQolgan urinish: {6 - len(rows)}")


# ================= SO'Z TOPISH (DAR) =================
def hm_new(chat, tg):
    w, hint = random.choice(pick_words(4, 10))
    HM[tg] = {"w": w, "hint": hint, "g": set(), "lives": 6}
    bot.send_message(chat, hm_text(HM[tg]), reply_markup=hm_kb(HM[tg]))


def hm_text(s, end=None):
    shown = " ".join(ch.upper() if (ch in s["g"] or end) else "＿" for ch in s["w"])
    hint = ("\n💡 Ma'nosi: " + esc(s["hint"])) if s["hint"] else ""
    hearts = "❤️" * s["lives"] + "🖤" * (6 - s["lives"])
    return f"🔤 <b>So'z topish</b>{hint}\n\n<code>{shown}</code>\n\n{hearts}" + (("\n\n" + end) if end else "")


def hm_kb(s, over=False):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    kb = types.InlineKeyboardMarkup(row_width=7)
    btns = []
    for ch in letters:
        low = ch.lower()
        if low in s["g"]:
            txt = ch + ("✅" if low in s["w"] else "❌")
        else:
            txt = ch
        btns.append(types.InlineKeyboardButton(txt, callback_data="gm:hm:" + low))
    kb.add(*btns)
    if over:
        kb = ikb([[("🔁 Yana", "gm:hm:new")]])
    return kb


def hm_press(c, tg, ch):
    s = HM.get(tg)
    if not s or ch in s["g"]:
        return
    s["g"].add(ch)
    if ch not in s["w"]:
        s["lives"] -= 1
    if all(x in s["g"] for x in s["w"]):
        pts = 15 + s["lives"] * 4
        add_score(tg, pts)
        HM.pop(tg, None)
        return _edit(c, hm_text(s, f"🎉 Topdingiz! +{pts} ball"), hm_kb(s, True))
    if s["lives"] <= 0:
        HM.pop(tg, None)
        return _edit(c, hm_text(s, "😔 Yutqazdingiz. So'z shu edi."), hm_kb(s, True))
    _edit(c, hm_text(s), hm_kb(s))


# ================= SO'Z YASASH =================
def wb_new(chat, tg):
    w, hint = random.choice(pick_words(4, 8))
    letters = list(w)
    for _ in range(10):
        random.shuffle(letters)
        if "".join(letters) != w:
            break
    WB[tg] = {"w": w, "hint": hint, "letters": letters, "used": []}
    bot.send_message(chat, wb_text(WB[tg]), reply_markup=wb_kb(WB[tg]))


def wb_text(s, extra=""):
    cur = "".join(s["letters"][i] for i in s["used"]).upper()
    cur = cur + "＿" * (len(s["w"]) - len(s["used"]))
    hint = ("\n💡 Ma'nosi: " + esc(s["hint"])) if s["hint"] else ""
    return f"🧩 <b>So'z yasash</b> — harflardan so'z tuzing{hint}\n\n<code>{' '.join(cur)}</code>" + extra


def wb_kb(s):
    kb = types.InlineKeyboardMarkup(row_width=4)
    kb.add(*[types.InlineKeyboardButton(ch.upper(), callback_data=f"gm:wb:{i}")
             for i, ch in enumerate(s["letters"]) if i not in s["used"]])
    kb.row(types.InlineKeyboardButton("⬅️ O'chirish", callback_data="gm:wb:bk"),
           types.InlineKeyboardButton("🔄 Boshidan", callback_data="gm:wb:rs"))
    return kb


def wb_press(c, tg, arg):
    s = WB.get(tg)
    if not s:
        return
    if arg == "bk":
        if s["used"]:
            s["used"].pop()
    elif arg == "rs":
        s["used"] = []
    else:
        i = int(arg)
        if i in s["used"]:
            return
        s["used"].append(i)
        if len(s["used"]) == len(s["w"]):
            cur = "".join(s["letters"][j] for j in s["used"])
            if cur == s["w"]:
                pts = 12 + 3 * len(s["w"])
                add_score(tg, pts)
                WB.pop(tg, None)
                return _edit(c, wb_text(s, f"\n\n🎉 To'g'ri! +{pts} ball"), ikb([[("➡️ Keyingisi", "gm:wb:new")]]))
            s["used"] = []
            return _edit(c, wb_text(s, "\n\n❌ Noto'g'ri, qaytadan urining"), wb_kb(s))
    _edit(c, wb_text(s), wb_kb(s))


# ================= MARSHRUT =================
def route(c, tg, u, d):
    chat = c.message.chat.id
    k, a = d[1], d[2]
    if k == "wl":
        wordle_start(tg)
    elif k == "hm":
        hm_new(chat, tg) if a == "new" else hm_press(c, tg, a)
    elif k == "wb":
        wb_new(chat, tg) if a == "new" else wb_press(c, tg, a)
