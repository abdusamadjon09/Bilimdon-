# -*- coding: utf-8 -*-
"""
IBRAT BOT uchun qo'shimcha ingliz tili o'yinlari.
Bu modul core.py dagi bot, run, set_state, get_state, clear,
add_score, esc, ikb funksiyalaridan foydalanadi.

Ulash: bot.py ichida import qatoriga:
    import extra_games
So'ng callback/message dispatcher ichida tegishli joylarda:
    extra_games.show_games(chat_id)
    extra_games.handle_callback(call)
    extra_games.handle_text(message)
Muhim: handle_text() ni boshqa umumiy matn handlerlaridan OLDIN chaqiring.
"""
import random
import logging
from core import bot, run, set_state, get_state, clear, add_score, esc, ikb

POINTS = 10

def _words():
    rows = run("SELECT word, tr FROM words WHERE lang IN ('Ingliz','English') ORDER BY word", fetch="all")
    return [(str(r["word"]), str(r["tr"])) for r in rows if r["word"] and r["tr"]]

def show_games(chat_id):
    kb = ikb([
        [("🔤 So'z yasash", "xg:scramble"), ("🔎 So'z topish", "xg:search")],
        [("🔗 Tarjimalarni moslashtirish", "xg:match"), ("🧠 Xotira o'yini", "xg:memory")],
        [("🇬🇧 Ingliz tili testi", "xg:quiz"), ("🔢 Sonni topish", "xg:number")],
        [("⬅️ Menyu", "xg:close")]
    ])
    bot.send_message(chat_id, "🎮 <b>Qo'shimcha o'yinlar</b>\nO'yinni tanlang:", reply_markup=kb)

def _start_scramble(chat_id, tg_id):
    words = _words()
    if not words:
        bot.send_message(chat_id, "Inglizcha so'zlar bazasi hozircha bo'sh.")
        return
    word, tr = random.choice(words)
    if len(word) < 3:
        return _start_scramble(chat_id, tg_id)
    letters = list(word.upper())
    random.shuffle(letters)
    while "".join(letters).lower() == word.lower():
        random.shuffle(letters)
    set_state(tg_id, "xg_scramble", {"answer": word.lower(), "tr": tr})
    bot.send_message(chat_id, f"🔤 Harflarni to'g'ri tartibga keltiring:\n\n<b>{'  '.join(letters)}</b>\n\nMa'nosi: {esc(tr)}\nJavobni yozing.")

def _start_search(chat_id, tg_id):
    words = _words()
    if not words:
        bot.send_message(chat_id, "Inglizcha so'zlar bazasi hozircha bo'sh.")
        return
    word, tr = random.choice([x for x in words if len(x[0]) >= 3] or words)
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    grid = [[random.choice(alphabet) for _ in range(7)] for _ in range(7)]
    word = word.upper()[:7]
    row = random.randrange(7)
    col = random.randrange(8-len(word))
    for i, ch in enumerate(word):
        grid[row][col+i] = ch
    display = "\n".join(" ".join(line) for line in grid)
    set_state(tg_id, "xg_search", {"answer": word.lower(), "tr": tr})
    bot.send_message(chat_id, f"🔎 Jadval ichidan so'zni toping. Harflar chapdan o'ngga joylashgan.\n\n<pre>{display}</pre>\nMa'nosi: <b>{esc(tr)}</b>\nTopgan so'zingizni yozing.")

def _start_match(chat_id, tg_id):
    words = _words()
    if len(words) < 4:
        bot.send_message(chat_id, "Moslashtirish uchun kamida 4 ta inglizcha so'z kerak.")
        return
    chosen = random.sample(words, 4)
    order = list(range(4))
    random.shuffle(order)
    lines = [f"{i+1}. {esc(chosen[i][0])}" for i in range(4)]
    lines += ["", "Tarjimalar:"]
    lines += [f"{'ABCD'[j]}. {esc(chosen[i][1])}" for j, i in enumerate(order)]
    set_state(tg_id, "xg_match", {"pairs": [chosen[i][1].lower() for i in range(4)], "order": order})
    kb = ikb([[(f"{i+1} - {'ABCD'[j]}", f"xg:pair:{i+1}:{'ABCD'[j]}")] for i, j in enumerate(range(4))])
    bot.send_message(chat_id, "🔗 Inglizcha so'zlarni tarjimalari bilan moslang.\n\n" + "\n".join(lines) +
                     "\n\nJavobni 1-A ko'rinishida yuboring.")

def _start_memory(chat_id, tg_id):
    words = _words()
    if len(words) < 4:
        bot.send_message(chat_id, "Xotira o'yini uchun so'zlar yetarli emas.")
        return
    chosen = random.sample(words, 4)
    set_state(tg_id, "xg_memory", {"items": chosen, "step": "show"})
    bot.send_message(chat_id, "🧠 15 soniya ichida ushbu so'zlarni eslab qoling:\n\n" +
                     "\n".join(f"• {w} — {tr}" for w, tr in chosen) +
                     "\n\nTayyor bo'lgach, /memoryhide buyrug'ini yuboring.")

def _start_quiz(chat_id, tg_id):
    row = run("SELECT id,q,a,b,c,d,correct FROM questions WHERE subject='Ingliz tili' ORDER BY RANDOM() LIMIT 1", fetch="one")
    if not row:
        bot.send_message(chat_id, "Ingliz tili test savollari topilmadi.")
        return
    set_state(tg_id, "xg_quiz", {"correct": int(row["correct"]), "qid": int(row["id"])})
    buttons = []
    for i, key in enumerate(("a","b","c","d"), 1):
        buttons.append([(f"{'ABCD'[i-1]}) {row[key]}", f"xg:answer:{i}")])
    bot.send_message(chat_id, f"🇬🇧 {esc(row['q'])}", reply_markup=ikb(buttons))

def _start_number(chat_id, tg_id):
    n = random.randint(1, 30)
    set_state(tg_id, "xg_number", {"answer": n, "tries": 0})
    bot.send_message(chat_id, "🔢 1 dan 30 gacha son o'yladim. Toping!")

def handle_callback(call):
    """True qaytarsa callback shu modul tomonidan bajarilgan."""
    try:
        data = (call.data or "").split(":")
        if not data or data[0] != "xg":
            return False
        action = data[1] if len(data) > 1 else ""
        chat_id, tg_id = call.message.chat.id, call.from_user.id
        if action == "close":
            bot.answer_callback_query(call.id)
            bot.send_message(chat_id, "Asosiy menyuga qaytishingiz mumkin.")
        elif action == "scramble":
            bot.answer_callback_query(call.id); _start_scramble(chat_id, tg_id)
        elif action == "search":
            bot.answer_callback_query(call.id); _start_search(chat_id, tg_id)
        elif action == "match":
            bot.answer_callback_query(call.id); _start_match(chat_id, tg_id)
        elif action == "memory":
            bot.answer_callback_query(call.id); _start_memory(chat_id, tg_id)
        elif action == "quiz":
            bot.answer_callback_query(call.id); _start_quiz(chat_id, tg_id)
        elif action == "number":
            bot.answer_callback_query(call.id); _start_number(chat_id, tg_id)
        elif action == "answer":
            state, payload = get_state(tg_id)
            if state != "xg_quiz":
                bot.answer_callback_query(call.id, "Test muddati tugagan."); return True
            selected = int(data[2])
            clear(tg_id)
            if selected == payload["correct"]:
                add_score(tg_id, POINTS)
                bot.answer_callback_query(call.id, "To'g'ri! +10 ball")
                bot.send_message(chat_id, "✅ Barakalla! +10 ball.")
            else:
                bot.answer_callback_query(call.id, "Noto'g'ri javob.")
                bot.send_message(chat_id, f"❌ To'g'ri javob: {'ABCD'[payload['correct']-1]}")
        return True
    except Exception:
        logging.exception("extra_games callback error")
        try: bot.answer_callback_query(call.id, "Xatolik yuz berdi.")
        except Exception: pass
        return True

def handle_text(message):
    """O'yin javoblarini tekshiradi. True - xabar shu modulga tegishli."""
    tg_id, chat_id = message.from_user.id, message.chat.id
    state, payload = get_state(tg_id)
    text = (message.text or "").strip()
    if state == "xg_scramble":
        if text.lower() == str(payload["answer"]).lower():
            add_score(tg_id, POINTS); clear(tg_id)
            bot.send_message(chat_id, "✅ To'g'ri! +10 ball. Yana o'ynash uchun /games")
        else:
            bot.send_message(chat_id, "❌ Hali to'g'ri emas. Yana urinib ko'ring yoki /games bilan chiqishingiz mumkin.")
        return True
    if state == "xg_search":
        if text.lower() == str(payload["answer"]).lower():
            add_score(tg_id, POINTS); clear(tg_id)
            bot.send_message(chat_id, "🎉 So'zni topdingiz! +10 ball. /games")
        else:
            bot.send_message(chat_id, "Yana urinib ko'ring. So'z chapdan o'ngga yashirilgan.")
        return True
    if state == "xg_number":
        if not text.isdigit():
            bot.send_message(chat_id, "Iltimos, faqat son yuboring.")
            return True
        guess = int(text); answer = int(payload["answer"])
        if guess == answer:
            add_score(tg_id, POINTS); clear(tg_id)
            bot.send_message(chat_id, "🎉 Topdingiz! +10 ball. /games")
        elif guess < answer:
            payload["tries"] += 1; set_state(tg_id, state, payload)
            bot.send_message(chat_id, "Kattaroq son!")
        else:
            payload["tries"] += 1; set_state(tg_id, state, payload)
            bot.send_message(chat_id, "Kichikroq son!")
        return True
    if state == "xg_match":
        # Javob formati: 1-A, 2-C, 3-B, 4-D
        try:
            pairs = [x.strip().upper() for x in text.split(",")]
            order = payload["order"]
            correct = 0
            for item in pairs:
                left, right = [x.strip() for x in item.split("-")]
                li = int(left)-1
                ri = ord(right)-ord("A")
                if 0 <= li < 4 and 0 <= ri < 4 and order[ri] == li:
                    correct += 1
            clear(tg_id)
            score = correct * 3
            if score: add_score(tg_id, score)
            bot.send_message(chat_id, f"Natija: 4 tadan {correct} ta to'g'ri. +{score} ball.")
        except Exception:
            bot.send_message(chat_id, "Javobni masalan 1-A, 2-B, 3-C, 4-D shaklida yuboring.")
        return True
    if state == "xg_memory":
        items = payload.get("items", [])
        expected = sorted(w.lower() for w, _ in items)
        actual = sorted(x.strip().lower() for x in text.split(","))
        if actual == expected:
            add_score(tg_id, 20); clear(tg_id)
            bot.send_message(chat_id, "🧠 Ajoyib xotira! +20 ball.")
        else:
            bot.send_message(chat_id, "So'zlarni vergul bilan ajratib, inglizcha yozing. Masalan: apple, book, water, house")
        return True
    return False
