import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)
from aiogram.filters import CommandStart
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dotenv import load_dotenv
import db
from api import get_api_anecdote

load_dotenv()
TOKEN = os.getenv("TOKEN")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# состояния
user_states = {}
user_category = {}

# категории
CATEGORIES = ["Все", "Программисты", "Чёрный юмор", "Жизнь"]

# клавиатура
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="😂 Анекдот"), KeyboardButton(text="🔥 Анекдот дня")],
        [KeyboardButton(text="🌍 Из интернета")],
        [KeyboardButton(text="📂 Категории"), KeyboardButton(text="➕ Добавить")]
    ],
    resize_keyboard=True
)


def like_kb(anecdote_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👍 Лайк", callback_data=f"like:{anecdote_id}")]
        ]
    )


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("Добро пожаловать 😄", reply_markup=main_kb)


# --- категории ---
@dp.message(F.text == "📂 Категории")
async def categories(message: Message):
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=cat)] for cat in CATEGORIES],
        resize_keyboard=True
    )
    await message.answer("Выбери категорию:", reply_markup=kb)


@dp.message(F.text.in_(CATEGORIES))
async def set_category(message: Message):
    user_category[message.from_user.id] = message.text
    await message.answer(f"Категория выбрана: {message.text}", reply_markup=main_kb)


# --- анекдот ---
@dp.message(F.text == "🌍 Из интернета")
async def api_joke(message: Message):
    joke = await get_api_anecdote()

    if not joke:
        await message.answer("Не удалось получить анекдот 😢")
        return

    await message.answer(f"🌍 {joke}")

@dp.message(F.text == "😂 Анекдот")
async def send_anecdote(message: Message):
    category = user_category.get(message.from_user.id, "Все")
    data = await db.get_random_anecdote(category)

    if not data:
        joke = await get_api_anecdote()
        await message.answer(f"🌍 {joke}")
        return

    anecdote_id, text, likes = data

    await message.answer(
        f"{text}\n\n👍 {likes}",
        reply_markup=like_kb(anecdote_id)
    )
# --- анекдот дня ---
@dp.message(F.text == "🔥 Анекдот дня")
async def daily(message: Message):
    data = await db.get_daily_anecdote()

    if not data:
        await message.answer("Нет анекдотов 😢")
        return

    anecdote_id, text, likes = data

    await message.answer(
        f"🔥 Анекдот дня:\n\n{text}\n\n👍 {likes}",
        reply_markup=like_kb(anecdote_id)
    )


# --- лайки ---
@dp.callback_query(F.data.startswith("like:"))
async def like(callback: CallbackQuery):
    anecdote_id = int(callback.data.split(":")[1])
    success = await db.like_anecdote(callback.from_user.id, anecdote_id)

    if success:
        await callback.answer("Лайк поставлен 👍")
    else:
        await callback.answer("Ты уже лайкал 😄")


# --- добавление ---
@dp.message(F.text == "➕ Добавить")
async def add_start(message: Message):
    user_states[message.from_user.id] = "text"
    await message.answer("Отправь текст анекдота")


@dp.message()
async def handle_text(message: Message):
    user_id = message.from_user.id

    if user_states.get(user_id) == "text":
        user_states[user_id] = "category"

        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=cat)] for cat in CATEGORIES if cat != "Все"],
            resize_keyboard=True
        )
        user_states[user_id] = {"text": message.text}
        await message.answer("Выбери категорию:", reply_markup=kb)

    elif isinstance(user_states.get(user_id), dict):
        data = user_states[user_id]
        await db.add_anecdote(data["text"], message.text)

        user_states[user_id] = None
        await message.answer("Сохранено ✅", reply_markup=main_kb)

    else:
        await message.answer("Используй кнопки 👇")


async def main():
    await db.init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())