# -*- coding: utf-8 -*-
"""O'yinlar paneli: barcha o'yinlar shu paketda."""
from core import *
from . import quiz, wordgames, board, mafia

ROUTES = {"q": quiz, "mem": quiz, "xo": quiz, "rps": quiz, "guess": quiz, "daily": quiz,
          "wl": wordgames, "hm": wordgames, "wb": wordgames, "bd": board, "mf": mafia}


def home_kb():
    return ikb([
        [("🇬🇧 Til o'yinlari", "gm:cat:lang")],
        [("📘 Fan viktorinalari", "gm:cat:subj")],
        [("🧠 Aql o'yinlari", "gm:cat:mind")],
        [("♟ Stol o'yinlari (2 kishi)", "gm:cat:board")],
        [("🕵️ Mafia (4-12 kishi)", "gm:mf:menu")],
        [("🎁 Kunlik bonus", "gm:daily")],
    ])


HOME_TXT = "🎮 <b>O'yinlar paneli</b>\n\nO'yin tanlang va ball to'plang — ball reytingga qo'shiladi! 🏆"


def panel(tg):
    bot.send_message(tg, HOME_TXT, reply_markup=home_kb())


def _show(c, text, kb):
    try:
        bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=kb)
    except Exception:
        bot.send_message(c.message.chat.id, text, reply_markup=kb)


def category(c, which):
    back = [("⬅️ Orqaga", "gm:cat:home")]
    if which == "home":
        return _show(c, HOME_TXT, home_kb())
    if which == "lang":
        return _show(c, "🇬🇧 <b>Til o'yinlari</b>", ikb([
            [("🟩 Wordle (5 harfli so'z)", "gm:wl:new")],
            [("🔤 So'z topish (dar)", "gm:hm:new")],
            [("🧩 So'z yasash (harflardan)", "gm:wb:new")],
            [("🌍 Til viktorinasi", "gm:cat:lq")], back]))
    if which == "lq":
        ls = lang_list()
        rows = [[(f"🌐 {l}", f"gm:q:word:{i}")] for i, l in enumerate(ls)]
        return _show(c, "🌍 <b>Qaysi til?</b>", ikb(rows + [[("⬅️ Orqaga", "gm:cat:lang")]]))
    if which == "subj":
        ss = quiz.subj_list()
        rows = [[("🧮 Matematika", "gm:q:math:0")]] + [[(f"📘 {s}", f"gm:q:subj:{i}")] for i, s in enumerate(ss)]
        return _show(c, "📘 <b>Fan viktorinalari</b>", ikb(rows + [back]))
    if which == "mind":
        return _show(c, "🧠 <b>Aql o'yinlari</b>", ikb([
            [("🧩 Xotira", "gm:mem:new"), ("❌⭕ XO", "gm:xo:new")],
            [("✊ Tosh-qaychi-qog'oz", "gm:rps:menu"), ("🔢 Sonni top", "gm:guess:new")],
            [("🧮 Tezkor matematika", "gm:q:math:0")], back]))
    if which == "board":
        return _show(c, "♟ <b>Stol o'yinlari</b> — haqiqiy raqib bilan!", ikb([
            [("♟ Shaxmat", "gm:bd:menu:chess")], [("⚫ Shashka", "gm:bd:menu:checkers")], back]))


def route(c, tg, u, d):
    if d[0] in ("ans", "nx"):
        return quiz.route(c, tg, u, d)
    k = d[1] if len(d) > 1 else ""
    if k == "cat":
        return category(c, d[2])
    mod = ROUTES.get(k)
    if mod:
        mod.route(c, tg, u, d)


def on_state(m, st, data):
    tg = m.from_user.id
    if st == "guess":
        return quiz.guess_step(m, data)
    if st == "gm_wordle":
        return wordgames.wordle_step(m, data)
    if st == "gm_code":
        code = (m.text or "").strip().upper()
        clear(tg)
        if board.join_code(tg, code) or mafia.join_code(tg, code):
            return
        bot.send_message(tg, "❌ Bunday kod topilmadi yoki xona yopilgan.", reply_markup=menu(tg))


def on_other_text(m):
    """Menyuga tegishli bo'lmagan matn: mafiya xonasida chat sifatida tarqatiladi."""
    return mafia.relay(m)
