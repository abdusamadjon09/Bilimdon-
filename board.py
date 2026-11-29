# -*- coding: utf-8 -*-
"""Stol o'yinlari (2 kishi): Shaxmat (python-chess) va Shashka (rus shashkasi, soddalashtirilgan)."""
from core import *

try:
    import chess
except ImportError:  # pip install chess
    chess = None

GL = threading.RLock()
QUEUE = {"chess": None, "checkers": None}   # kutayotgan o'yinchi
LOBBY = {}                                  # kod -> {"t":tur, "host":tg}
G = {}                                      # gid -> o'yin
PG = {}                                     # tg -> gid
_gid = [0]
TITLE = {"chess": "♟ <b>Shaxmat</b>", "checkers": "⚫ <b>Shashka</b>"}
SYM = {"w": "⚪", "W": "Ⓦ", "b": "⚫", "B": "Ⓑ"}
DIRS = [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def name_of(tg):
    u = user(tg)
    return u["first_name"] if u and u["first_name"] else str(tg)


# ===================== SHASHKA MANTIQI =====================
def ck_init():
    b = [["."] * 8 for _ in range(8)]
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 1:
                if r < 3:
                    b[r][c] = "b"
                elif r > 4:
                    b[r][c] = "w"
    return b


def inb(r, c):
    return 0 <= r < 8 and 0 <= c < 8


def captures_from(b, r, c):
    """(qo'nish_r, qo'nish_c, olinadigan_r, olinadigan_c) ro'yxati."""
    p = b[r][c]
    if p == ".":
        return []
    color, king, res = p.lower(), p.isupper(), []
    for dr, dc in DIRS:
        if king:
            rr, cc = r + dr, c + dc
            while inb(rr, cc) and b[rr][cc] == ".":
                rr += dr
                cc += dc
            if inb(rr, cc) and b[rr][cc].lower() != color:
                lr, lc = rr + dr, cc + dc
                while inb(lr, lc) and b[lr][lc] == ".":
                    res.append((lr, lc, rr, cc))
                    lr += dr
                    lc += dc
        else:
            mr, mc, lr, lc = r + dr, c + dc, r + 2 * dr, c + 2 * dc
            if inb(lr, lc) and b[mr][mc] != "." and b[mr][mc].lower() != color and b[lr][lc] == ".":
                res.append((lr, lc, mr, mc))
    return res


def simple_moves(b, r, c):
    p = b[r][c]
    if p == ".":
        return []
    res = []
    if p.isupper():
        for dr, dc in DIRS:
            rr, cc = r + dr, c + dc
            while inb(rr, cc) and b[rr][cc] == ".":
                res.append((rr, cc))
                rr += dr
                cc += dc
    else:
        dr = -1 if p == "w" else 1
        for dc in (-1, 1):
            if inb(r + dr, c + dc) and b[r + dr][c + dc] == ".":
                res.append((r + dr, c + dc))
    return res


def all_caps(b, color):
    out = {}
    for r in range(8):
        for c in range(8):
            if b[r][c] != "." and b[r][c].lower() == color:
                cp = captures_from(b, r, c)
                if cp:
                    out[(r, c)] = cp
    return out


def has_moves(b, color):
    for r in range(8):
        for c in range(8):
            if b[r][c] != "." and b[r][c].lower() == color:
                if captures_from(b, r, c) or simple_moves(b, r, c):
                    return True
    return False


def promote(b, r, c):
    p = b[r][c]
    if p == "w" and r == 0:
        b[r][c] = "W"
    elif p == "b" and r == 7:
        b[r][c] = "B"


def ck_move(g, tg, sq):
    b, color = g["board"], ("w" if tg == g["p"]["w"] else "b")
    if g["turn"] != color:
        return "Navbat raqibda"
    r, c = divmod(sq, 8)
    lock = g["lock"]
    caps = all_caps(b, color) if lock is None else {lock: captures_from(b, *lock)}
    p = b[r][c]
    if p != "." and p.lower() == color:
        if lock is not None:
            return "Zanjirni shu dona bilan davom ettiring"
        if caps and (r, c) not in caps:
            return "Majburiy urish bor! Urish mumkin bo'lgan donani tanlang"
        g["sel"] = None if g["sel"] == (r, c) else (r, c)
        return None
    sel = lock if lock is not None else g["sel"]
    if sel is None:
        return "Avval donani tanlang"
    if caps:
        opts = [x for x in captures_from(b, *sel) if (x[0], x[1]) == (r, c)]
        if not opts:
            return "Majburiy urish!"
        lr, lc, cr, cc = opts[0]
        b[lr][lc] = b[sel[0]][sel[1]]
        b[sel[0]][sel[1]] = "."
        b[cr][cc] = "."
        promote(b, lr, lc)
        if captures_from(b, lr, lc):
            g["lock"], g["sel"] = (lr, lc), (lr, lc)
            return None
    else:
        if (r, c) not in simple_moves(b, *sel):
            return "Bunday yurish mumkin emas"
        b[r][c] = b[sel[0]][sel[1]]
        b[sel[0]][sel[1]] = "."
        promote(b, r, c)
    g["lock"], g["sel"] = None, None
    g["turn"] = "b" if color == "w" else "w"
    if not has_moves(b, g["turn"]):
        finish(g, color, "raqibda yurish qolmadi")
    return None


def ck_kb(g, color):
    b, sel, gid = g["board"], g["sel"], g["id"]
    dests = set()
    if sel and not g["over"]:
        forced = g["lock"] is not None or bool(all_caps(b, g["turn"]))
        dests = {(x[0], x[1]) for x in captures_from(b, *sel)} if forced else set(simple_moves(b, *sel))
    rng = range(8) if color == "w" else range(7, -1, -1)
    kb = types.InlineKeyboardMarkup(row_width=8)
    for r in rng:
        row = []
        for c in rng:
            p = b[r][c]
            if (r, c) == sel:
                txt = "🔵"
            elif (r, c) in dests:
                txt = "🟢"
            elif p != ".":
                txt = SYM[p]
            else:
                txt = "▪️" if (r + c) % 2 else "▫️"
            row.append(types.InlineKeyboardButton(txt, callback_data=f"gm:bd:{gid}:{r * 8 + c}" if (r + c) % 2 else f"gm:bd:{gid}:x"))
        kb.row(*row)
    return kb


# ===================== SHAXMAT =====================
def chess_move(g, tg, sq):
    b, color = g["board"], ("w" if tg == g["p"]["w"] else "b")
    if g["turn"] != color:
        return "Navbat raqibda"
    p, mine = b.piece_at(sq), (color == "w")
    if g["sel"] is None:
        if p and p.color == mine:
            g["sel"] = sq
            return None
        return "O'z donangizni tanlang"
    if sq == g["sel"]:
        g["sel"] = None
        return None
    if p and p.color == mine:
        g["sel"] = sq
        return None
    mv = chess.Move(g["sel"], sq)
    pc = b.piece_at(g["sel"])
    if pc.piece_type == chess.PAWN and chess.square_rank(sq) in (0, 7):
        mv.promotion = chess.QUEEN
    if mv not in b.legal_moves:
        return "Bunday yurish mumkin emas"
    b.push(mv)
    g["sel"] = None
    g["turn"] = "b" if color == "w" else "w"
    if b.is_game_over():
        o = b.outcome()
        if o and o.winner is not None:
            finish(g, "w" if o.winner else "b", "shoh mat")
        else:
            finish(g, None, "durang")
    return None


def chess_kb(g, color):
    b, sel, gid = g["board"], g["sel"], g["id"]
    dests = {m.to_square for m in b.legal_moves if m.from_square == sel} if sel is not None and not g["over"] else set()
    ranks = range(7, -1, -1) if color == "w" else range(8)
    files = range(8) if color == "w" else range(7, -1, -1)
    kb = types.InlineKeyboardMarkup(row_width=8)
    for r in ranks:
        row = []
        for f in files:
            sq = chess.square(f, r)
            p = b.piece_at(sq)
            if sq == sel:
                txt = "[" + p.unicode_symbol() + "]"
            elif sq in dests:
                txt = "🔴" if p else "🟢"
            elif p:
                txt = p.unicode_symbol()
            else:
                txt = "▪️" if (f + r) % 2 == 0 else "▫️"
            row.append(types.InlineKeyboardButton(txt, callback_data=f"gm:bd:{gid}:{sq}"))
        kb.row(*row)
    return kb


# ===================== UMUMIY =====================
def render(g, viewer):
    w, b = g["p"]["w"], g["p"]["b"]
    color = "w" if viewer == w else "b"
    head = f"{TITLE[g['t']]}\n⚪ {esc(name_of(w))}  vs  ⚫ {esc(name_of(b))}\n"
    if g["over"]:
        head += "\n" + g["result"]
    else:
        tur = g["p"][g["turn"]]
        head += "\n" + ("🟢 <b>Sizning navbatingiz!</b>" if tur == viewer else "⏳ Navbat: " + esc(name_of(tur)))
        if g["t"] == "chess" and g["board"].is_check():
            head += "\n⚠️ Shoh ostida!"
        if g["lock"]:
            head += "\n🔁 Urishni davom ettiring!"
    kb = chess_kb(g, color) if g["t"] == "chess" else ck_kb(g, color)
    if not g["over"]:
        kb.row(types.InlineKeyboardButton("🏳️ Taslim bo'lish", callback_data=f"gm:bd:{g['id']}:rs"))
    return head, kb


def push(g):
    for tg in g["p"].values():
        text, kb = render(g, tg)
        try:
            bot.edit_message_text(text, tg, g["mid"][tg], reply_markup=kb)
        except Exception:
            pass


def finish(g, winner, reason):
    g["over"] = True
    if winner:
        wt, lt = g["p"][winner], g["p"]["b" if winner == "w" else "w"]
        g["result"] = f"🏁 <b>{esc(name_of(wt))}</b> g'alaba qozondi! ({reason})"
        add_score(wt, 25)
        add_score(lt, 3)
    else:
        g["result"] = f"🤝 <b>Durang</b> ({reason})"
        for t in g["p"].values():
            add_score(t, 10)
    push(g)
    for t in g["p"].values():
        PG.pop(t, None)
    G.pop(g["id"], None)
    for t in g["p"].values():
        try:
            bot.send_message(t, g["result"] + "\n\nBallar hisobingizga qo'shildi.", reply_markup=menu(t))
        except Exception:
            pass


def create_game(typ, a, b):
    with GL:
        _gid[0] += 1
        gid = _gid[0]
        if random.random() < 0.5:
            a, b = b, a
        g = {"id": gid, "t": typ, "p": {"w": a, "b": b}, "turn": "w", "sel": None, "lock": None,
             "mid": {}, "over": False, "result": "",
             "board": chess.Board() if typ == "chess" else ck_init()}
        G[gid] = g
        PG[a] = PG[b] = gid
    for tg in (a, b):
        text, kb = render(g, tg)
        g["mid"][tg] = bot.send_message(tg, text, reply_markup=kb).message_id


def new_code():
    while True:
        code = "K" + str(random.randint(1000, 9999))
        if code not in LOBBY:
            return code


def join_code(tg, code):
    L = LOBBY.get(code)
    if not L:
        return False
    if L["host"] == tg:
        bot.send_message(tg, "Bu sizning o'z kodingiz. Uni do'stingizga yuboring 🙂", reply_markup=menu(tg))
        return True
    if tg in PG:
        bot.send_message(tg, "Siz allaqachon o'yindasiz.")
        return True
    with GL:
        LOBBY.pop(code, None)
    create_game(L["t"], L["host"], tg)
    return True


def menu_view(c, typ):
    if typ == "chess" and chess is None:
        return bot.send_message(c.message.chat.id, "❗ Shaxmat uchun <code>pip install chess</code> o'rnatilishi kerak.")
    kb = ikb([[("🎲 Tasodifiy raqib", f"gm:bd:q:{typ}")],
              [("🆕 Do'st uchun kod yaratish", f"gm:bd:new:{typ}")],
              [("🔑 Kod kiritish", "gm:bd:code")],
              [("⬅️ Orqaga", "gm:cat:board")]])
    try:
        bot.edit_message_text(TITLE[typ] + "\n\nRaqib bilan o'ynang: g'alaba +25 ball!", c.message.chat.id, c.message.message_id, reply_markup=kb)
    except Exception:
        bot.send_message(c.message.chat.id, TITLE[typ], reply_markup=kb)


def route(c, tg, u, d):
    chat = c.message.chat.id
    a = d[2]
    if a == "menu":
        return menu_view(c, d[3])
    if a == "code":
        set_state(tg, "gm_code")
        return bot.send_message(chat, "🔑 Do'stingiz bergan kodni yozing (masalan: K1234):", reply_markup=cancel_kb())
    if a in ("q", "new", "cq"):
        typ = d[3]
        if typ == "chess" and chess is None:
            return bot.send_message(chat, "❗ Shaxmat uchun <code>pip install chess</code> kerak.")
        if tg in PG and a != "cq":
            return bot.send_message(chat, "Siz allaqachon o'yindasiz.")
        with GL:
            if a == "cq":
                if QUEUE.get(typ) == tg:
                    QUEUE[typ] = None
                for k in [k for k, v in LOBBY.items() if v["host"] == tg]:
                    LOBBY.pop(k)
                return bot.send_message(chat, "Bekor qilindi.")
            if a == "new":
                code = new_code()
                LOBBY[code] = {"t": typ, "host": tg}
                return bot.send_message(chat, f"🆕 Kodingiz: <b>{code}</b>\n\nDo'stingizga yuboring: u «🔑 Kod kiritish»ni bosib shu kodni yozadi.",
                                        reply_markup=ikb([[("❌ Bekor qilish", f"gm:bd:cq:{typ}")]]))
            w = QUEUE.get(typ)
            if w and w != tg and w not in PG:
                QUEUE[typ] = None
                opp = w
            else:
                QUEUE[typ] = tg
                opp = None
        if opp:
            return create_game(typ, opp, tg)
        return bot.send_message(chat, "🔎 Raqib qidirilmoqda... Raqib topilganda o'yin boshlanadi.",
                                reply_markup=ikb([[("❌ Bekor qilish", f"gm:bd:cq:{typ}")]]))
    if not a.isdigit():
        return
    gid, act = int(a), d[3]
    g = G.get(gid)
    if not g or g["over"] or PG.get(tg) != gid:
        return bot.answer_callback_query(c.id, "O'yin tugagan")
    err = None
    with GL:
        if act == "x":
            return
        if act == "rs":
            finish(g, "b" if tg == g["p"]["w"] else "w", "raqib taslim bo'ldi")
            return
        err = chess_move(g, tg, int(act)) if g["t"] == "chess" else ck_move(g, tg, int(act))
        over = g["over"]
    if err:
        return bot.answer_callback_query(c.id, err)
    if not over:
        push(g)
