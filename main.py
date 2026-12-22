import asyncio
import logging
import os
import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "")
OPENAI_KEY = os.getenv("OPENAI_API_KEY", "")

router = Router()
DB_PATH = "chat_history.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                user_id INTEGER,
                role TEXT,
                content TEXT
            )
        """)
        await db.commit()

async def add_message(user_id: int, role: str, content: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO history (user_id, role, content) VALUES (?, ?, ?)", (user_id, role, content))
        await db.commit()

async def get_history(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT role, content FROM history WHERE user_id = ?", (user_id,)) as cursor:
            rows = await cursor.fetchall()
            return [{"role": r, "content": c} for r, c in rows]

@router.message(Command("start"))
async def cmd_start(message: Message):
    await init_db()
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Clear History"), KeyboardButton(text="Help")]
        ],
        resize_keyboard=True
    )
    await message.answer(
        "Welcome to AI Chat Assistant! Send any message to begin talking with the AI.",
        reply_markup=kb
    )

@router.message(Command("help"))
@router.message(F.text == "Help")
async def cmd_help(message: Message):
    await message.answer("Send any text message to chat with the AI. Use Clear History to reset your conversation.")

@router.message(F.text == "Clear History")
async def cmd_clear(message: Message):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM history WHERE user_id = ?", (message.from_user.id,))
        await db.commit()
    await message.answer("Conversation history cleared successfully.")

@router.message(F.text)
async def handle_chat(message: Message):
    await init_db()
    await add_message(message.from_user.id, "user", message.text)
    
    # Placeholder for OpenAI API integration
    # In production, call openai.ChatCompletion.create with get_history(message.from_user.id)
    reply_text = f"AI Echo response to: {message.text}. (Integrate actual OpenAI client here)"
    
    await add_message(message.from_user.id, "assistant", reply_text)
    await message.answer(reply_text)

async def main():
    if not TOKEN:
        print("Error: BOT_TOKEN is missing from environment variables.")
        return
    bot = Bot(token=TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await init_db()
    print("Starting bot polling...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())