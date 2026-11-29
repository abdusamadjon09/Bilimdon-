# Ibrat Bot

Ibrat Akademiya uslubidagi o'quv Telegram boti (O'zbek tilida).

## Imkoniyatlar
- Ro'yxatdan o'tish (ism, familya, yosh) va avtomatik ID (1001 dan)
- Yangi foydalanuvchi haqida adminga xabar
- Darslar, Tillar (so'zlar + test)
- **O'yinlar paneli** (`games/` papkasi):
  - Til: Wordle, So'z topish (dar), So'z yasash, til viktorinasi
  - Fan viktorinalari: Matematika, Geografiya, Tarix, Biologiya, Fizika, Kimyo, Ingliz tili, Adabiyot
  - Aql: Xotira, XO, Tosh-qaychi-qog'oz, Sonni top, kunlik bonus
  - Stol o'yinlari (2 kishi): Shaxmat, Shashka — tasodifiy raqib yoki do'st bilan kod orqali
  - Mafia (4-12 kishi): xona kodi, rollar, tun/kun, ovoz berish, chat
- Ball tizimi va TOP 100 reyting
- Arzon obuna: admin istalgan payt yoqadi/o'chiradi, chek orqali tasdiqlash
- SQLite baza; bot qayta ishga tushganda foydalanuvchilarni avtomatik qaytaradi
- Admin panel: statistika, qidirish, ban, obuna/ball berish, xabar yuborish, dars/so'z/savol/yangi bo'lim qo'shish, CSV eksport

## Fayllar
- `bot.py` — asosiy bot, `core.py` — baza va umumiy funksiyalar, `games/` — barcha o'yinlar

## O'rnatish
```bash
pip install -r requirements.txt
```
`bot.py` ichidagi yoki muhit o'zgaruvchilari orqali sozlang:
- `BOT_TOKEN` — @BotFather'dan olingan token
- `ADMIN_IDS` — admin Telegram ID'lari (vergul bilan)

Linux/Mac:
```bash
export BOT_TOKEN="123:ABC"
export ADMIN_IDS="123456789"
python bot.py
```
Windows (CMD):
```
set BOT_TOKEN=123:ABC
set ADMIN_IDS=123456789
python bot.py
```

## Admin
Botda `/admin` yozing yoki menyudagi "🛠 Admin panel" tugmasini bosing.
Shaxmat uchun `chess` kutubxonasi kerak (requirements.txt ichida).
O'yinlar tugamagan holda bot qayta ishga tushsa, joriy 2 kishilik o'yinlar va mafiya xonalari yopiladi.
Savol qo'shish: `Savol | A | B | C | D | to'g'ri(1-4) | Fan`.
Obuna yoqilganda premium darslar va "Tillar" bo'limi faqat obunachilarga ochiladi.

> Tokenni hech qachon GitHub'ga yuklamang.
