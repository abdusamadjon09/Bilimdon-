# -*- coding: utf-8 -*-
"""Mafia o'yini (4-12 kishi). Hamma bot ichida (shaxsiy chatda) o'ynaydi, xonalar kod bilan."""
from core import *
from collections import Counter

ML = threading.RLock()
MF = {}   # kod -> xona
MU = {}   # tg -> kod
ROLE = {"mafia": "🕵️ Mafiya", "doc": "👨‍⚕️ Shifokor", "det": "🔎 Komissar", "civ": "👤 Tinch aholi"}
NIGHT_T, DAY_T = 60, 90
MIN_P, MAX_P = 4, 12

RULES = ("❓ <b>Mafia qoidalari</b>\n\n"
         "👤 Tinch aholi — mafiyani topib ovoz bilan chiqaradi.\n"
         "🕵️ Mafiya — har kecha bir kishini o'ldiradi.\n"
         "👨‍⚕️ Shifokor — har kecha bir kishini qutqaradi.\n"
         "🔎 Komissar — har kecha bir kishining mafiya yoki yo'qligini tekshiradi.\n\n"
         "🌙 Kechasi rollar o'z tanlovini qiladi, ☀️ kunduzi hamma muhokama qilib ovoz beradi "
         "(shunchaki xabar yozing — hamma ko'radi).\n"
         "Mafiya yo'qolsa — aholi yutadi. Mafiya soni qolganlarga teng bo'lsa — mafiya yutadi.\n"
         "G'alaba +30 ball, ishtirok +5 ball.")


def tell(tg, text, kb=None):
    try:
        bot.send_message(tg, text, reply_markup=kb)
    except Exception:
        pass


def nm(L, tg):
    return esc(L["names"].get(tg, str(tg)))


def all_tell(L, text, kb=None, only=None):
    for tg in (only if only is not None else L["players"]):
        tell(tg, text, kb)


def alive(L):
    return [t for t in L["players"] if t in L["alive"]]


def role_alive(L, role):
    return [t for t in alive(L) if L["roles"][t] == role]


def timer(L, secs, fn):
    L["tok"] = L.get("tok", 0) + 1
    tok = L["tok"]
    t = threading.Timer(secs, fn, (L["code"], tok))
    t.daemon = True
    t.start()


def targets_kb(L, prefix, exclude=()):
    rows = [[(nm_plain(L, t), f"gm:mf:{prefix}:{L['code']}:{t}")] for t in alive(L) if t not in exclude]
    return ikb(rows)


def nm_plain(L, tg):
    return L["names"].get(tg, str(tg))[:30]


# ---------- xona ----------
def new_code():
    while True:
        code = "M" + str(random.randint(1000, 9999))
        if code not in MF:
            return code


def lobby_kb(L):
    return ikb([[("▶️ Boshlash", f"gm:mf:start:{L['code']}")], [("🚪 Chiqish", f"gm:mf:leave:{L['code']}")]])


def create_room(tg):
    if tg in MU:
        return tell(tg, "Siz allaqachon mafiya xonasidasiz.")
    code = new_code()
    L = {"code": code, "host": tg, "players": [tg], "names": {tg: user(tg)["first_name"] or str(tg)},
         "phase": "lobby", "roles": {}, "alive": set(), "round": 0, "tok": 0, "act": {}, "votes": {}}
    MF[code] = L
    MU[tg] = code
    tell(tg, f"🕵️ <b>Mafia xonasi</b> yaratildi!\n\nKod: <b>{code}</b>\nDo'stlaringiz «🔑 Kod kiritish» orqali kirishadi yoki "
             f"«🌐 Ochiq xonalar»dan topadi.\nKamida {MIN_P} kishi kerak. Xonada yozgan xabaringiz hammaga yetadi.",
         lobby_kb(L))


def join_room(tg, code):
    L = MF.get(code)
    if not L or L["phase"] != "lobby":
        return tell(tg, "❌ Xona topilmadi yoki o'yin boshlangan.")
    if tg in MU:
        return tell(tg, "Siz allaqachon mafiya xonasidasiz.")
    if len(L["players"]) >= MAX_P:
        return tell(tg, "Xona to'lgan.")
    L["players"].append(tg)
    L["names"][tg] = user(tg)["first_name"] or str(tg)
    MU[tg] = code
    all_tell(L, f"➕ {nm(L, tg)} qo'shildi ({len(L['players'])}/{MAX_P})", only=[t for t in L["players"] if t != tg])
    tell(tg, f"✅ Xonaga qo'shildingiz (kod {code}). O'yinchilar: {len(L['players'])}\nBoshlovchi o'yinni boshlaguncha kuting.",
         ikb([[("🚪 Chiqish", f"gm:mf:leave:{code}")]]))


def join_code(tg, code):
    if code not in MF:
        return False
    with ML:
        join_room(tg, code)
    return True


def leave_room(tg, code):
    L = MF.get(code)
    if not L or L["phase"] != "lobby" or tg not in L["players"]:
        return
    L["players"].remove(tg)
    MU.pop(tg, None)
    tell(tg, "🚪 Xonadan chiqdingiz.", menu(tg))
    if not L["players"]:
        MF.pop(code, None)
        return
    all_tell(L, f"➖ {nm(L, tg)} chiqib ketdi ({len(L['players'])}/{MAX_P})")
    if L["host"] == tg:
        L["host"] = L["players"][0]
        tell(L["host"], "👑 Endi siz boshlovchisiz.", lobby_kb(L))


# ---------- o'yin boshlash ----------
def assign(L):
    ps = L["players"][:]
    random.shuffle(ps)
    n = len(ps)
    nm_ = 1 if n < 8 else 2 if n < 12 else 3
    roles = {t: "mafia" for t in ps[:nm_]}
    i = nm_
    if n >= 5:
        roles[ps[i]] = "doc"
        i += 1
    roles[ps[i]] = "det"
    i += 1
    for t in ps[i:]:
        roles[t] = "civ"
    return roles


def start_game(L):
    L["roles"] = assign(L)
    L["alive"] = set(L["players"])
    L["round"] = 0
    mafia = [t for t in L["players"] if L["roles"][t] == "mafia"]
    for t in L["players"]:
        r = L["roles"][t]
        extra = ""
        if r == "mafia":
            extra = "\nSizning sheriklaringiz: " + (", ".join(nm(L, x) for x in mafia if x != t) or "yo'q (yolg'iz)")
        tell(t, f"🎭 Sizning rolingiz: <b>{ROLE[r]}</b>{extra}")
    all_tell(L, f"🎮 O'yin boshlandi! Ishtirokchilar: {len(L['players'])}, mafiya: {len(mafia)}.")
    night_start(L)


# ---------- tun ----------
def night_start(L):
    L["phase"] = "night"
    L["round"] += 1
    L["act"] = {"k": {}, "d": None, "c": None}
    all_tell(L, f"🌙 <b>{L['round']}-kecha.</b> Shahar uxlaydi...")
    maf = role_alive(L, "mafia")
    for t in maf:
        tell(t, "🕵️ Kimni o'ldiramiz? (mafiya a'zolari o'zaro yozishishi mumkin)",
             targets_kb(L, "k", exclude=maf))
    for t in role_alive(L, "doc"):
        tell(t, "👨‍⚕️ Kimni qutqarasiz?", targets_kb(L, "d"))
    for t in role_alive(L, "det"):
        tell(t, "🔎 Kimni tekshirasiz?", targets_kb(L, "c", exclude=[t]))
    timer(L, NIGHT_T, night_timeout)


def night_timeout(code, tok):
    with ML:
        L = MF.get(code)
        if L and L["tok"] == tok and L["phase"] == "night":
            night_end(L)


def night_done(L):
    a = L["act"]
    maf = role_alive(L, "mafia")
    if any(t not in a["k"] for t in maf):
        return False
    if role_alive(L, "doc") and a["d"] is None:
        return False
    if role_alive(L, "det") and a["c"] is None:
        return False
    return True


def night_end(L):
    L["tok"] += 1
    a = L["act"]
    victim = None
    if a["k"]:
        cnt = Counter(a["k"].values())
        top = max(cnt.values())
        victim = random.choice([t for t, n in cnt.items() if n == top])
    if victim is not None and a["d"] == victim:
        all_tell(L, "🌅 Tong otdi. Shifokor kimnidir qutqardi — hech kim o'lmadi.")
    elif victim is not None:
        L["alive"].discard(victim)
        all_tell(L, f"🌅 Tong otdi. Tunda <b>{nm(L, victim)}</b> o'ldirildi. U {ROLE[L['roles'][victim]]} edi.")
    else:
        all_tell(L, "🌅 Tong otdi. Tunda hech kim o'lmadi.")
    if not check_win(L):
        day_start(L)


# ---------- kun ----------
def day_start(L):
    L["phase"] = "day"
    L["votes"] = {}
    names = ", ".join(nm(L, t) for t in alive(L))
    all_tell(L, f"☀️ <b>{L['round']}-kun.</b> Tirik: {names}\n💬 {DAY_T} soniya muhokama qiling (xabar yozing) va ovoz bering.")
    for t in alive(L):
        rows = [[(nm_plain(L, x), f"gm:mf:v:{L['code']}:{x}")] for x in alive(L) if x != t]
        rows.append([("⏭ Hech kimga", f"gm:mf:v:{L['code']}:0")])
        tell(t, "🗳 Kimni chiqaramiz?", ikb(rows))
    timer(L, DAY_T, day_timeout)


def day_timeout(code, tok):
    with ML:
        L = MF.get(code)
        if L and L["tok"] == tok and L["phase"] == "day":
            day_end(L)


def day_end(L):
    L["tok"] += 1
    cnt = Counter(v for v in L["votes"].values() if v)
    out = None
    if cnt:
        top = max(cnt.values())
        leaders = [t for t, n in cnt.items() if n == top]
        if len(leaders) == 1:
            out = leaders[0]
    if out is None:
        all_tell(L, "⚖️ Ovozlar teng yoki kam — hech kim chiqarilmadi.")
    else:
        L["alive"].discard(out)
        all_tell(L, f"⚖️ Ko'pchilik ovozi bilan <b>{nm(L, out)}</b> chiqarildi. U {ROLE[L['roles'][out]]} edi.")
    if not check_win(L):
        night_start(L)


# ---------- g'alaba ----------
def check_win(L):
    maf = len(role_alive(L, "mafia"))
    other = len(alive(L)) - maf
    if maf == 0:
        end_game(L, "civ")
    elif maf >= other:
        end_game(L, "mafia")
    else:
        return False
    return True


def end_game(L, winner):
    L["tok"] += 1
    L["phase"] = "end"
    reveal = "\n".join(f"{ROLE[L['roles'][t]]} — {nm(L, t)}" for t in L["players"])
    title = "🎉 Tinch aholi g'alaba qozondi!" if winner == "civ" else "🕵️ Mafiya g'alaba qozondi!"
    for t in L["players"]:
        win = (L["roles"][t] == "mafia") == (winner == "mafia")
        add_score(t, 30 if win else 5)
        tell(t, f"{title}\n\n{reveal}\n\n{'+30' if win else '+5'} ball", menu(t))
        MU.pop(t, None)
    MF.pop(L["code"], None)


# ---------- menyu va callback ----------
def menu_view(c):
    kb = ikb([[("🆕 Xona yaratish", "gm:mf:new")], [("🔑 Kod kiritish", "gm:mf:code")],
              [("🌐 Ochiq xonalar", "gm:mf:list")], [("❓ Qoidalar", "gm:mf:rules")], [("⬅️ Orqaga", "gm:cat:home")]])
    try:
        bot.edit_message_text("🕵️ <b>Mafia</b> — do'stlar bilan klassik o'yin!", c.message.chat.id, c.message.message_id, reply_markup=kb)
    except Exception:
        bot.send_message(c.message.chat.id, "🕵️ <b>Mafia</b>", reply_markup=kb)


def route(c, tg, u, d):
    chat = c.message.chat.id
    a = d[2] if len(d) > 2 else "menu"
    with ML:
        if a == "menu":
            return menu_view(c)
        if a == "rules":
            return bot.send_message(chat, RULES)
        if a == "new":
            return create_room(tg)
        if a == "code":
            set_state(tg, "gm_code")
            return bot.send_message(chat, "🔑 Xona kodini yozing (masalan: M1234):", reply_markup=cancel_kb())
        if a == "list":
            rooms = [L for L in MF.values() if L["phase"] == "lobby"]
            if not rooms:
                return bot.send_message(chat, "Hozircha ochiq xonalar yo'q. «🆕 Xona yaratish»ni bosing.")
            return bot.send_message(chat, "🌐 <b>Ochiq xonalar</b>", reply_markup=ikb(
                [[(f"{L['code']} — {len(L['players'])}/{MAX_P}", f"gm:mf:join:{L['code']}")] for L in rooms[:20]]))
        code = d[3] if len(d) > 3 else ""
        L = MF.get(code)
        if a == "join":
            return join_room(tg, code)
        if not L:
            return bot.answer_callback_query(c.id, "Xona yopilgan")
        if tg not in L["players"]:
            return
        if a == "leave":
            return leave_room(tg, code)
        if a == "start":
            if tg != L["host"] or L["phase"] != "lobby":
                return
            if len(L["players"]) < MIN_P:
                return bot.answer_callback_query(c.id, f"Kamida {MIN_P} kishi kerak")
            return start_game(L)
        # o'yin ichidagi harakatlar
        target = int(d[4]) if len(d) > 4 else 0
        if tg not in L["alive"]:
            return bot.answer_callback_query(c.id, "Siz o'yindan chiqqansiz")
        role = L["roles"][tg]
        if a == "v" and L["phase"] == "day":
            L["votes"][tg] = target
            bot.answer_callback_query(c.id, "✅ Ovoz qabul qilindi")
            all_tell(L, f"🗳 {nm(L, tg)} ovoz berdi ({len(L['votes'])}/{len(alive(L))})")
            if len(L["votes"]) >= len(alive(L)):
                day_end(L)
        elif L["phase"] == "night" and target in L["alive"]:
            act = L["act"]
            if a == "k" and role == "mafia":
                act["k"][tg] = target
                all_tell(L, f"🕵️ {nm(L, tg)} tanladi: {nm(L, target)}", only=role_alive(L, "mafia"))
            elif a == "d" and role == "doc":
                act["d"] = target
                tell(tg, f"✅ Siz {nm(L, target)}ni himoya qildingiz.")
            elif a == "c" and role == "det" and act["c"] is None:
                act["c"] = target
                is_m = L["roles"][target] == "mafia"
                tell(tg, f"🔎 {nm(L, target)} — {'🕵️ MAFIYA!' if is_m else '👤 mafiya emas'}")
            else:
                return
            if night_done(L):
                night_end(L)


def relay(m):
    """Xona ichidagi chat: kunduz hamma, kechasi mafiya, lobbida hamma."""
    tg = m.from_user.id
    code = MU.get(tg)
    if not code or m.content_type != "text":
        return False
    L = MF.get(code)
    if not L:
        MU.pop(tg, None)
        return False
    txt = (m.text or "")[:300]
    msg = f"💬 <b>{nm(L, tg)}</b>: {esc(txt)}"
    others = [t for t in L["players"] if t != tg]
    if L["phase"] == "lobby":
        all_tell(L, msg, only=others)
    elif tg not in L["alive"]:
        tell(tg, "☠️ Siz o'yindan chiqqansiz — yoza olmaysiz.")
    elif L["phase"] == "day":
        all_tell(L, msg, only=others)
    elif L["phase"] == "night" and L["roles"][tg] == "mafia":
        all_tell(L, "🕵️ " + msg, only=[t for t in role_alive(L, "mafia") if t != tg])
    else:
        tell(tg, "🌙 Kechasi yozish mumkin emas.")
    return True
