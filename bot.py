import os
import threading
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from zoneinfo import ZoneInfo

import telebot
from telebot.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)


class PingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass


def run_web():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), PingHandler)
    server.serve_forever()


threading.Thread(target=run_web, daemon=True).start()

BOT_TOKEN = os.environ.get(
    "BOT_TOKEN", "9127207259:AAG8jRKJ3QApuaWlEt6u-qHQmairA6wbwHQ"
)
LOCAL_TZ = ZoneInfo("Europe/Moscow")
ACCESS_PASSWORD = "530305"
LOOKAHEAD_MINUTES = 15

bot = telebot.TeleBot(BOT_TOKEN)

USER_PROFILES = {}
AUTHENTICATED_USERS = set()
AWAITING_PASSWORD = set()

SCHOOL_SCHEDULE = {
    "Monday": [
        (1, "09:00 - 09:45", "💬 Talking About Important Things"),
        (2, "09:55 - 10:40", "💻 Computer Science"),
        (3, "11:00 - 11:45", "🇬🇧 English"),
        (4, "12:05 - 12:50", "📜 History"),
        (5, "13:05 - 13:50", "📐 Algebra"),
        (6, "14:00 - 14:45", "🛠 Technology"),
        (7, "14:55 - 15:40", "💻 Computer Science"),
    ],
    "Tuesday": [
        (0, "08:10 - 08:55", "📐 Algebra"),
        (1, "09:00 - 09:45", "🧬 Biology"),
        (2, "09:55 - 10:40", "⚛️ Physics"),
        (3, "11:00 - 11:45", "📐 Geometry"),
        (4, "12:05 - 12:50", "🇬🇧 English"),
        (5, "13:05 - 13:50", "⚛️ Physics"),
    ],
    "Wednesday": [
        (1, "09:00 - 09:45", "📐 Algebra"),
        (2, "09:55 - 10:40", "📚 Literature"),
        (3, "11:00 - 11:45", "🛡 Life Safety Basics"),
        (4, "12:05 - 12:50", "🧪 Chemistry"),
        (5, "13:05 - 13:50", "🧪 Chemistry"),
        (6, "14:00 - 14:45", "📐 Geometry"),
        (7, "14:55 - 15:40", "📐 Geometry"),
    ],
    "Thursday": [
        (1, "09:00 - 09:45", "💰 Financial Literacy"),
        (2, "09:55 - 10:40", "🧬 Biology"),
        (3, "11:00 - 11:45", "⚛️ Physics"),
        (4, "12:05 - 12:50", "📚 Literature"),
        (5, "13:05 - 13:50", "📚 Literature"),
        (6, "14:00 - 14:45", "⚛️ Physics"),
    ],
    "Friday": [
        (1, "09:00 - 09:45", "📚 Russian Language"),
        (2, "09:55 - 10:40", "🌍 Geography"),
        (3, "11:00 - 11:45", "📚 Russian Language"),
        (4, "12:05 - 12:50", "📜 History"),
        (5, "13:05 - 13:50", "🇬🇧 English"),
        (6, "14:00 - 14:45", "🌍 Geography"),
    ],
    "Saturday": [
        (1, "09:00 - 09:45", "📊 Probability and Statistics"),
        (2, "09:55 - 10:40", "📐 Algebra"),
        (3, "11:00 - 11:45", "🏃‍♂️ PE"),
        (4, "12:05 - 12:50", "🏃‍♂️ PE"),
        (5, "13:05 - 13:50", "📚 Russian Language"),
        (6, "14:00 - 14:45", "⚖️ Social Studies"),
    ],
    "Sunday": [],
}

AFTER_SCHOOL = {
    "Monday": ("18:00 - 19:00", "💻 Computer Science"),
    "Tuesday": ("17:00 - 18:30", "🇨🇳 Chinese"),
    "Wednesday": ("16:40 - 17:40", "⚛️ Physics"),
    "Thursday": ("18:00 - 18:45", "📚 Russian Language"),
    "Friday": ("—", "—"),
    "Saturday": ("—", "—"),
    "Sunday": ("11:00 - 12:00", "📐 Algebra"),
}

DAYS_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def parse_range_minutes(time_str: str):
    if not time_str or "-" not in time_str:
        return None
    parts = [p.strip() for p in time_str.split("-")]
    if len(parts) != 2:
        return None
    try:
        sh, sm = map(int, parts[0].split(":"))
        eh, em = map(int, parts[1].split(":"))
        return sh * 60 + sm, eh * 60 + em
    except ValueError:
        return None


def get_current_item() -> str:
    now = datetime.now(LOCAL_TZ)
    day_name = now.strftime("%A")
    cur_min = now.hour * 60 + now.minute

    items = []
    for _, time_range, subject in SCHOOL_SCHEDULE.get(day_name, []):
        bounds = parse_range_minutes(time_range)
        if bounds:
            items.append((bounds[0], bounds[1], time_range, subject))

    after_interval, after_activity = AFTER_SCHOOL.get(day_name, ("—", "—"))
    after_bounds = parse_range_minutes(after_interval)
    if after_bounds and after_activity not in ("", "—"):
        items.append((after_bounds[0], after_bounds[1], after_interval, after_activity))

    items.sort(key=lambda x: x[0])

    for start_min, end_min, time_range, subject in items:
        if start_min <= cur_min < end_min:
            mins_left = end_min - cur_min
            return f"Now: {subject} ({time_range}) — {mins_left} min left."

    for start_min, _, time_range, subject in items:
        diff = start_min - cur_min
        if 0 < diff <= LOOKAHEAD_MINUTES:
            return f"Starting in {diff} min: {subject} ({time_range})."

    for start_min, _, time_range, subject in items:
        if start_min > cur_min:
            diff = start_min - cur_min
            return f"Nothing right now. Next in {diff} min: {subject} ({time_range})."

    return "Nothing left for today. 🏁"


def get_day_schedule(day_name: str) -> str:
    lessons = SCHOOL_SCHEDULE.get(day_name, [])
    after_interval, after_activity = AFTER_SCHOOL.get(day_name, ("—", "—"))

    lines = [f"📅 *Schedule for {day_name}* ({len(lessons)} lessons):\n"]

    if not lessons:
        lines.append("• No regular lessons")
    else:
        for num, time_range, subject in lessons:
            lines.append(f"{num}. {subject} ({time_range})")

    if after_activity not in ("", "—"):
        lines.append(f"\nAfter-school: {after_activity} ({after_interval})")

    return "\n".join(lines)


def get_week_summary() -> str:
    lines = ["*Weekly Schedule:*\n"]
    for day in DAYS_NAMES:
        lessons = SCHOOL_SCHEDULE.get(day, [])
        count = len(lessons)
        emoji = "✅" if count > 0 else "💤"
        lines.append(f"{emoji} {day}: {count} lessons")
    lines.append("\nTap a day button below to see its full schedule:")
    return "\n".join(lines)


def build_profile_keyboard() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(KeyboardButton("Artem"))
    return kb


def build_main_keyboard() -> ReplyKeyboardMarkup:
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("What's now?"))
    kb.add(KeyboardButton("Today"), KeyboardButton("Tomorrow"))
    kb.add(KeyboardButton("Weekly Schedule"))
    return kb


def build_week_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = []
    for day in DAYS_NAMES:
        count = len(SCHOOL_SCHEDULE.get(day, []))
        buttons.append(
            InlineKeyboardButton(
                f"{day} ({count})",
                callback_data=f"day:{day}",
            )
        )
    kb.add(*buttons)
    return kb


@bot.message_handler(commands=["start"])
def handle_start(message):
    AWAITING_PASSWORD.add(message.from_user.id)
    bot.send_message(message.chat.id, "Please enter the access password:")


@bot.callback_query_handler(func=lambda call: call.data.startswith("day:"))
def handle_day_callback(call):
    if call.from_user.id not in AUTHENTICATED_USERS:
        bot.answer_callback_query(call.id, text="Access denied!")
        return

    day_name = call.data.split(":", 1)[1]
    bot.answer_callback_query(call.id, text=day_name)
    bot.send_message(
        call.message.chat.id,
        get_day_schedule(day_name),
        parse_mode="Markdown",
        reply_markup=build_main_keyboard(),
    )


@bot.message_handler(func=lambda m: True)
def handle_text(message):
    user_id = message.from_user.id

    if user_id in AWAITING_PASSWORD:
        if message.text == ACCESS_PASSWORD:
            AWAITING_PASSWORD.remove(user_id)
            AUTHENTICATED_USERS.add(user_id)
            bot.reply_to(message, "Access granted! Hello!")
            bot.send_message(
                message.chat.id,
                "Who are you?",
                reply_markup=build_profile_keyboard(),
            )
        else:
            bot.reply_to(message, "Incorrect password. Access denied.")
        return

    if user_id not in AUTHENTICATED_USERS:
        return

    text = (message.text or "").strip()
    lower = text.lower()

    if lower in {
        "what's now?",
        "whats now?",
        "what is now?",
        "что сейчас",
        "что сейчас?",
    }:
        bot.reply_to(message, get_current_item(), reply_markup=build_main_keyboard())
        return

    if lower in {"today", "сегодня"}:
        now = datetime.now(LOCAL_TZ)
        bot.reply_to(
            message,
            get_day_schedule(now.strftime("%A")),
            parse_mode="Markdown",
            reply_markup=build_main_keyboard(),
        )
        return

    if lower in {"tomorrow", "завтра"}:
        target = datetime.now(LOCAL_TZ) + timedelta(days=1)
        bot.reply_to(
            message,
            get_day_schedule(target.strftime("%A")),
            parse_mode="Markdown",
            reply_markup=build_main_keyboard(),
        )
        return

    if lower in {"weekly schedule", "расписание на неделю"}:
        bot.reply_to(
            message,
            get_week_summary(),
            parse_mode="Markdown",
            reply_markup=build_week_keyboard(),
        )
        return

    USER_PROFILES[user_id] = text
    bot.reply_to(
        message,
        f"Profile set to {text}.",
        reply_markup=build_main_keyboard(),
    )


if __name__ == "__main__":
    while True:
        try:
            bot.infinity_polling(
                skip_pending=True, timeout=20, long_polling_timeout=20
            )
        except Exception as exc:
            print(f"Polling error: {exc}", flush=True)
            time.sleep(5)
