import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot


BOT_TOKEN = os.environ.get("BOT_TOKEN", "9127207259:AAG8jRKJ3QApuaWlEt6u-qHQmairA6wbwHQ")
PORT = int(os.environ.get("PORT", 10000))

bot = telebot.TeleBot(BOT_TOKEN)


class PingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()

    def log_message(self, format, *args):
        # Отключаем лишний шум в логах HTTP-сервера
        return


def run_web_server():
    server = HTTPServer(("0.0.0.0", PORT), PingHandler)
    server.serve_forever()


@bot.message_handler(commands=["start"])
def handle_start(message):
    bot.reply_to(message, "Бот запущен и работает!")


# Сюда добавьте остальные ваши обработчики команд и логику расписания


if __name__ == "__main__":
    threading.Thread(target=run_web_server, daemon=True).start()
    bot.infinity_polling(skip_pending=True)
