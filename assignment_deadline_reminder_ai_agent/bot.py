import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from database import init_db, add_assignment, list_assignments, update_assignment, delete_assignment, get_setting, set_setting, claim_reminder

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TIMEZONE = os.getenv("TIMEZONE", "Asia/Karachi")

def tz():
    try: return ZoneInfo(get_setting("timezone", TIMEZONE))
    except Exception: return ZoneInfo("UTC")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    set_setting("telegram_chat_id", chat_id)
    await update.message.reply_text(
        "Welcome to Assignment Deadline Reminder AI! 📚\n\n"
        "Your Telegram account is connected to the web dashboard.\n"
        "Use /myid to view your Chat ID.\n"
        "Commands: /add, /list, /done, /delete, /help"
    )

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Your Telegram Chat ID: {update.effective_chat.id}")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📚 Assignment Reminder commands\n\n"
        "/add Title | Subject | YYYY-MM-DD HH:MM | Priority\n"
        "/list - List pending assignments\n"
        "/done ID - Mark assignment completed\n"
        "/delete ID - Delete assignment\n"
        "/myid - Show your Chat ID\n"
        "/help - Show this help\n\n"
        "Example:\n/add DBMS Report | DBMS | 2026-12-20 23:59 | High"
    )

async def add_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = " ".join(context.args)
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) < 3:
        await update.message.reply_text("Format: /add Title | Subject | YYYY-MM-DD HH:MM | Priority")
        return
    title, subject, date_time = parts[:3]
    priority = parts[3].title() if len(parts) > 3 else "Medium"
    if priority not in ("Low", "Medium", "High"): priority = "Medium"
    try:
        deadline = datetime.strptime(date_time, "%Y-%m-%d %H:%M").replace(tzinfo=tz()).isoformat()
    except ValueError:
        await update.message.reply_text("Invalid date/time. Use YYYY-MM-DD HH:MM, e.g. 2026-12-20 23:59.")
        return
    add_assignment(title, subject, "", deadline, priority, str(update.effective_chat.id))
    await update.message.reply_text(f"✅ Added: {title}\nDeadline: {date_time}\nPriority: {priority}")

async def list_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    rows = [a for a in list_assignments() if a.get("chat_id") in ("", chat_id) and a["status"] == "Pending"]
    if not rows:
        await update.message.reply_text("No pending assignments found.")
        return
    text = "📋 Your pending assignments:\n\n"
    for a in rows[:30]:
        text += f"#{a['id']} {a['title']}\n{a['subject']} | {a['deadline']} | {a['priority']}\n\n"
    await update.message.reply_text(text[:4000])

async def done_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /done ID")
        return
    aid = int(context.args[0]); a = next((x for x in list_assignments() if x["id"] == aid), None)
    if not a or a.get("chat_id") not in ("", str(update.effective_chat.id)):
        await update.message.reply_text("Assignment not found.")
        return
    update_assignment(aid, status="Completed")
    await update.message.reply_text(f"✅ Assignment #{aid} marked completed.")

async def delete_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /delete ID")
        return
    aid = int(context.args[0]); a = next((x for x in list_assignments() if x["id"] == aid), None)
    if not a or a.get("chat_id") not in ("", str(update.effective_chat.id)):
        await update.message.reply_text("Assignment not found.")
        return
    delete_assignment(aid)
    await update.message.reply_text(f"🗑 Assignment #{aid} deleted.")

async def reminders(context: ContextTypes.DEFAULT_TYPE):
    current = datetime.now(tz())
    for a in list_assignments():
        if a["status"] != "Pending" or not a.get("chat_id"):
            continue
        try:
            deadline = datetime.fromisoformat(a["deadline"]).astimezone(tz())
        except Exception:
            continue
        delta = deadline - current
        candidates = []
        if timedelta(hours=23, minutes=59) < delta <= timedelta(hours=24, minutes=2):
            candidates.append(("24h", "⏰ Deadline reminder: due in 24 hours"))
        if timedelta(hours=2, minutes=59) < delta <= timedelta(hours=3, minutes=2):
            candidates.append(("3h", "⚠️ Deadline reminder: due in 3 hours"))
        if timedelta(minutes=-2) <= delta <= timedelta(minutes=2):
            candidates.append(("due", "🚨 Assignment deadline is now"))
        if delta < timedelta(0) and current.hour == 9 and current.minute < 2:
            candidates.append(("overdue_" + current.date().isoformat(), "🔴 This assignment is overdue"))
        for kind, heading in candidates:
            if claim_reminder(a["id"], kind):
                try:
                    await context.bot.send_message(
                        chat_id=int(a["chat_id"]),
                        text=f"{heading}\n\n📚 {a['title']}\nSubject: {a['subject'] or 'Not specified'}\nDeadline: {deadline.strftime('%d %b %Y, %I:%M %p')}\nPriority: {a['priority']}\n\nUse /done {a['id']} when completed."
                    )
                except Exception as exc:
                    print(f"Could not send reminder for assignment {a['id']}: {exc}")

async def post_init(application: Application):
    application.job_queue.run_repeating(reminders, interval=60, first=10)

def main():
    if not TOKEN:
        raise SystemExit("Missing TELEGRAM_BOT_TOKEN. Add it to your .env file.")
    init_db()
    app = Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("add", add_cmd))
    app.add_handler(CommandHandler("list", list_cmd))
    app.add_handler(CommandHandler("done", done_cmd))
    app.add_handler(CommandHandler("delete", delete_cmd))
    print("Telegram reminder bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
