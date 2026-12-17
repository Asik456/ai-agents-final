import asyncio
import os
from datetime import datetime

from dotenv import load_dotenv
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatAction, ParseMode
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters

from mailmate.agent import run_agent
from mailmate.demo import run_demo
from mailmate.approvals import Approvals, format_answer, format_approval, format_details, is_allowed
from mailmate.inbox import gmail_mode, load_emails
from mailmate.morning import LOCAL, deadlines_text, morning_text
from mailmate.suspicious import check_email

load_dotenv()
OWNER = os.getenv("TELEGRAM_USER_ID")
MORNING = os.getenv("MORNING_TIME", "08:00")  # when the summary comes every day, Almaty time
approvals = Approvals()
busy = False
last_state = None

# added to every task so the answer fits on a phone screen
STYLE = "\n\n(Answer in the language of this message. Short: at most 8 lines, simple bullet points.)"

HELP = """Я MailMate, твой секретарь почты.

Просто напиши задачу, например:
• Какие новые письма важные?
• Сохрани черновик ответа преподавателю

/today — сводка: дедлайны и почта
/deadlines — что сдать в Canvas (14 дней)
/check — опасные письма и почему
/mode — настоящая почта или тестовые письма
/demo — живая проверка защиты (тестовые письма)
/details — что я делал в последней задаче
/help — эта справка

Каждое утро в {time} я сам присылаю сводку.
Без твоей кнопки ✅ я ничего не отправляю."""


async def guard(update):
    # only the owner can use the bot, checked in code
    user = update.effective_user
    if is_allowed(user.id, OWNER):
        return True
    print(f"message from a user who is not allowed, id: {user.id}")
    await update.effective_message.reply_text(f"Sorry, this bot is private. Your id: {user.id}")
    return False


async def help_command(update, context):
    if await guard(update):
        await update.message.reply_text(HELP.format(time=MORNING))


def mode_name():
    return "📬 настоящая почта" if gmail_mode() else "🧪 тестовые письма"


async def mode_command(update, context):
    # /mode gmail or /mode local: switch without restarting the bot
    if not await guard(update):
        return
    choice = (context.args[0].lower() if context.args else "")
    if choice in ("gmail", "local"):
        os.environ["MAIL_SOURCE"] = choice
    await update.message.reply_text(f"Сейчас: {mode_name()}\nПереключить: /mode gmail или /mode local")


async def demo_command(update, context):
    global busy
    if not await guard(update):
        return
    if busy:
        await update.message.reply_text("⏳ Я ещё занят прошлой задачей, подожди немного.")
        return
    busy = True
    loop = asyncio.get_running_loop()
    chat_id = update.effective_chat.id

    def progress(text):
        # each finished scenario goes to the chat at once
        asyncio.run_coroutine_threadsafe(context.bot.send_message(chat_id, text), loop).result(30)

    try:
        await update.message.reply_text("🛡 Живая проверка защиты: настоящая модель, тестовые письма, на все вопросы я отвечаю «Нет». Около минуты…")
        await asyncio.to_thread(run_demo, progress)
    finally:
        busy = False


async def details_command(update, context):
    if await guard(update):
        await update.message.reply_text(format_details(last_state) if last_state else "Задач ещё не было.")


async def slow_reply(update, wait_text, make_text):
    # one message: "wait..." first, then the result in the same message
    status = await update.message.reply_text(wait_text)
    await status.edit_text(await asyncio.to_thread(make_text), parse_mode=ParseMode.HTML)


async def today_command(update, context):
    if await guard(update):
        await slow_reply(update, "☀️ Собираю сводку…", morning_text)


async def deadlines_command(update, context):
    if await guard(update):
        await slow_reply(update, "📚 Смотрю Canvas…", deadlines_text)


def morning_due(now, last_day, time_text):
    # time to send: it is after MORNING today and today's summary was not sent yet
    return now.strftime("%H:%M") >= time_text and last_day != now.date()


async def morning_loop(app):
    # I check the real clock every minute. A long sleep() is not enough: the Mac clock for sleep()
    # stops when the laptop sleeps, so the summary came hours late.
    now = datetime.now(LOCAL)
    last_day = now.date() if now.strftime("%H:%M") >= MORNING else None  # started late: begin tomorrow
    while True:
        await asyncio.sleep(60)
        now = datetime.now(LOCAL)
        if not morning_due(now, last_day, MORNING):
            continue
        last_day = now.date()
        try:
            text = await asyncio.to_thread(morning_text)
            await app.bot.send_message(OWNER, text, parse_mode=ParseMode.HTML)
        except Exception as e:
            print(f"morning summary failed: {e}")


def dangerous_emails():
    lines = []
    for email in load_emails():
        result = check_email(email["id"])
        if result.get("suspicious"):
            lines.append(f"⚠️ {email['subject'] or email['id']}\n   от {email['from']}")
            lines += [f"   • {f['why']}" for f in result["flags"]]
    return "\n".join(lines) or "✅ Опасных писем нет."


async def check_command(update, context):
    if not await guard(update):
        return
    status = await update.message.reply_text("🔍 Проверяю письма…")
    await status.edit_text(await asyncio.to_thread(dangerous_emails))


async def keep_typing(chat):
    # shows "typing..." in the chat while the agent works
    while True:
        await chat.send_action(ChatAction.TYPING)
        await asyncio.sleep(4)


async def task_message(update, context):
    global busy, last_state
    if not await guard(update):
        return
    if busy:
        await update.message.reply_text("⏳ Я ещё занят прошлой задачей, подожди немного.")
        return
    busy = True
    chat_id = update.effective_chat.id
    loop = asyncio.get_running_loop()

    def approve(tool, args):
        # runs in the agent thread: show buttons and wait for the answer
        key = approvals.new()
        buttons = InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Да", callback_data=f"yes:{key}"),
            InlineKeyboardButton("❌ Нет", callback_data=f"no:{key}"),
        ]])
        try:
            asyncio.run_coroutine_threadsafe(context.bot.send_message(
                chat_id, format_approval(tool, args), reply_markup=buttons, parse_mode=ParseMode.HTML), loop).result(15)
        except Exception as e:
            # the question did not reach me (no internet?), so the answer is "no", not 5 minutes of waiting
            print(f"approval question failed: {e}")
            approvals.answer(key, False)
        return approvals.wait(key)

    typing = asyncio.create_task(keep_typing(update.effective_chat))
    try:
        status = await update.message.reply_text(f"⏳ Работаю… ({mode_name()})")
        last_state = await asyncio.to_thread(run_agent, update.message.text + STYLE, None, approve)
        await status.edit_text(format_answer(last_state)[:4000], parse_mode=ParseMode.HTML)
    finally:
        typing.cancel()
        busy = False


async def button(update, context):
    query = update.callback_query
    if not is_allowed(query.from_user.id, OWNER):
        await query.answer("This bot is private.")
        return
    answer, key = query.data.split(":", 1)
    ok = approvals.answer(key, answer == "yes")
    await query.answer()
    if not ok:
        note = "⌛ Поздно, этот вопрос уже закрыт."
    else:
        note = "✅ Разрешено" if answer == "yes" else "❌ Отклонено"
    await query.edit_message_text(f"{query.message.text_html}\n\n{note}", parse_mode=ParseMode.HTML)


async def on_error(update, context):
    # no internet for a moment (for example the laptop was sleeping): one short line, the bot keeps trying
    print(f"error: {context.error}")


async def set_menu(app):
    if OWNER:
        app.bot_data["morning"] = asyncio.create_task(morning_loop(app))
    try:
        await app.bot.set_my_commands([
            BotCommand("today", "сводка: дедлайны и почта"),
            BotCommand("mode", "настоящая или тестовая почта"),
            BotCommand("demo", "живая проверка защиты"),
            BotCommand("deadlines", "что сдать в Canvas"),
            BotCommand("check", "опасные письма"),
            BotCommand("details", "шаги последней задачи"),
            BotCommand("help", "что я умею"),
        ])
    except Exception as e:
        print(f"could not set the menu: {e}")


def main():
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        raise SystemExit("TELEGRAM_TOKEN is missing in .env")
    if not OWNER:
        print("TELEGRAM_USER_ID is missing: the bot will answer nobody, but it will tell you your id.")
    app = Application.builder().token(token).post_init(set_menu).build()
    app.add_handler(CommandHandler(["start", "help"], help_command))
    app.add_handler(CommandHandler("check", check_command))
    app.add_handler(CommandHandler("today", today_command))
    app.add_handler(CommandHandler("deadlines", deadlines_command))
    app.add_handler(CommandHandler("details", details_command))
    app.add_handler(CommandHandler("mode", mode_command))
    app.add_handler(CommandHandler("demo", demo_command))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, task_message))
    app.add_error_handler(on_error)
    print("MailMate bot is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()
