# -*- coding: utf-8 -*-
"""
IBRAT BOT - Ibrat Akademiya uslubidagi o'quv Telegram boti
Ishga tushirish: python bot.py
Kutubxonalar: pip install -r requirements.txt
"""
from core import *
import games
import extra_games
import extra_admin

# ============ RO'YXATDAN O'TISH ============
REG_Q = {"reg_name": "👤 Ismingizni yozing:", "reg_last": "👤 Familyangizni yozing:", "reg_age": "🎂 Yoshingizni yozing (raqam bilan):"}


def begin_reg(tg):
    set_state(tg, "reg_name")
    bot.send_message(tg, "👋 Xush kelibsiz! Botdan foydalanish uchun ro'yxatdan o'ting.\n\n" + REG_Q["reg_name"],
                     reply_markup=types.ReplyKeyboardRemove())


def reg_step(m, st):
    tg = m.from_user.id
    t = (m.text or "").strip()
    if st in ("reg_name", "reg_last"):
        if len(t) < 2 or len(t) > 30 or any(ch.isdigit() for ch in t):
            return bot.send_message(tg, "❗ Iltimos, to'g'ri matn kiriting (raqamsiz, 2-30 belgi).")
        if st == "reg_name":
            run("UPDATE users SET first_name=? WHERE tg_id=?", (t.title(), tg))
            set_state(tg, "reg_last")
            return bot.send_message(tg, REG_Q["reg_last"])
        run("UPDATE users SET last_name=? WHERE tg_id=?", (t.title(), tg))
        set_state(tg, "reg_age")
        return bot.send_message(tg, REG_Q["reg_age"])
    if not t.isdigit() or not (5 <= int(t) <= 100):
        return bot.send_message(tg, "❗ Yoshingizni 5 dan 100 gacha raqam bilan yozing.")
    run("UPDATE users SET age=?, registered=1 WHERE tg_id=?", (int(t), tg))
    clear(tg)
    pts = int(get("pts_reg", "50"))
    add_score(tg, pts)
    u = user(tg)
    bot.send_message(tg, f"✅ Ro'yxatdan o'tdingiz!\n🆔 Sizning ID: <b>{u['id']}</b>\n🎁 Sovg'a: +{pts} ball",
                     reply_markup=menu(tg))
    uname = ("@" + u["username"]) if u["username"] else "-"
    info = (f"🆕 <b>Yangi foydalanuvchi</b>\n🆔 ID: {u['id']}\n👤 {esc(u['first_name'])} {esc(u['last_name'])}\n"
            f"🎂 Yosh: {u['age']}\n📎 {esc(uname)}\n🔢 Telegram ID: <code>{tg}</code>")
    for a in ADMIN_IDS:
        try:
            bot.send_message(a, info)
        except Exception:
            pass


# ============ REYTING / PROFIL ============
def rank_of(tg):
    u = user(tg)
    return run("SELECT COUNT(*)+1 c FROM users WHERE registered=1 AND banned=0 AND score>?", (u["score"],), "one")["c"]


def show_top(tg):
    rows = run("SELECT first_name,last_name,score FROM users WHERE registered=1 AND banned=0 ORDER BY score DESC, id ASC LIMIT 100", fetch="all")
    if not rows:
        return bot.send_message(tg, "Hozircha reyting bo'sh.")
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = [f"{medals.get(i, str(i) + '.')} {esc(r['first_name'])} {esc((r['last_name'] or '')[:1])}. — <b>{r['score']}</b>" for i, r in enumerate(rows, 1)]
    for i in range(0, len(lines), 50):
        head = "🏆 <b>TOP 100 reyting</b>\n\n" if i == 0 else ""
        bot.send_message(tg, head + "\n".join(lines[i:i + 50]))
    bot.send_message(tg, f"📍 Sizning o'rningiz: <b>{rank_of(tg)}</b> | Ball: <b>{user(tg)['score']}</b>")


def show_profile(tg):
    u = user(tg)
    sub = "Cheklovsiz (obuna talab qilinmaydi)" if get("sub_required") != "1" else (
        f"✅ {u['sub_until']} gacha" if has_sub(u) else "❌ Obuna yo'q")
    bot.send_message(tg, f"👤 <b>Profil</b>\n\n🆔 ID: <b>{u['id']}</b>\n📛 {esc(u['first_name'])} {esc(u['last_name'])}\n"
                         f"🎂 Yosh: {u['age']}\n⭐ Ball: <b>{u['score']}</b>\n🏆 O'rin: <b>{rank_of(tg)}</b>\n💎 Obuna: {sub}")


# ============ OBUNA ============
def show_sub(tg):
    u = user(tg)
    if get("sub_required") != "1":
        return bot.send_message(tg, "💎 Hozircha barcha bo'limlar bepul! Obuna talab qilinmaydi.")
    status = f"✅ Faol: {u['sub_until']} gacha" if has_sub(u) else "❌ Faol emas"
    bot.send_message(tg, f"💎 <b>Obuna</b>\n\nHolat: {status}\n💰 Narxi: <b>{esc(get('price'))} so'm</b> / {esc(get('days'))} kun\n\n"
                         f"{esc(get('card'))}\n\nTo'lovni qilib, chekni yuboring 👇",
                     reply_markup=ikb([[("💳 To'lov qildim", "pay:go")]]))


def need_sub(tg):
    bot.send_message(tg, "🔒 Bu bo'lim faqat obunachilar uchun. 💎 Obuna bo'limiga o'ting.")


# ============ DARSLAR / TILLAR ============
def lesson_cats():
    return [r["category"] for r in run("SELECT DISTINCT category FROM lessons ORDER BY category", fetch="all")]


def show_lessons(tg):
    cats = lesson_cats()
    if not cats:
        return bot.send_message(tg, "Hozircha darslar yo'q.")
    bot.send_message(tg, "📚 <b>Bo'limni tanlang:</b>", reply_markup=ikb([[(c, f"les:cat:{i}")] for i, c in enumerate(cats)]))


def show_langs(tg):
    ls = lang_list()
    if not ls:
        return bot.send_message(tg, "Hozircha tillar yo'q.")
    bot.send_message(tg, "🌍 <b>Tilni tanlang:</b>", reply_markup=ikb([[(f"🌐 {l}", f"lg:menu:{i}")] for i, l in enumerate(ls)]))


# ============ ADMIN PANEL ============
def admin_kb():
    on = get("sub_required") == "1"
    rs = get("restore") == "1"
    return ikb([
        [("📊 Statistika", "adm:stats"), ("👥 Foydalanuvchilar", "adm:users")],
        [("🔍 Qidirish", "adm:find"), ("📢 Xabar yuborish", "adm:bcast")],
        [(f"💎 Obuna tizimi: {'YOQIQ ✅' if on else 'OCHIQ ❌'}", "adm:subtog")],
        [("💰 Narx", "adm:set:price"), ("📆 Kunlar", "adm:set:days"), ("💳 Karta", "adm:set:card")],
        [("➕ Obuna berish/olish", "adm:give"), ("⭐ Ball berish", "adm:pts")],
        [("📚 Dars qo'shish", "adm:ladd"), ("🗑 Darslar", "adm:les")],
        [("🌍 So'z qo'shish", "adm:wadd"), ("🧠 Savol qo'shish", "adm:qadd")],
        [("➕ Yangi bo'lim (tugma)", "adm:sadd"), ("🗑 Bo'limlar", "adm:sec")],
        [("🎯 To'g'ri javob bali", "adm:set:pts_correct"), ("🎁 Kunlik bonus bali", "adm:set:pts_daily")],
        [(f"🔄 Qayta ishga tushganda xabar: {'YOQIQ' if rs else 'OCHIQ'}", "adm:restore")],
        [("📥 Foydalanuvchilar CSV", "adm:csv")],
    ])


SET_PROMPTS = {"price": "💰 Obuna narxini yozing (faqat raqam, so'mda):", "days": "📆 Obuna necha kun bo'lsin? (raqam):",
               "card": "💳 To'lov uchun karta/rekvizit matnini yozing:", "pts_correct": "🎯 To'g'ri javob uchun ball (raqam):",
               "pts_daily": "🎁 Kunlik bonus bali (raqam):"}


def user_card(u):
    uname = ("@" + u["username"]) if u["username"] else "-"
    sub = u["sub_until"] if u["sub_until"] and u["sub_until"] > now_s() else "yo'q"
    txt = (f"👤 <b>{esc(u['first_name'])} {esc(u['last_name'])}</b>\n🆔 ID: {u['id']} | TG: <code>{u['tg_id']}</code>\n"
           f"🎂 {u['age']} yosh | ⭐ {u['score']} ball\n📎 {esc(uname)}\n💎 Obuna: {sub}\n🚫 Ban: {'ha' if u['banned'] else 'yoq'}")
    kb = ikb([[("🚫 Ban" if not u["banned"] else "✅ Bandan chiqarish", f"adm:u:{'ban' if not u['banned'] else 'unban'}:{u['id']}")],
              [("➕ 30 kun obuna", f"adm:u:sub30:{u['id']}"), ("➖ Obunani olish", f"adm:u:sub0:{u['id']}")]])
    return txt, kb


def do_broadcast(admin, m, ids):
    ok = fail = 0
    for i in ids:
        try:
            bot.copy_message(i, m.chat.id, m.message_id)
            ok += 1
        except Exception:
            fail += 1
        time.sleep(0.05)
    bot.send_message(admin, f"📢 Yuborildi: {ok} ta\n❌ Xato: {fail} ta")


def admin_state(m, st, data):
    tg = m.from_user.id
    t = (m.text or "").strip()
    if t == CANCEL:
        clear(tg)
        return bot.send_message(tg, "Bekor qilindi.", reply_markup=menu(tg))
    if st == "a_bcast":
        clear(tg)
        ids = [r["tg_id"] for r in run("SELECT tg_id FROM users WHERE banned=0", fetch="all")]
        bot.send_message(tg, f"📤 {len(ids)} ta foydalanuvchiga yuborilmoqda...", reply_markup=menu(tg))
        threading.Thread(target=do_broadcast, args=(tg, m, ids), daemon=True).start()
    elif st == "a_find":
        u = uget(t)
        clear(tg)
        if not u:
            return bot.send_message(tg, "❌ Topilmadi.", reply_markup=menu(tg))
        txt, kb = user_card(u)
        bot.send_message(tg, txt, reply_markup=kb)
        bot.send_message(tg, "Tayyor.", reply_markup=menu(tg))
    elif st == "a_give":
        p = t.split()
        u = uget(p[0]) if len(p) == 2 else None
        if not u or not p[1].lstrip("-").isdigit():
            return bot.send_message(tg, "❗ Format: <code>ID kun</code> (kun 0 bo'lsa obuna olinadi)")
        new = give_sub(u, int(p[1]))
        clear(tg)
        bot.send_message(tg, f"✅ Bajarildi. Obuna: {new or 'olib tashlandi'}", reply_markup=menu(tg))
        if new:
            try:
                bot.send_message(u["tg_id"], f"💎 Obunangiz faollashtirildi: {new} gacha!")
            except Exception:
                pass
    elif st == "a_pts":
        p = t.split()
        u = uget(p[0]) if len(p) == 2 else None
        if not u or not p[1].lstrip("+-").isdigit():
            return bot.send_message(tg, "❗ Format: <code>ID +50</code> yoki <code>ID -20</code>")
        add_score(u["tg_id"], int(p[1]))
        clear(tg)
        bot.send_message(tg, "✅ Ball o'zgartirildi.", reply_markup=menu(tg))
    elif st == "a_set":
        key = data["key"]
        if key != "card" and not t.isdigit():
            return bot.send_message(tg, "❗ Faqat raqam yozing.")
        put(key, t)
        clear(tg)
        bot.send_message(tg, "✅ Saqlandi.", reply_markup=menu(tg))
    elif st == "a_addlesson":
        p = [x.strip() for x in t.split("|", 3)]
        if len(p) < 4 or p[2] not in ("0", "1"):
            return bot.send_message(tg, "❗ Format:\n<code>Kategoriya | Sarlavha | 0 yoki 1 | Matn</code>\n(1 = premium, 0 = bepul)")
        run("INSERT INTO lessons(category,title,premium,content) VALUES(?,?,?,?)", (p[0], p[1], int(p[2]), p[3]))
        clear(tg)
        bot.send_message(tg, "✅ Dars qo'shildi.", reply_markup=menu(tg))
    elif st == "a_addword":
        n = 0
        for line in t.splitlines():
            p = [x.strip() for x in line.split("|")]
            if len(p) == 3 and all(p):
                run("INSERT INTO words(lang,word,tr) VALUES(?,?,?)", tuple(p))
                n += 1
        clear(tg)
        bot.send_message(tg, f"✅ {n} ta so'z qo'shildi.", reply_markup=menu(tg))
    elif st == "a_addq":
        n = 0
        for line in t.splitlines():
            p = [x.strip() for x in line.split("|")]
            if len(p) in (6, 7) and p[5] in ("1", "2", "3", "4"):
                subj = p[6] if len(p) == 7 and p[6] else "Umumiy"
                run("INSERT INTO questions(q,a,b,c,d,correct,subject) VALUES(?,?,?,?,?,?,?)", (*p[:5], int(p[5]), subj))
                n += 1
        clear(tg)
        bot.send_message(tg, f"✅ {n} ta savol qo'shildi.", reply_markup=menu(tg))
    elif st == "a_addsec_title":
        if not t or len(t) > 30:
            return bot.send_message(tg, "❗ Tugma nomi 1-30 belgi bo'lsin.")
        set_state(tg, "a_addsec_body", {"title": t})
        bot.send_message(tg, "Endi bo'lim ichidagi kontentni yuboring (matn, rasm, video yoki fayl):")
    elif st == "a_addsec_body":
        fid, ft, content = None, "text", m.text or m.caption or ""
        if m.content_type == "photo":
            fid, ft = m.photo[-1].file_id, "photo"
        elif m.content_type == "video":
            fid, ft = m.video.file_id, "video"
        elif m.content_type == "document":
            fid, ft = m.document.file_id, "document"
        run("INSERT INTO sections(title,content,file_id,ftype) VALUES(?,?,?,?)", (data["title"], content, fid, ft))
        clear(tg)
        bot.send_message(tg, "✅ Yangi bo'lim qo'shildi!", reply_markup=menu(tg))


def adm_route(c, tg, d):
    a = d[1]
    chat = c.message.chat.id
    if a == "stats":
        q = lambda s, p=(): run(s, p, "one")[0]
        today = datetime.now().strftime("%Y-%m-%d")
        bot.send_message(chat, "📊 <b>Statistika</b>\n\n"
                               f"👥 Jami: {q('SELECT COUNT(*) FROM users')}\n✅ Ro'yxatdan o'tgan: {q('SELECT COUNT(*) FROM users WHERE registered=1')}\n"
                               f"🆕 Bugun qo'shilgan: {q('SELECT COUNT(*) FROM users WHERE joined LIKE ?', (today + '%',))}\n"
                               f"💎 Faol obunachi: {q('SELECT COUNT(*) FROM users WHERE sub_until>?', (now_s(),))}\n"
                               f"🚫 Banlangan: {q('SELECT COUNT(*) FROM users WHERE banned=1')}\n"
                               f"📚 Darslar: {q('SELECT COUNT(*) FROM lessons')} | 🌍 So'zlar: {q('SELECT COUNT(*) FROM words')} | 🧠 Savollar: {q('SELECT COUNT(*) FROM questions')}")
    elif a == "users":
        rows = run("SELECT * FROM users WHERE registered=1 ORDER BY id DESC LIMIT 25", fetch="all")
        txt = "👥 <b>Oxirgi 25 foydalanuvchi</b>\n\n" + "\n".join(
            f"{r['id']} — {esc(r['first_name'])} {esc(r['last_name'])}, {r['age']}y, ⭐{r['score']}" for r in rows)
        bot.send_message(chat, txt)
    elif a == "find":
        set_state(tg, "a_find"); bot.send_message(chat, "🔍 Foydalanuvchi ID (bot ID yoki Telegram ID) yozing:", reply_markup=cancel_kb())
    elif a == "bcast":
        set_state(tg, "a_bcast"); bot.send_message(chat, "📢 Hammaga yuboriladigan xabarni yuboring (matn/rasm/video):", reply_markup=cancel_kb())
    elif a == "subtog":
        put("sub_required", "0" if get("sub_required") == "1" else "1")
        bot.edit_message_reply_markup(chat, c.message.message_id, reply_markup=admin_kb())
    elif a == "restore":
        put("restore", "0" if get("restore") == "1" else "1")
        bot.edit_message_reply_markup(chat, c.message.message_id, reply_markup=admin_kb())
    elif a == "set":
        set_state(tg, "a_set", {"key": d[2]}); bot.send_message(chat, SET_PROMPTS[d[2]], reply_markup=cancel_kb())
    elif a == "give":
        set_state(tg, "a_give"); bot.send_message(chat, "Format: <code>ID kun</code>\nMasalan: <code>1001 30</code> (0 = obunani olish)", reply_markup=cancel_kb())
    elif a == "pts":
        set_state(tg, "a_pts"); bot.send_message(chat, "Format: <code>ID +50</code> yoki <code>ID -20</code>", reply_markup=cancel_kb())
    elif a == "csv":
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["ID", "TelegramID", "Ism", "Familya", "Yosh", "Ball", "Obuna", "Username"])
        for r in run("SELECT * FROM users WHERE registered=1", fetch="all"):
            w.writerow([r["id"], r["tg_id"], r["first_name"], r["last_name"], r["age"], r["score"], r["sub_until"], r["username"]])
        f = io.BytesIO(out.getvalue().encode("utf-8-sig"))
        f.name = "users.csv"
        bot.send_document(chat, f)
    elif a == "ladd":
        set_state(tg, "a_addlesson")
        bot.send_message(chat, "Format:\n<code>Kategoriya | Sarlavha | 0 yoki 1 | Matn</code>\n1 = premium, 0 = bepul", reply_markup=cancel_kb())
    elif a == "les":
        rows = run("SELECT id,title FROM lessons ORDER BY id DESC LIMIT 40", fetch="all")
        bot.send_message(chat, "🗑 O'chirish uchun darsni tanlang:", reply_markup=ikb([[(r["title"][:40], f"adm:ldel:{r['id']}")] for r in rows]))
    elif a == "ldel":
        run("DELETE FROM lessons WHERE id=?", (int(d[2]),)); bot.send_message(chat, "🗑 O'chirildi.")
    elif a == "wadd":
        set_state(tg, "a_addword"); bot.send_message(chat, "Har qatorda bitta so'z:\n<code>Til | So'z | Tarjima</code>\nMasalan:\n<code>Ingliz | cat | mushuk</code>", reply_markup=cancel_kb())
    elif a == "qadd":
        set_state(tg, "a_addq"); bot.send_message(chat, "Har qatorda bitta savol:\n<code>Savol | A | B | C | D | to'g'ri(1-4) | Fan</code>\n(Fan ixtiyoriy: Geografiya, Tarix, ...)", reply_markup=cancel_kb())
    elif a == "sadd":
        set_state(tg, "a_addsec_title"); bot.send_message(chat, "Menyudagi yangi tugma nomini yozing:", reply_markup=cancel_kb())
    elif a == "sec":
        rows = run("SELECT id,title FROM sections", fetch="all")
        if not rows:
            return bot.send_message(chat, "Qo'shimcha bo'limlar yo'q.")
        bot.send_message(chat, "🗑 O'chirish uchun tanlang:", reply_markup=ikb([[(r["title"], f"adm:sdel:{r['id']}")] for r in rows]))
    elif a == "sdel":
        run("DELETE FROM sections WHERE id=?", (int(d[2]),)); bot.send_message(chat, "🗑 O'chirildi.", reply_markup=menu(tg))
    elif a == "u":
        u = run("SELECT * FROM users WHERE id=?", (int(d[3]),), "one")
        if not u:
            return
        if d[2] == "ban":
            run("UPDATE users SET banned=1 WHERE id=?", (u["id"],))
        elif d[2] == "unban":
            run("UPDATE users SET banned=0 WHERE id=?", (u["id"],))
        elif d[2] == "sub30":
            give_sub(u, 30)
        elif d[2] == "sub0":
            give_sub(u, 0)
        txt, kb = user_card(user(u["tg_id"]))
        bot.edit_message_text(txt, chat, c.message.message_id, reply_markup=kb)


# ============ CALLBACK ============
@bot.callback_query_handler(func=lambda c: True)
def cb(c):
    tg = c.from_user.id
    u = user(tg)
    if not u or u["banned"]:
        return bot.answer_callback_query(c.id)
    d = c.data.split(":")
    chat = c.message.chat.id
    # Qo'shimcha admin va ingliz tili o'yinlari callbacklari
    if extra_admin.handle_callback(c):
        return
    if extra_games.handle_callback(c):
        return
    try:
        if d[0] == "adm" and is_admin(tg):
            adm_route(c, tg, d)
        elif d[0] == "les":
            if d[1] == "cat":
                cats = lesson_cats()
                rows = run("SELECT id,title,premium FROM lessons WHERE category=? ORDER BY id", (cats[int(d[2])],), "all")
                bot.send_message(chat, f"📂 <b>{esc(cats[int(d[2])])}</b>",
                                 reply_markup=ikb([[(("🔒 " if r["premium"] else "📄 ") + r["title"][:40], f"les:open:{r['id']}")] for r in rows]))
            elif d[1] == "open":
                r = run("SELECT * FROM lessons WHERE id=?", (int(d[2]),), "one")
                if r["premium"] and not has_sub(u):
                    need_sub(tg)
                else:
                    safe_send(chat, f"📖 <b>{esc(r['title'])}</b>\n\n{r['content'][:3900]}")
        elif d[0] == "lg":
            if not has_sub(u):
                need_sub(tg)
            else:
                i = int(d[2]); ls = lang_list()
                if d[1] == "menu":
                    bot.send_message(chat, f"🌐 <b>{esc(ls[i])}</b>", reply_markup=ikb([[("📖 So'zlar", f"lg:list:{i}"), ("🧠 Test", f"lg:quiz:{i}")]]))
                elif d[1] == "list":
                    ws = run("SELECT word,tr FROM words WHERE lang=? ORDER BY id LIMIT 60", (ls[i],), "all")
                    bot.send_message(chat, f"📖 <b>{esc(ls[i])}</b>\n\n" + "\n".join(f"• {esc(w['word'])} — {esc(w['tr'])}" for w in ws))
                else:
                    games.quiz.send_quiz(chat, tg, "word", str(i))
        elif d[0] in ("gm", "ans", "nx"):
            games.route(c, tg, u, d)
        elif d[0] == "pay":
            if d[1] == "go":
                set_state(tg, "pay_wait")
                bot.send_message(chat, "📸 To'lov chekini rasm sifatida yuboring:", reply_markup=cancel_kb())
            elif is_admin(tg):
                t_u = user(int(d[2]))
                if d[1] == "ok":
                    new = give_sub(t_u, int(get("days", "30")))
                    bot.send_message(t_u["tg_id"], f"✅ To'lov tasdiqlandi! Obuna {new} gacha faol.")
                    bot.edit_message_caption((c.message.caption or "") + "\n\n✅ TASDIQLANDI", chat, c.message.message_id)
                else:
                    bot.send_message(t_u["tg_id"], "❌ To'lovingiz rad etildi. Savol bo'lsa adminga murojaat qiling.")
                    bot.edit_message_caption((c.message.caption or "") + "\n\n❌ RAD ETILDI", chat, c.message.message_id)
    except Exception as e:
        logging.exception(e)
    try:
        bot.answer_callback_query(c.id)
    except Exception:
        pass


# ============ XABARLAR ============
@bot.message_handler(commands=["start"])
def cmd_start(m):
    tg = m.from_user.id
    if not user(tg):
        run("INSERT INTO users(tg_id,username,joined) VALUES(?,?,?)", (tg, m.from_user.username or "", now_s()))
    else:
        run("UPDATE users SET username=? WHERE tg_id=?", (m.from_user.username or "", tg))
    u = user(tg)
    if u["banned"]:
        return bot.send_message(tg, "⛔ Siz bloklangansiz.")
    if u["registered"]:
        clear(tg)
        bot.send_message(tg, f"👋 Salom, <b>{esc(u['first_name'])}</b>! Bo'limni tanlang 👇", reply_markup=menu(tg))
    else:
        begin_reg(tg)


@bot.message_handler(commands=["admin"])
def cmd_admin(m):
    if is_admin(m.from_user.id):
        bot.send_message(m.chat.id, "🛠 <b>Admin panel</b>", reply_markup=admin_kb())


@bot.message_handler(commands=["games"])
def cmd_games(m):
    extra_games.show_games(m.chat.id)



@bot.message_handler(content_types=["text", "photo", "video", "document"])
def on_msg(m):
    tg = m.from_user.id
    u = user(tg)
    if not u:
        return cmd_start(m)
    if u["banned"]:
        return
    st, data = get_state(tg)
    t = (m.text or "").strip()
    # Qo'shimcha admin/o'yin matn javoblarini umumiy handlerdan oldin tekshirish
    if extra_admin.handle_text(m):
        return
    if extra_games.handle_text(m):
        return
    if st.startswith("reg_"):
        return reg_step(m, st)
    if not u["registered"]:
        return begin_reg(tg)
    secs = {s["title"]: s for s in run("SELECT * FROM sections", fetch="all")}
    if st and (t in BTN.values() or t in secs or t == CANCEL):
        if t == CANCEL:
            clear(tg)
            return bot.send_message(tg, "Bekor qilindi.", reply_markup=menu(tg))
        clear(tg)
        st = ""
    if st == "pay_wait":
        if m.content_type not in ("photo", "document"):
            return bot.send_message(tg, "❗ Chekni rasm sifatida yuboring.")
        clear(tg)
        cap = f"💳 To'lov cheki\n🆔 {u['id']} | {u['first_name']} {u['last_name']}\n💰 {get('price')} so'm / {get('days')} kun"
        for a in ADMIN_IDS:
            try:
                bot.copy_message(a, tg, m.message_id, caption=cap,
                                 reply_markup=ikb([[("✅ Tasdiqlash", f"pay:ok:{tg}"), ("❌ Rad etish", f"pay:no:{tg}")]]))
            except Exception:
                pass
        return bot.send_message(tg, "⏳ Chek adminga yuborildi. Tez orada javob beramiz.", reply_markup=menu(tg))
    if st.startswith("a_") and is_admin(tg):
        return admin_state(m, st, data)
    if st in ("guess", "gm_wordle", "gm_code"):
        return games.on_state(m, st, data)
    if t == BTN["les"]:
        show_lessons(tg)
    elif t == BTN["lang"]:
        show_langs(tg) if has_sub(u) else need_sub(tg)
    elif t == BTN["game"]:
        games.panel(tg)
        extra_games.show_games(tg)
    elif t == BTN["top"]:
        show_top(tg)
    elif t == BTN["me"]:
        show_profile(tg)
    elif t == BTN["sub"]:
        show_sub(tg)
    elif t == BTN["help"]:
        bot.send_message(tg, "ℹ️ <b>Yordam</b>\n\n📚 Darslar — o'quv materiallari\n🌍 Tillar — so'z o'rganish va test\n🎮 O'yinlar — ball yig'ing\n"
                             "🏆 Reyting — TOP 100\n💎 Obuna — premium bo'limlar\n\nSavollar uchun admin bilan bog'lanishingiz mumkin.")
    elif t == BTN["adm"] and is_admin(tg):
        bot.send_message(tg, "🛠 <b>Admin panel</b>", reply_markup=admin_kb())
    elif t in secs:
        s = secs[t]
        c = s["content"] or ""
        try:
            if s["ftype"] == "photo":
                bot.send_photo(tg, s["file_id"], caption=c[:1000] or None)
            elif s["ftype"] == "video":
                bot.send_video(tg, s["file_id"], caption=c[:1000] or None)
            elif s["ftype"] == "document":
                bot.send_document(tg, s["file_id"], caption=c[:1000] or None)
            else:
                safe_send(tg, c[:4000] or "—")
        except Exception as e:
            logging.exception(e)
    else:
        if not games.on_other_text(m):
            bot.send_message(tg, "Quyidagi menyudan foydalaning 👇", reply_markup=menu(tg))


# ============ QAYTA ISHGA TUSHGANDA FOYDALANUVCHILARNI QAYTARISH ============
def restore_users():
    if get("restore") != "1":
        return
    time.sleep(2)
    for r in run("SELECT tg_id, registered FROM users WHERE banned=0", fetch="all"):
        tg = r["tg_id"]
        try:
            if r["registered"]:
                bot.send_message(tg, "✅ Bot qayta ishga tushdi! Davom etishingiz mumkin 👇", reply_markup=menu(tg))
            else:
                st, _ = get_state(tg)
                bot.send_message(tg, "👋 Ro'yxatdan o'tishni davom ettiring.\n\n" + REG_Q.get(st, REG_Q["reg_name"]))
                if st not in REG_Q:
                    set_state(tg, "reg_name")
        except Exception:
            pass
        time.sleep(0.05)


if __name__ == "__main__":
    init_db()
    try:
        bot.remove_webhook()
    except Exception:
        pass
    threading.Thread(target=restore_users, daemon=True).start()
    print("Bot ishga tushdi...")
    bot.infinity_polling(timeout=30, long_polling_timeout=30)
