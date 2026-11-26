import os
import random
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

RANKS = [
    ("2", 2), ("3", 3), ("4", 4), ("5", 5), ("6", 6),
    ("7", 7), ("8", 8), ("9", 9), ("10", 10),
    ("J", 11), ("Q", 12), ("K", 13), ("A", 14)
]
SUITS = ["♠️", "♥️", "♦️", "♣️"]

scores = {}
current_cards = {}


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")

    def log_message(self, format, *args):
        return


def start_health_server():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def draw_card():
    r_name, r_val = random.choice(RANKS)
    suit = random.choice(SUITS)
    return f"{r_name}{suit}", r_val


def game_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("⬆️ ပိုကြီးမယ် (Higher)", callback_data="high"),
            InlineKeyboardButton("⬇️ ပိုသေးမယ် (Lower)", callback_data="low"),
        ]
    ])


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    scores.setdefault(user_id, 0)
    card_text, card_val = draw_card()
    current_cards[user_id] = (card_text, card_val)

    await update.message.reply_text(
        f"🃏 **ဖဲဂိမ်း (High-Low)** စပါပြီ!\n"
        f"လက်ရှိပွင့်နေတဲ့ ဖဲက: **{card_text}**\n"
        f"နောက်တစ်ရွက်က ပိုကြီးမလား၊ ပိုသေးမလား ခန့်မှန်းပါ။\n"
        f"🏆 လက်ရှိ Score: **{scores[user_id]}**",
        reply_markup=game_keyboard(),
        parse_mode="Markdown"
    )


async def guess_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    scores.setdefault(user_id, 0)

    if user_id not in current_cards:
        card_text, card_val = draw_card()
        current_cards[user_id] = (card_text, card_val)

    old_text, old_val = current_cards[user_id]
    new_text, new_val = draw_card()
    current_cards[user_id] = (new_text, new_val)

    choice = query.data
    if new_val == old_val:
        result = "🤝 **တူသွားပါတယ် (Tie)!** Score မပြောင်းပါ။"
    elif (choice == "high" and new_val > old_val) or (choice == "low" and new_val < old_val):
        scores[user_id] += 10
        result = "🎉 **မှန်ပါတယ်! +10 Score ရပါပြီ။**"
    else:
        scores[user_id] = max(0, scores[user_id] - 5)
        result = "❌ **လွဲသွားပါတယ်! -5 Score နှုတ်ပါတယ်။**"

    await query.edit_message_text(
        f"အရင်ဖဲ: **{old_text}** ➡️ ဖဲအသစ်: **{new_text}**\n"
        f"{result}\n\n"
        f"နောက်တစ်ပွဲအတွက် လက်ရှိဖဲ: **{new_text}**\n"
        f"🏆 Score: **{scores[user_id]}**",
        reply_markup=game_keyboard(),
        parse_mode="Markdown"
    )


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN environment variable is missing!")

    start_health_server()
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CallbackQueryHandler(guess_callback))
    app.run_polling()


if __name__ == "__main__":
    main()
