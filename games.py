# -*- coding: utf-8 -*-
"""
IBRAT BOT uchun games.py
bot.py fayli kutadigan o'yin funksiyalarini birlashtiradi.
Ishlatish: games.py faylini bot.py bilan bir papkaga joylang.
"""

import random
import logging
from types import SimpleNamespace

from core import *
import mafia


def panel(tg):
    """O'yinlar menyusi."""
    kb = ikb([
        [("🧠 Bilimlar testi", "gm:quiz")],
        [("🌍 So'z yodlash testi", "gm:word")],
        [("🔢 Sonni topish", "gm:guess")],
        [("🕵️ Mafia", "gm:mf:menu")],
        [("⬅️ Orqaga", "gm:cat:home")],
    ])
    bot.send_message(tg, "🎮 <b>O'yinlar bo'limi</b>\n\nO'yinni tanlang:", reply_markup=kb)


def _send_quiz(chat, tg, kind="general", arg=""):
    """Bazadagi savollardan yoki so'zlardan test yuboradi."""
    try:
        if kind == "word":
            langs = lang_list()
            try:
                idx = int(arg or 0)
                lang = langs[idx]
            except (ValueError, IndexError, TypeError):
                lang = langs[0] if langs else None
            if not lang:
                return bot.send_message(chat, "Hozircha so'zlar kiritilmagan.")
            row = run(
                "SELECT id,word,tr FROM words WHERE lang=? ORDER BY RANDOM() LIMIT 1",
                (lang,), "one"
            )
            if not row:
                return bot.send_message(chat, "Bu tilda hali so'zlar yo'q.")
            # Tarjima javobini foydalanuvchi matn bilan yozadi.
            set_state(tg, "guess", {"answer": str(row["tr"]).strip().lower(),
                                    "question": str(row["word"]), "kind": "word",
                                    "arg": str(arg or 0)})
            return bot.send_message(
                chat,
                f"🌍 <b>{esc(lang)}</b>\n\n"
                f"«{esc(row['word'])}» so'zining o'zbekcha tarjimasini yozing:"
            )

        row = run("SELECT id,q,a,b,c,d,correct,subject FROM questions ORDER BY RANDOM() LIMIT 1", fetch="one")
        if not row:
            return bot.send_message(chat, "Hozircha test savollari yo'q. Admin savol qo'shishi mumkin.")
        choices = [row["a"], row["b"], row["c"], row["d"]]
        buttons = []
        for i, choice in enumerate(choices, 1):
            buttons.append([(f"{'ABCD'[i-1]}) {str(choice)[:45]}", f"ans:{row['id']}:{i}")])
        buttons.append([("⬅️ O'yinlarga qaytish", "gm:menu")])
        bot.send_message(
            chat,
            f"🧠 <b>{esc(row['subject'] or 'Umumiy')}</b>\n\n{esc(row['q'])}",
            reply_markup=ikb(buttons)
        )
    except Exception:
        logging.exception("Test savolini yuborishda xato")
        bot.send_message(chat, "Testni ochishda xatolik yuz berdi. Savollar jadvalini tekshiring.")


# bot.py ichidagi games.quiz.send_quiz chaqiruvi uchun moslik
quiz = SimpleNamespace(send_quiz=_send_quiz)


def _answer_quiz(c, d):
    chat = c.message.chat.id
    tg = c.from_user.id
    try:
        qid, chosen = int(d[1]), int(d[2])
        row = run("SELECT correct FROM questions WHERE id=?", (qid,), "one")
        if not row:
            return bot.answer_callback_query(c.id, "Savol topilmadi.")
        if chosen == int(row["correct"]):
            add_score(tg, int(get("pts_correct", "10")))
            msg = "✅ To'g'ri javob! Ball qo'shildi."
        else:
            msg = f"❌ Noto'g'ri javob. To'g'ri javob: {'ABCD'[int(row['correct'])-1]}."
        bot.answer_callback_query(c.id, msg[:190])
        bot.send_message(chat, msg + "\\n\\n➡️ Keyingi savol avtomatik yuklanmoqda...")
        _send_quiz(chat, tg, "general", "")
    except Exception:
        logging.exception("Test javobini tekshirishda xato")
        bot.answer_callback_query(c.id, "Javobni tekshirib bo'lmadi.")


def route(c, tg, u, d):
    """bot.py dan keladigan gm, ans va nx callbacklarini boshqaradi."""
    try:
        chat = c.message.chat.id
        if d[0] == "ans":
            return _answer_quiz(c, d)
        if d[0] == "nx":
            kind = d[1] if len(d) > 1 else "general"
            arg = d[2] if len(d) > 2 else ""
            return _send_quiz(chat, tg, kind, arg)

        if d[0] != "gm":
            return

        # Mafia callbacklari: gm:mf:...
        if len(d) > 1 and d[1] == "mf":
            return mafia.route(c, tg, u, d)

        action = d[1] if len(d) > 1 else "menu"
        if action in ("menu", "cat"):
            if action == "cat" and len(d) > 2 and d[2] == "home":
                return bot.send_message(chat, "Asosiy menyuga qayting 👇", reply_markup=menu(tg))
            return panel(chat)
        if action == "quiz":
            return _send_quiz(chat, tg, "general", "")
        if action == "word":
            langs = lang_list()
            if not langs:
                return bot.send_message(chat, "Hozircha tillar yoki so'zlar kiritilmagan.")
            return bot.send_message(
                chat, "🌍 Tilni tanlang:",
                reply_markup=ikb([[(str(name), f"gm:wordlang:{i}")] for i, name in enumerate(langs)])
            )
        if action == "wordlang":
            return _send_quiz(chat, tg, "word", d[2] if len(d) > 2 else "0")
        if action == "guess":
            number = random.randint(1, 20)
            set_state(tg, "guess", {"answer": str(number), "kind": "number"})
            return bot.send_message(chat, "🔢 Men 1 dan 20 gacha son o'yladim. Topishga harakat qiling!")
        return panel(chat)
    except Exception:
        logging.exception("O'yin callbackida xato")
        try:
            bot.answer_callback_query(c.id, "Xatolik yuz berdi.")
        except Exception:
            pass


def on_state(m, st, data):
    """Matn orqali bajariladigan o'yin holatlari."""
    tg = m.from_user.id
    text = (m.text or "").strip().lower()
    if st == "gm_code":
        code = text.upper()
        if mafia.join_code(tg, code):
            clear(tg)
            return
        return bot.send_message(tg, "❌ Bunday xona kodi topilmadi. Masalan: M1234")
    if st == "guess":
        answer = str((data or {}).get("answer", "")).strip().lower()
        kind = (data or {}).get("kind", "number")
        if kind == "number":
            if not text.isdigit():
                return bot.send_message(tg, "Iltimos, son kiriting.")
            if text == answer:
                add_score(tg, 10)
                number = random.randint(1, 20)
                set_state(tg, "guess", {"answer": str(number), "kind": "number"})
                return bot.send_message(
                    tg,
                    "🎉 To'g'ri topdingiz! +10 ball.\\n\\n"
                    "🔢 Yangi raund: men yana 1 dan 20 gacha son o'yladim. Toping!"
                )
            return bot.send_message(tg, "Hali topmadingiz. Yana urinib ko'ring.")
        if kind == "word":
            if text == answer:
                add_score(tg, int(get("pts_correct", "10")))
                bot.send_message(tg, "✅ To'g'ri tarjima! Ball qo'shildi.\\n\\n➡️ Keyingi so'z:")
            else:
                bot.send_message(tg, f"❌ Noto'g'ri. To'g'ri tarjima: <b>{esc(answer)}</b>\\n\\n➡️ Keyingi so'z:")
            return _send_quiz(m.chat.id, tg, "word", str((data or {}).get("arg", "0")))
    return bot.send_message(tg, "Bu o'yin holati topilmadi.")


def on_other_text(m):
    """Mafia xonasidagi yozishmalarni o'yinchilarga uzatadi."""
    try:
        return mafia.relay(m)
    except Exception:
        logging.exception("Mafia xabarini uzatishda xato")
        return False
