import os
import asyncio
from collections import defaultdict, deque

from groq import AsyncGroq
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from aiohttp import web

# API CONFIGURATION
TELEGRAM_TOKEN = os.environ["9154698939:AAGmUVBeQD480Z7QIjKw2FFX5x9VhWBBljs"]
GROQ_API_KEY = os.environ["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"]

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

client = AsyncGroq(api_key=GROQ_API_KEY)

# USER CHAT MEMORY
histories = defaultdict(lambda: deque(maxlen=12))

SYSTEM_PROMPT = """
You are a powerful, friendly AI assistant.
Your name is AI Assistant.
You can communicate in Hindi and English.
Always answer clearly and accurately.
Use Hindi when the user speaks Hindi.
Be helpful, intelligent and friendly.
You can help with coding, technology, education,
science, business and general knowledge.
"""

# START COMMAND
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.effective_user.first_name

    await update.message.reply_text(
        f"नमस्ते {name}! 👋\n\n"
        "🤖 Welcome to AI Assistant!\n\n"
        "मैं Groq AI द्वारा संचालित एक स्मार्ट AI Bot हूँ।\n\n"
        "आप मुझसे कुछ भी पूछ सकते हैं।\n\n"
        "⚡ Fast AI Response\n"
        "🧠 Chat Memory\n"
        "🌐 Hindi + English Support\n\n"
        "बस अपना सवाल भेजें!"
    )

# HELP COMMAND
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 AI Assistant Help\n\n"
        "/start - Bot शुरू करें\n"
        "/clear - Chat Memory साफ करें\n"
        "/help - Help देखें\n\n"
        "मुझसे सामान्य भाषा में सवाल पूछें।"
    )

# CLEAR MEMORY
async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    histories.pop(user_id, None)

    await update.message.reply_text(
        "🧹 आपकी Chat Memory साफ कर दी गई है!"
    )

# AI MESSAGE HANDLER
async def ai_message(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id
    question = update.message.text

    if not question:
        return

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action=ChatAction.TYPING
    )

    history = histories[user_id]

    history.append({
        "role": "user",
        "content": question
    })

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ] + list(history)

    try:
        response = await client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.7,
            max_completion_tokens=2000
        )

        answer = response.choices[0].message.content

        if not answer:
            answer = "माफ कीजिए, मुझे जवाब नहीं मिला।"

        history.append({
            "role": "assistant",
            "content": answer
        })

        # TELEGRAM MESSAGE LIMIT
        for i in range(0, len(answer), 4000):
            await update.message.reply_text(
                answer[i:i+4000]
            )

    except Exception as e:
        print("AI ERROR:", str(e))

        await update.message.reply_text(
            "⚠️ अभी AI सर्विस में समस्या है। "
            "कृपया थोड़ी देर बाद कोशिश करें।"
        )

# HEALTH SERVER FOR RENDER
async def health(request):
    return web.Response(text="AI BOT IS RUNNING 24/7")

async def main():

    app = Application.builder().token(
        TELEGRAM_TOKEN
    ).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("clear", clear_command))

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, ai_message)
    )

    # START TELEGRAM BOT
    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    # START WEB SERVER
    web_app = web.Application()
    web_app.router.add_get("/", health)
    web_app.router.add_get("/health", health)

    runner = web.AppRunner(web_app)
    await runner.setup()

    port = int(os.environ.get("PORT", 10000))

    site = web.TCPSite(
        runner,
        "0.0.0.0",
        port
    )

    await site.start()

    print("AI TELEGRAM BOT STARTED!")
    print("HEALTH SERVER STARTED!")

    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
        await runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())