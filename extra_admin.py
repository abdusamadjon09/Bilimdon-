# -*- coding: utf-8 -*-
"""
IBRAT BOT admin panelining qo'shimcha funksiyalari.
core.py dagi ADMIN_IDS, bot, run, is_admin, esc, ikb dan foydalanadi.

bot.py ga import:
    import extra_admin
Admin dispatcher:
    if message.text == '/admin': extra_admin.show_admin(message.chat.id, message.from_user.id); return
    if extra_admin.handle_text(message): return
Callback dispatcher:
    if extra_admin.handle_callback(call): return
Matn dispatcherida handle_text() ni boshqa umumiy handlerlardan oldin chaqiring.
"""
import logging
from core import bot, run, is_admin, esc, ikb

def show_admin(chat_id, tg_id):
    if not is_admin(tg_id):
        bot.send_message(chat_id, "⛔ Sizda admin huquqi yo'q.")
        return
    kb = ikb([
        [("📊 Statistika", "xa:stats"), ("👥 Foydalanuvchilar", "xa:users")],
        [("📚 So'z qo'shish", "xa:addword"), ("❓ Savol qo'shish", "xa:addq")],
        [("📢 Xabar yuborish", "xa:broadcast")],
        [("⬅️ Yopish", "xa:close")]
    ])
    bot.send_message(chat_id, "🛠 <b>Admin panel</b>\nKerakli bo'limni tanlang:", reply_markup=kb)

def handle_callback(call):
    try:
        data = (call.data or "").split(":")
        if not data or data[0] != "xa":
            return False
        tg = call.from_user.id
        chat = call.message.chat.id
        if not is_admin(tg):
            bot.answer_callback_query(call.id, "Ruxsat yo'q.", show_alert=True)
            return True
        action = data[1] if len(data) > 1 else ""
        if action == "stats":
            users = run("SELECT COUNT(*) c FROM users", fetch="one")["c"]
            banned = run("SELECT COUNT(*) c FROM users WHERE banned=1", fetch="one")["c"]
            words = run("SELECT COUNT(*) c FROM words", fetch="one")["c"]
            questions = run("SELECT COUNT(*) c FROM questions", fetch="one")["c"]
            bot.answer_callback_query(call.id)
            bot.send_message(chat, f"📊 <b>Bot statistikasi</b>\nFoydalanuvchilar: {users}\nBloklanganlar: {banned}\nSo'zlar: {words}\nSavollar: {questions}")
        elif action == "users":
            rows = run("SELECT tg_id,first_name,score FROM users ORDER BY id DESC LIMIT 15", fetch="all")
            lines = [f"• {esc(r['first_name'] or 'Ismsiz')} — ID: <code>{r['tg_id']}</code> — {r['score']} ball" for r in rows]
            bot.answer_callback_query(call.id)
            bot.send_message(chat, "👥 <b>Oxirgi foydalanuvchilar</b>\n" + ("\n".join(lines) if lines else "Hali foydalanuvchi yo'q."))
        elif action in ("addword", "addq", "broadcast"):
            prompts = {
                "addword": "So'zni quyidagi shaklda yuboring:\n<code>Ingliz|apple|olma</code>",
                "addq": "Savolni quyidagi shaklda yuboring:\n<code>Ingliz tili|She ___ a student?|is|are|am|be|1</code>",
                "broadcast": "Barcha foydalanuvchilarga yuboriladigan xabar matnini yuboring."
            }
            from core import set_state
            set_state(tg, "xa_" + action, {})
            bot.answer_callback_query(call.id)
            bot.send_message(chat, prompts[action])
        elif action == "close":
            bot.answer_callback_query(call.id, "Admin panel yopildi.")
        return True
    except Exception:
        logging.exception("extra_admin callback error")
        try: bot.answer_callback_query(call.id, "Xatolik yuz berdi.")
        except Exception: pass
        return True

def handle_text(message):
    tg, chat = message.from_user.id, message.chat.id
    from core import get_state, clear
    state, payload = get_state(tg)
    if not state.startswith("xa_"):
        return False
    if not is_admin(tg):
        clear(tg)
        bot.send_message(chat, "⛔ Admin huquqi yo'q.")
        return True
    text = (message.text or "").strip()
    try:
        if state == "xa_addword":
            p = [x.strip() for x in text.split("|")]
            if len(p) != 3 or not all(p):
                bot.send_message(chat, "Format: Ingliz|apple|olma")
                return True
            run("INSERT INTO words(lang,word,tr) VALUES(?,?,?)", (p[0], p[1], p[2]))
            clear(tg); bot.send_message(chat, "✅ So'z bazaga qo'shildi.")
        elif state == "xa_addq":
            p = [x.strip() for x in text.split("|")]
            if len(p) != 7 or not all(p) or p[-1] not in ("1","2","3","4"):
                bot.send_message(chat, "Format: Ingliz tili|Savol|A|B|C|D|1")
                return True
            run("INSERT INTO questions(subject,q,a,b,c,d,correct) VALUES(?,?,?,?,?,?,?)",
                (p[0], p[1], p[2], p[3], p[4], p[5], int(p[6])))
            clear(tg); bot.send_message(chat, "✅ Savol bazaga qo'shildi.")
        elif state == "xa_broadcast":
            clear(tg)
            rows = run("SELECT tg_id FROM users WHERE banned=0", fetch="all")
            sent = 0
            for row in rows:
                try:
                    bot.send_message(row["tg_id"], text)
                    sent += 1
                except Exception:
                    pass
            bot.send_message(chat, f"📢 Xabar {sent} ta foydalanuvchiga yuborildi.")
        return True
    except Exception:
        logging.exception("admin text error")
        bot.send_message(chat, "Xatolik yuz berdi. Kiritilgan ma'lumotni tekshiring.")
        return True
