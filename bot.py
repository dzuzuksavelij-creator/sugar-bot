import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, Application
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz

# ================================================
TOKEN = "8699221730:AAHKAcKBCGcZvmzaCqLLIoiJP1Hk-YFShmk"
TIMEZONE = "Asia/Almaty"  # Измени на свой
# ================================================

logging.basicConfig(level=logging.INFO)

scheduler = AsyncIOScheduler(timezone=pytz.timezone(TIMEZONE))
user_jobs = {}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я напоминаю замерять сахар каждые 2 часа.\n\n"
        "📌 Команды:\n"
        "/remind 7 21 — включить (с 7:00 до 21:00)\n"
        "/stop — выключить напоминания\n"
        "/status — посмотреть расписание\n\n"
        "Пример: напиши /remind 8 22"
    )


async def remind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    try:
        start_hour = int(context.args[0])
        end_hour = int(context.args[1])
        if not (0 <= start_hour < end_hour <= 23):
            raise ValueError
    except (IndexError, ValueError):
        await update.message.reply_text(
            "❌ Неправильный формат!\n"
            "Напиши так: /remind 7 21\n"
            "Где 7 — час начала, 21 — час конца."
        )
        return

    if chat_id in user_jobs:
        for job in user_jobs[chat_id]:
            try:
                job.remove()
            except Exception:
                pass

    hours = list(range(start_hour, end_hour + 1, 2))
    jobs = []
    for hour in hours:
        job = scheduler.add_job(
            send_reminder,
            trigger="cron",
            hour=hour,
            minute=0,
            args=[context.application, chat_id],
            id=f"{chat_id}_{hour}",
            replace_existing=True
        )
        jobs.append(job)

    user_jobs[chat_id] = jobs
    times_list = "  ".join([f"{h:02d}:00" for h in hours])

    await update.message.reply_text(
        f"✅ Готово! Напоминания установлены.\n\n"
        f"🕐 Буду писать каждый день в:\n{times_list}\n\n"
        f"Чтобы выключить — напиши /stop"
    )


async def send_reminder(app: Application, chat_id: int):
    await app.bot.send_message(
        chat_id=chat_id,
        text="💉 Время замерить сахар!\n\nНе забудь записать результат 📋"
    )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id in user_jobs:
        for job in user_jobs[chat_id]:
            try:
                job.remove()
            except Exception:
                pass
        del user_jobs[chat_id]
        await update.message.reply_text("🛑 Напоминания выключены.")
    else:
        await update.message.reply_text("У тебя нет активных напоминаний.")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in user_jobs or not user_jobs[chat_id]:
        await update.message.reply_text(
            "📭 Напоминания не настроены.\n"
            "Напиши /remind 7 21 чтобы включить."
        )
        return

    lines = []
    for job in user_jobs[chat_id]:
        t = job.next_run_time
        lines.append(f"• {t.strftime('%H:%M')} (следующее: {t.strftime('%d.%m %H:%M')})" if t else "• —")

    await update.message.reply_text("📋 Активные напоминания:\n" + "\n".join(lines))


async def on_startup(app: Application):
    """Запускаем планировщик ПОСЛЕ того как event loop уже создан"""
    scheduler.start()
    print("✅ Планировщик запущен!")


if __name__ == "__main__":
    app = (
        ApplicationBuilder()
        .token(TOKEN)
        .post_init(on_startup)  # ← вот исправление: scheduler стартует внутри event loop
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("remind", remind))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("status", status))

    print("✅ Бот запущен! Нажми Ctrl+C чтобы остановить.")
    app.run_polling()