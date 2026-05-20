import aiosqlite
import random
from datetime import date

DB_NAME = "anecdotes.db"


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("PRAGMA foreign_keys = ON")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS anecdotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL UNIQUE,
                category TEXT DEFAULT 'Общие',
                likes INTEGER DEFAULT 0
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_likes (
                user_id INTEGER,
                anecdote_id INTEGER,
                PRIMARY KEY (user_id, anecdote_id),
                FOREIGN KEY (anecdote_id) REFERENCES anecdotes(id) ON DELETE CASCADE
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS daily (
                day TEXT PRIMARY KEY,
                anecdote_id INTEGER,
                FOREIGN KEY (anecdote_id) REFERENCES anecdotes(id) ON DELETE CASCADE
                )
        """)

        await db.commit()

# --- добавление ---
async def add_anecdote(text: str, category: str):
    try:
        async with aiosqlite.connect(DB_NAME) as db:
            await db.execute(
                "INSERT INTO anecdotes (text, category) VALUES (?, ?)",
                (text, category)
            )
            await db.commit()
        return True
    except:
        return False  # дубликат или ошибка


# --- случайный анекдот (БЫСТРО) ---
async def get_random_anecdote(category=None):
    async with aiosqlite.connect(DB_NAME) as db:

        if category and category != "Все":
            query = """
                SELECT id, text, likes 
                FROM anecdotes 
                WHERE category = ?
                ORDER BY RANDOM()
                LIMIT 1
            """
            args = (category,)
        else:
            query = """
                SELECT id, text, likes 
                FROM anecdotes 
                ORDER BY RANDOM()
                LIMIT 1
            """
            args = ()

        async with db.execute(query, args) as cursor:
            row = await cursor.fetchone()

        return row  # может быть None


# --- лайки ---
async def like_anecdote(user_id: int, anecdote_id: int):
    async with aiosqlite.connect(DB_NAME) as db:

        async with db.execute(
            "SELECT 1 FROM user_likes WHERE user_id=? AND anecdote_id=?",
            (user_id, anecdote_id)
        ) as cur:
            exists = await cur.fetchone()

        if exists:
            return False

        await db.execute(
            "INSERT INTO user_likes (user_id, anecdote_id) VALUES (?, ?)",
            (user_id, anecdote_id)
        )

        await db.execute(
            "UPDATE anecdotes SET likes = likes + 1 WHERE id=?",
            (anecdote_id,)
        )

        await db.commit()
        return True


# --- анекдот дня ---
async def get_daily_anecdote():
    today = str(date.today())

    async with aiosqlite.connect(DB_NAME) as db:

        async with db.execute(
            "SELECT anecdote_id FROM daily WHERE day=?",
            (today,)
        ) as cur:
            row = await cur.fetchone()

        if row:
            anecdote_id = row[0]

        else:
            async with db.execute(
                "SELECT id FROM anecdotes ORDER BY RANDOM() LIMIT 1"
            ) as cur:
                random_row = await cur.fetchone()

            if not random_row:
                return None

            anecdote_id = random_row[0]

            await db.execute(
                "INSERT INTO daily (day, anecdote_id) VALUES (?, ?)",
                (today, anecdote_id)
            )
            await db.commit()

        async with db.execute(
            "SELECT id, text, likes FROM anecdotes WHERE id=?",
            (anecdote_id,)
        ) as cur:
            return await cur.fetchone()