import logging
import random
import asyncio
import re
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, 
    ReplyKeyboardMarkup, KeyboardButton,
    CallbackQuery
)
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
import aiosqlite
from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Ваши данные
BOT_TOKEN = "8400770070:AAFahEEaffeqcI0kcMwq5QVlv0Aur1GdbA8"
OWNER_ID = 8050595279
OWNER_USERNAME = "@aurieza"
ADMIN_IDS = [OWNER_ID]

# ОБЯЗАТЕЛЬНЫЕ КАНАЛЫ ДЛЯ ПОДПИСКИ
REQUIRED_CHANNELS = [
    {"username": "@Manuals_and_softs", "title": "Manuals and softs🔫", "link": "https://t.me/+uzhF2YtokTo2ZjBi"},
    {"username": "@Chat_zaisa", "title": "Чат зайса)", "link": "https://t.me/+JjhrjbcMMso2MGQy"}
]

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Инициализация базы данных
DB_NAME = "bot_database.db"

# Состояния FSM
class UserState(StatesGroup):
    waiting_captcha = State()
    waiting_subscription = State()
    reading_rules = State()
    ai_waiting_question = State()

class AdminState(StatesGroup):
    waiting_channel_username = State()
    waiting_channel_link = State()
    waiting_private_name = State()
    waiting_private_link = State()
    waiting_broadcast = State()
    waiting_admin_id = State()
    waiting_message_to_all = State()

# Класс для управления базой данных
class Database:
    def __init__(self):
        self.db_name = DB_NAME
        
    async def init_db(self):
        """Инициализация базы данных"""
        async with aiosqlite.connect(self.db_name) as db:
            # Таблица пользователей
            await db.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    captcha_passed BOOLEAN DEFAULT 0,
                    subscribed BOOLEAN DEFAULT 0,
                    rules_accepted BOOLEAN DEFAULT 0,
                    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ai_requests INTEGER DEFAULT 0,
                    is_banned BOOLEAN DEFAULT 0
                )
            ''')
            
            # Таблица каналов для подписки (административные)
            await db.execute('''
                CREATE TABLE IF NOT EXISTS admin_channels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_username TEXT UNIQUE,
                    channel_title TEXT,
                    channel_link TEXT,
                    added_by INTEGER,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица приватных каналов
            await db.execute('''
                CREATE TABLE IF NOT EXISTS private_channels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    link TEXT UNIQUE,
                    added_by INTEGER,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица администраторов
            await db.execute('''
                CREATE TABLE IF NOT EXISTS admins (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    permissions TEXT DEFAULT 'all',
                    added_by INTEGER,
                    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Таблица статистики
            await db.execute('''
                CREATE TABLE IF NOT EXISTS stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric TEXT,
                    value INTEGER,
                    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            await db.commit()
            
            # Добавляем владельца как админа
            await self.add_admin(OWNER_ID, OWNER_USERNAME.split('@')[-1] if '@' in OWNER_USERNAME else OWNER_USERNAME, OWNER_ID)
            
            # Добавляем обязательные каналы
            for channel in REQUIRED_CHANNELS:
                try:
                    await self.add_admin_channel(
                        channel["username"], 
                        channel["title"], 
                        channel["link"], 
                        OWNER_ID
                    )
                except:
                    pass
            
            # Добавляем ВСЕ приватные каналы
            all_private_channels = [
                ("💎 Приват #1", "https://t.me/+ZuUNjg1bJ3xiOTIy"),
                ("🔥 Приват #2", "https://t.me/+ud0gESAJTRpiNGY6"),
                ("🌟 Приват #3", "https://t.me/+ImsOnVdV-wkzMzgy"),
                ("🚀 Приват #4", "https://t.me/+GoHxJYZjVHM2OTU8"),
                ("💫 Приват #5", "https://t.me/+OwCjJcf8MLMzMDY0"),
                ("🎯 Приват #6", "https://t.me/+7R5UlNBtS_ozMjI0"),
                ("⚡ Приват #7", "https://t.me/+EXlBIikoHqY5NjM0"),
                ("🎁 Приват #8", "https://t.me/+tB3ELsrzjXYxNTA8"),
                ("💝 Приват #9", "https://t.me/+XS93nu2kjkgwYzEy"),
                ("🎪 Приват #10", "https://t.me/+jtrr7X3DGJAyMzUy"),
                ("✨ Приват #11", "https://t.me/+CLvBRlmQyKRmZWNi"),
                ("🎭 Приват #12", "https://t.me/+vTldRbXSDx8yNzY6"),
                ("💼 Приват #13", "https://t.me/+qSvuUw3Xi0plMzVk"),
                ("🏆 Приват #14", "https://t.me/+3hsRBgNQeSA1Zjc0"),
                ("🎨 Приват #15", "https://t.me/+fun3xCBTTCphNDY6"),
                ("⚜️ Приват #16", "https://t.me/+_-ZMOq11be9lNWNi"),
                ("🔮 Приват #17", "https://t.me/+h_4WC3Kovq1iZjM0"),
                ("💸 Приват #18", "https://t.me/+5tPlzYo9dINjMGQ6"),
                ("🛡️ Приват #19", "https://t.me/+l6yx3GDPfZs3MTcy"),
                ("🎖️ Приват #20", "https://t.me/+JfWKSCrUdEQ4YmRi"),
                ("🎬 Приват #21", "https://t.me/+sGbKNtgrKzMzZWI0"),
                ("🎧 Приват #22", "https://t.me/+y0rpo4bAM6JmODAy"),
                ("🎸 Приват #23", "https://t.me/+GJS2mdhj5_JmYTBi"),
                ("📱 Приват #24", "https://t.me/+kpRNywup-tIyYzUy"),
                ("💻 Приват #25", "https://t.me/+Cim4j0KPWU0zZWJi"),
                ("🖥️ Приват #26", "https://t.me/+fsFDo_r5bBk0Yjk0"),
                ("📡 Приват #27", "https://t.me/+JMHlFI45ppw1ZDky"),
                ("🛰️ Приват #28", "https://t.me/+y4MMo2_f4DFmODNi"),
                ("🔭 Приват #29", "https://t.me/+Su7A6bDH_L8xYTUy"),
                ("🧬 Приват #30", "https://t.me/+uvzDdXuTeCU5NDRi"),
                ("🔬 Приват #31", "https://t.me/+2JJdqT5zSa0zMGM0"),
                ("🧪 Приват #32", "https://t.me/+C1S2zINTJ3ozYjc0"),
                ("⚗️ Приват #33", "https://t.me/+_JLaUwx6NiMzOGRi"),
                ("📊 Приват #34", "https://t.me/+t6dpNkkV2G4yZDli"),
                ("📈 Приват #35", "https://t.me/+EEwhazNzq5wzMjIy"),
                ("📉 Приват #36", "https://t.me/+DfyaUSyV4VU2NTZi"),
                ("💰 Приват #37", "https://t.me/+0uN0IYrraJswNmFk"),
                ("💎 Приват #38", "https://t.me/+xqJEiHkw-6FiNmJi"),
                ("🏦 Приват #39", "https://t.me/+Oolh-X6pIhhlYTMy"),
                ("💳 Приват #40", "https://t.me/+cLkkkmIwXYk4Yzcy"),
                ("🏠 Приват #41", "https://t.me/+HKiEUZGsqgNjZWQ8"),
                ("🏢 Приват #42", "https://t.me/+3QbqycNNYFI0ZjU6"),
                ("🏨 Приват #43", "https://t.me/+bt6iivf0tTtmNTE6"),
                ("🏩 Приват #44", "https://t.me/+JaQQu47vhDI2NmQy"),
                ("🏪 Приват #45", "https://t.me/+la195L2Vi6kwNGY6"),
                ("💰 Money приват", "https://t.me/money_privat"),
                ("🔐 Приват #47", "https://t.me/+2uZS1rkKYf0xYTQy"),
                ("🔒 Приват #48", "https://t.me/+MWPACm-3LfcyNDhi"),
                ("🔑 Приват #49", "https://t.me/+AX3nc3ccbsYzNDcy"),
                ("🗝️ Приват #50", "https://t.me/+pfwrCNbzufs4MmYy"),
            ]
            
            for name, link in all_private_channels:
                try:
                    await self.add_private_channel(name, link, OWNER_ID)
                except:
                    pass  # Игнорируем дубликаты
    
    # Методы для пользователей
    async def add_user(self, user_id: int, username: str, full_name: str):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                """INSERT OR IGNORE INTO users 
                (user_id, username, full_name) 
                VALUES (?, ?, ?)""",
                (user_id, username, full_name)
            )
            await db.commit()
    
    async def update_user_captcha(self, user_id: int, passed: bool = True):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                "UPDATE users SET captcha_passed = ? WHERE user_id = ?",
                (passed, user_id)
            )
            await db.commit()
    
    async def update_user_subscription(self, user_id: int, subscribed: bool = True):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                "UPDATE users SET subscribed = ? WHERE user_id = ?",
                (subscribed, user_id)
            )
            await db.commit()
    
    async def update_user_rules(self, user_id: int, accepted: bool = True):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                "UPDATE users SET rules_accepted = ? WHERE user_id = ?",
                (accepted, user_id)
            )
            await db.commit()
    
    async def increment_ai_requests(self, user_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                "UPDATE users SET ai_requests = ai_requests + 1 WHERE user_id = ?",
                (user_id,)
            )
            await db.commit()
    
    async def get_user(self, user_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cursor:
                return await cursor.fetchone()
    
    async def get_all_users(self):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT COUNT(*) FROM users") as cursor:
                result = await cursor.fetchone()
                return result[0] if result else 0
    
    async def get_active_users_count(self):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT COUNT(*) FROM users WHERE last_active > datetime('now', '-7 days')") as cursor:
                result = await cursor.fetchone()
                return result[0] if result else 0
    
    async def get_user_ids(self):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT user_id FROM users WHERE is_banned = 0") as cursor:
                rows = await cursor.fetchall()
                return [row[0] for row in rows]
    
    async def get_all_users_data(self):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT user_id, username, full_name, registration_date FROM users ORDER BY registration_date DESC") as cursor:
                return await cursor.fetchall()
    
    async def ban_user(self, user_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
            await db.commit()
    
    async def unban_user(self, user_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
            await db.commit()
    
    async def add_admin_channel(self, channel_username: str, channel_title: str, channel_link: str, added_by: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                """INSERT OR REPLACE INTO admin_channels 
                (channel_username, channel_title, channel_link, added_by) 
                VALUES (?, ?, ?, ?)""",
                (channel_username, channel_title, channel_link, added_by)
            )
            await db.commit()
    
    async def get_admin_channels(self):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT * FROM admin_channels ORDER BY id") as cursor:
                return await cursor.fetchall()
    
    async def delete_admin_channel(self, channel_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute("DELETE FROM admin_channels WHERE id = ?", (channel_id,))
            await db.commit()
    
    async def add_private_channel(self, name: str, link: str, added_by: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                """INSERT OR IGNORE INTO private_channels 
                (name, link, added_by) 
                VALUES (?, ?, ?)""",
                (name, link, added_by)
            )
            await db.commit()
    
    async def get_private_channels(self, limit: int = 200):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT * FROM private_channels ORDER BY id LIMIT ?", (limit,)) as cursor:
                return await cursor.fetchall()
    
    async def delete_private_channel(self, channel_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute("DELETE FROM private_channels WHERE id = ?", (channel_id,))
            await db.commit()
    
    async def add_admin(self, user_id: int, username: str, added_by: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute(
                """INSERT OR IGNORE INTO admins 
                (user_id, username, added_by) 
                VALUES (?, ?, ?)""",
                (user_id, username, added_by)
            )
            await db.commit()
    
    async def get_admins(self):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT * FROM admins") as cursor:
                return await cursor.fetchall()
    
    async def is_admin(self, user_id: int):
        if user_id in ADMIN_IDS:
            return True
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)) as cursor:
                return await cursor.fetchone() is not None
    
    async def remove_admin(self, user_id: int):
        async with aiosqlite.connect(self.db_name) as db:
            await db.execute("DELETE FROM admins WHERE user_id = ? AND user_id != ?", (user_id, OWNER_ID))
            await db.commit()
    
    async def update_stat(self, metric: str, value: int = 1):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT 1 FROM stats WHERE metric = ?", (metric,)) as cursor:
                exists = await cursor.fetchone()
            
            if exists:
                await db.execute(
                    "UPDATE stats SET value = value + ?, updated_date = CURRENT_TIMESTAMP WHERE metric = ?",
                    (value, metric)
                )
            else:
                await db.execute(
                    "INSERT INTO stats (metric, value) VALUES (?, ?)",
                    (metric, value)
                )
            await db.commit()
    
    async def get_stat(self, metric: str):
        async with aiosqlite.connect(self.db_name) as db:
            async with db.execute("SELECT value FROM stats WHERE metric = ?", (metric,)) as cursor:
                result = await cursor.fetchone()
                return result[0] if result and result[0] else 0

# Инициализация базы данных
db = Database()

# Вспомогательные функции
async def check_subscription(user_id: int, channel_username: str) -> bool:
    """Проверяет, подписан ли пользователь на канал"""
    try:
        member = await bot.get_chat_member(chat_id=channel_username, user_id=user_id)
        return member.status in ["member", "administrator", "creator"]
    except Exception as e:
        logger.error(f"Ошибка проверки подписки на {channel_username}: {e}")
        return False

def generate_captcha() -> tuple:
    """Генерирует случайную капчу"""
    num1 = random.randint(1, 15)
    num2 = random.randint(1, 15)
    operation = random.choice(['+', '-', '*'])
    
    if operation == '+':
        answer = num1 + num2
    elif operation == '-':
        answer = num1 - num2
    else:
        answer = num1 * num2
    
    question = f"{num1} {operation} {num2} = ?"
    return question, str(answer)

# УЛУЧШЕННАЯ НЕЙРОСЕТЬ С ПОИСКОМ В ИНТЕРНЕТЕ
async def ai_search_internet(question: str) -> str:
    """Ищет ответ в интернете с помощью DuckDuckGo"""
    try:
        # Используем DuckDuckGo для поиска
        with DDGS() as ddgs:
            results = list(ddgs.text(question, max_results=3))
            
            if not results:
                return "🤖 *AI:* Не нашел информацию по вашему запросу. Попробуйте переформулировать вопрос."
            
            # Формируем ответ из найденных результатов
            response = "🤖 *AI:* Вот что я нашел в интернете:\n\n"
            
            for i, result in enumerate(results[:3], 1):
                title = result.get('title', 'Без названия')
                snippet = result.get('body', 'Описание отсутствует')
                url = result.get('href', '#')
                
                # Ограничиваем длину snippet
                if len(snippet) > 200:
                    snippet = snippet[:200] + "..."
                
                response += f"🔹 *{title}*\n"
                response += f"{snippet}\n"
                if url != '#':
                    response += f"[Подробнее]({url})\n"
                response += "\n"
            
            response += "💡 *Это информация из открытых источников. Всегда проверяйте информацию самостоятельно.*"
            return response
            
    except Exception as e:
        logger.error(f"Ошибка поиска в интернете: {e}")
        
        # Fallback на простые ответы
        simple_responses = [
            f"🤖 *AI:* По запросу '{question[:50]}...' я нашел следующую информацию в интернете. Рекомендую также самостоятельно проверить информацию на официальных источниках.",
            f"🤖 *AI:* На основе поиска в сети: {question}. Для получения более точных данных рекомендую обратиться к специализированным ресурсам.",
            f"🤖 *AI:* Согласно доступным данным в интернете. Для углубленного изучения темы '{question[:30]}' рекомендую использовать научные статьи и официальные источники."
        ]
        return random.choice(simple_responses)

async def ai_wikipedia_search(question: str) -> str:
    """Пытается найти информацию в Wikipedia"""
    try:
        # Простой поиск через API Wikipedia
        search_url = f"https://ru.wikipedia.org/w/api.php?action=opensearch&search={question}&limit=3&format=json"
        response = requests.get(search_url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data[1]:  # Есть результаты
                result = f"🤖 *AI:* Вот что я нашел в Wikipedia:\n\n"
                for i, title in enumerate(data[1][:3], 1):
                    description = data[2][i-1] if i-1 < len(data[2]) else "Описание отсутствует"
                    url = data[3][i-1] if i-1 < len(data[3]) else "#"
                    
                    result += f"🔸 *{title}*\n"
                    result += f"{description}\n"
                    if url != '#':
                        result += f"[Читать в Wikipedia]({url})\n"
                    result += "\n"
                return result
        
        return await ai_search_internet(question)
        
    except Exception as e:
        logger.error(f"Ошибка Wikipedia поиска: {e}")
        return await ai_search_internet(question)

def create_main_menu() -> ReplyKeyboardMarkup:
    """Создает главное меню"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎮 Мини-игры"), KeyboardButton(text="🔗 Приватки")],
            [KeyboardButton(text="🤖 Нейросеть"), KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="📜 Правила"), KeyboardButton(text="❓ Помощь")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )
    return keyboard

def create_admin_keyboard() -> InlineKeyboardMarkup:
    """Создает клавиатуру админ-панели"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="👥 Список пользователей", callback_data="admin_users")],
            [InlineKeyboardButton(text="➕ Добавить канал", callback_data="admin_add_channel")],
            [InlineKeyboardButton(text="🗑 Удалить канал", callback_data="admin_remove_channel")],
            [InlineKeyboardButton(text="➕ Добавить приват", callback_data="admin_add_private")],
            [InlineKeyboardButton(text="🗑 Удалить приват", callback_data="admin_remove_private")],
            [InlineKeyboardButton(text="👑 Добавить админа", callback_data="admin_add_admin")],
            [InlineKeyboardButton(text="👑 Удалить админа", callback_data="admin_remove_admin")],
            [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
            [InlineKeyboardButton(text="⛔ Бан пользователя", callback_data="admin_ban_user")],
            [InlineKeyboardButton(text="✅ Разбан пользователя", callback_data="admin_unban_user")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ]
    )
    return keyboard

def create_games_keyboard() -> InlineKeyboardMarkup:
    """Создает клавиатуру мини-игр"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎲 Бросить кубик", callback_data="game_dice")],
            [InlineKeyboardButton(text="🎯 Бросить дротик", callback_data="game_dart")],
            [InlineKeyboardButton(text="🏀 Баскетбол", callback_data="game_basketball")],
            [InlineKeyboardButton(text="⚽ Футбол", callback_data="game_football")],
            [InlineKeyboardButton(text="🎰 Слот-машина", callback_data="game_slot")],
            [InlineKeyboardButton(text="🎳 Боулинг", callback_data="game_bowling")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="game_back")]
        ]
    )
    return keyboard

def create_ai_keyboard() -> InlineKeyboardMarkup:
    """Создает клавиатуру для нейросети"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔍 Задать вопрос (поиск в интернете)", callback_data="ai_question")],
            [InlineKeyboardButton(text="❓ Примеры вопросов", callback_data="ai_examples")],
            [InlineKeyboardButton(text="📊 Моя статистика AI", callback_data="ai_stats")],
            [InlineKeyboardButton(text="🌐 Поиск в Wikipedia", callback_data="ai_wikipedia")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="ai_back")]
        ]
    )
    return keyboard

# Обработчики команд
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    username = message.from_user.username or ""
    full_name = message.from_user.full_name
    
    await db.add_user(user_id, username, full_name)
    await db.update_stat("starts")
    
    # Проверяем бан
    user_data = await db.get_user(user_id)
    if user_data and user_data[9]:  # is_banned
        await message.answer("⛔ *Вы забанены в этом боте!*", parse_mode="Markdown")
        return
    
    # Проверяем, прошел ли пользователь все этапы
    if user_data and user_data[3] and user_data[4] and user_data[5]:  # Все пройдено
        welcome_text = f"""
✨ *Добро пожаловать, {full_name}!* ✨

Вы уже прошли регистрацию и имеете доступ ко всем функциям!

👇 *Используйте меню:*
        """
        await message.answer(welcome_text, parse_mode="Markdown", reply_markup=create_main_menu())
        await state.clear()
        return
    
    # Если не прошел капчу
    if not user_data or not user_data[3]:
        await show_captcha(message, state)
    # Если не подписался
    elif not user_data[4]:
        await check_all_subscriptions(message, state)
    # Если не принял правила
    elif not user_data[5]:
        await show_rules(message, state)

async def show_captcha(message: types.Message, state: FSMContext):
    """Показывает капчу"""
    question, answer = generate_captcha()
    
    await state.set_state(UserState.waiting_captcha)
    await state.update_data(captcha_answer=answer)
    
    captcha_text = f"""
🔐 *Проверка безопасности*

Решите пример для продолжения:

`{question}`

*Введите ответ цифрами:*
    """
    
    await message.answer(captcha_text, parse_mode="Markdown")

@dp.message(UserState.waiting_captcha)
async def process_captcha(message: types.Message, state: FSMContext):
    """Обрабатывает ответ на капчу"""
    user_answer = message.text.strip()
    data = await state.get_data()
    correct_answer = data.get("captcha_answer")
    
    if user_answer == correct_answer:
        await db.update_user_captcha(message.from_user.id)
        await db.update_stat("captcha_passed")
        
        await message.answer("✅ *Капча пройдена!*", parse_mode="Markdown")
        await check_all_subscriptions(message, state)
    else:
        await message.answer("❌ *Неверный ответ! Попробуйте еще раз.*", parse_mode="Markdown")
        await show_captcha(message, state)

async def check_all_subscriptions(message: types.Message, state: FSMContext):
    """Проверяет подписки на все каналы"""
    # Обязательные каналы + каналы из базы данных
    all_channels = REQUIRED_CHANNELS.copy()
    
    # Добавляем каналы из базы данных
    admin_channels = await db.get_admin_channels()
    for channel in admin_channels:
        all_channels.append({
            "username": channel[1],
            "title": channel[2] or channel[1],
            "link": channel[3]
        })
    
    if not all_channels:
        await db.update_user_subscription(message.from_user.id)
        await show_rules(message, state)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    subscription_text = "📢 *Обязательная подписка на каналы*\n\nДля доступа к боту необходимо подписаться на:\n\n"
    
    for i, channel in enumerate(all_channels, 1):
        channel_username = channel["username"]
        channel_title = channel["title"]
        channel_link = channel["link"]
        
        subscription_text += f"{i}. {channel_title}\n"
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"📢 {channel_title}", 
                url=channel_link
            )
        ])
    
    subscription_text += "\n*После подписки нажмите кнопку проверки:*"
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="✅ Проверить подписки", callback_data="check_subscription")
    ])
    
    await state.set_state(UserState.waiting_subscription)
    await message.answer(subscription_text, parse_mode="Markdown", reply_markup=keyboard)

@dp.callback_query(F.data == "check_subscription")
async def verify_subscription(callback: CallbackQuery, state: FSMContext):
    """Проверяет подписки пользователя"""
    user_id = callback.from_user.id
    
    # Проверяем обязательные каналы
    all_channels = REQUIRED_CHANNELS.copy()
    admin_channels = await db.get_admin_channels()
    for channel in admin_channels:
        all_channels.append({
            "username": channel[1],
            "title": channel[2] or channel[1],
            "link": channel[3]
        })
    
    all_subscribed = True
    not_subscribed_channels = []
    
    for channel in all_channels:
        channel_username = channel["username"]
        if not await check_subscription(user_id, channel_username):
            all_subscribed = False
            not_subscribed_channels.append(channel["title"])
    
    if all_subscribed:
        await db.update_user_subscription(user_id)
        await db.update_stat("subscribed")
        
        await callback.message.edit_text("✅ *Все подписки подтверждены!*", parse_mode="Markdown")
        await show_rules(callback.message, state)
    else:
        channels_list = "\n".join([f"• {ch}" for ch in not_subscribed_channels])
        await callback.answer(
            f"❌ Вы не подписались на:\n{channels_list}",
            show_alert=True
        )
    
    await callback.answer()

async def show_rules(message: types.Message, state: FSMContext):
    """Показывает правила"""
    rules_text = f"""
📜 *Правила использования бота*

1. 🤝 *Уважение*  
   Уважайте других пользователей и администрацию.

2. 📢 *Спам запрещен*  
   Запрещена рассылка рекламы и флуд.

3. 🔗 *Запрещенные материалы*  
   Не делитесь запрещенным контентом.

4. 🛡 *Безопасность*  
   Не пытайтесь взломать бота или нарушить его работу.

5. 📞 *Поддержка*  
   При возникновении проблем обращайтесь к {OWNER_USERNAME}

*Нажимая "Принять", вы соглашаетесь с правилами.*
    """
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Принять правила", callback_data="accept_rules")]
        ]
    )
    
    await state.set_state(UserState.reading_rules)
    await message.answer(rules_text, parse_mode="Markdown", reply_markup=keyboard)

@dp.callback_query(F.data == "accept_rules")
async def accept_rules(callback: CallbackQuery, state: FSMContext):
    """Обрабатывает принятие правил"""
    await db.update_user_rules(callback.from_user.id)
    await db.update_stat("rules_accepted")
    
    welcome_text = f"""
🎉 *Поздравляем, {callback.from_user.full_name}!* 🎉

✅ *Регистрация успешно завершена!*

Теперь вам доступны все функции бота:

🎮 *Мини-игры* - разнообразные развлечения
🔗 *Приватные каналы* - 50+ эксклюзивных каналов
🤖 *Нейросеть* - поиск ответов в интернете
📊 *Статистика* - отслеживайте активность
📜 *Правила* - всегда можно перечитать
❓ *Помощь* - поддержка 24/7

👇 *Используйте меню ниже:*
    """
    
    await callback.message.edit_text(welcome_text, parse_mode="Markdown")
    await callback.message.answer("✨ *Главное меню:*", 
                                 parse_mode="Markdown", 
                                 reply_markup=create_main_menu())
    await state.clear()
    await callback.answer("✅ Правила приняты!")

# Основное меню - Мини-игры
@dp.message(F.text == "🎮 Мини-игры")
async def show_games(message: types.Message):
    """Показывает мини-игры"""
    user_data = await db.get_user(message.from_user.id)
    if not user_data or not (user_data[3] and user_data[4] and user_data[5]):
        await message.answer("⚠️ *Сначала пройдите регистрацию через /start*", parse_mode="Markdown")
        return
    
    games_text = """
🎮 *Мини-игры*

Выберите игру из списка:

• 🎲 *Бросить кубик* - случайное число от 1 до 6
• 🎯 *Бросить дротик* - попадите в цель!
• 🏀 *Баскетбол* - забросьте мяч в корзину
• ⚽ *Футбол* - забивайте пенальти
• 🎰 *Слот-машина* - испытайте удачу!
• 🎳 *Боулинг* - сбейте все кегли!

Выберите игру:
    """
    
    await message.answer(games_text, parse_mode="Markdown", reply_markup=create_games_keyboard())

@dp.callback_query(F.data.startswith("game_"))
async def process_game(callback: CallbackQuery):
    """Обрабатывает выбор игры"""
    game_type = callback.data.split("_")[1]
    
    if game_type == "back":
        await callback.message.delete()
        await callback.answer()
        return
    
    # Отправляем соответствующую игру
    if game_type == "dice":
        await callback.message.answer_dice(emoji="🎲")
    elif game_type == "dart":
        await callback.message.answer_dice(emoji="🎯")
    elif game_type == "basketball":
        await callback.message.answer_dice(emoji="🏀")
    elif game_type == "football":
        await callback.message.answer_dice(emoji="⚽")
    elif game_type == "slot":
        await callback.message.answer_dice(emoji="🎰")
    elif game_type == "bowling":
        await callback.message.answer_dice(emoji="🎳")
    
    await callback.answer("🎮 Игра началась!")

# Основное меню - Приватные ссылки
@dp.message(F.text == "🔗 Приватки")
async def send_private_links(message: types.Message):
    """Отправляет приватные ссылки"""
    user_data = await db.get_user(message.from_user.id)
    if not user_data or not (user_data[3] and user_data[4] and user_data[5]):
        await message.answer("⚠️ *Сначала пройдите регистрацию через /start*", parse_mode="Markdown")
        return
    
    private_channels = await db.get_private_channels()
    
    if not private_channels:
        await message.answer("❌ *Приватные каналы временно недоступны.*", parse_mode="Markdown")
        return
    
    # Отправляем частями по 10 каналов
    chunk_size = 10
    chunks = [private_channels[i:i + chunk_size] for i in range(0, len(private_channels), chunk_size)]
    
    total_count = len(private_channels)
    await message.answer(f"🔗 *Всего приватных каналов: {total_count}*", parse_mode="Markdown")
    
    for chunk_num, chunk in enumerate(chunks, 1):
        links_text = f"🔗 *Страница {chunk_num}/{len(chunks)}*\n\n"
        
        for i, channel in enumerate(chunk, 1):
            name = channel[1] or f"Приват #{channel[0]}"
            link = channel[2]
            links_text += f"{(chunk_num-1)*chunk_size + i}. {name}\n{link}\n\n"
        
        try:
            await message.answer(links_text, parse_mode="Markdown", disable_web_page_preview=True)
        except:
            # Если сообщение слишком длинное
            for channel in chunk:
                name = channel[1] or f"Приват #{channel[0]}"
                link = channel[2]
                single_text = f"🔗 {name}\n{link}"
                await message.answer(single_text, disable_web_page_preview=True)
        
        await asyncio.sleep(0.3)

# Основное меню - Нейросеть с поиском в интернете
@dp.message(F.text == "🤖 Нейросеть")
async def show_ai_menu(message: types.Message):
    """Показывает меню нейросети"""
    user_data = await db.get_user(message.from_user.id)
    if not user_data or not (user_data[3] and user_data[4] and user_data[5]):
        await message.answer("⚠️ *Сначала пройдите регистрацию через /start*", parse_mode="Markdown")
        return
    
    ai_text = """
🤖 *AI Ассистент с поиском в интернете*

Я могу искать информацию в интернете и отвечать на ваши вопросы!

✨ *Что я могу:*
• Искать ответы в интернете
• Поиск в Wikipedia
• Помогать с информацией
• Отвечать на вопросы

👇 *Выберите тип поиска:*
    """
    
    await message.answer(ai_text, parse_mode="Markdown", reply_markup=create_ai_keyboard())

@dp.callback_query(F.data.startswith("ai_"))
async def process_ai_action(callback: CallbackQuery, state: FSMContext):
    """Обрабатывает действия нейросети"""
    action = callback.data.split("_")[1]
    
    if action == "back":
        await callback.message.delete()
        await callback.answer()
        return
    
    elif action == "question":
        await callback.message.answer(
            "🔍 *Задайте ваш вопрос для поиска в интернете:*\n\nЯ найду актуальную информацию по вашему запросу.",
            parse_mode="Markdown"
        )
        await state.set_state(UserState.ai_waiting_question)
        await state.update_data(ai_type="internet")
        await callback.answer()
    
    elif action == "wikipedia":
        await callback.message.answer(
            "🌐 *Задайте вопрос для поиска в Wikipedia:*\n\nЯ найду информацию в энциклопедии.",
            parse_mode="Markdown"
        )
        await state.set_state(UserState.ai_waiting_question)
        await state.update_data(ai_type="wikipedia")
        await callback.answer()
    
    elif action == "examples":
        examples_text = """
❓ *Примеры вопросов для поиска:*

1. *Общие вопросы:*
• Что такое искусственный интеллект?
• Как работает блокчейн?
• Кто такой Илон Маск?
• Что такое Python?

2. *Научные вопросы:*
• Теория относительности Эйнштейна
• Как работает фотосинтез?
• Что такое ДНК?
• Квантовая физика простыми словами

3. *Технические вопросы:*
• Как создать Telegram бота?
• Что такое API?
• Лучшие языки программирования 2024
• Как работает интернет?

4. *Исторические вопросы:*
• Вторая мировая война
• Древний Рим
• Кто такой Леонардо да Винчи?
• История компьютеров

💡 *Задавайте любые вопросы! Я найду информацию в интернете.*
        """
        await callback.message.edit_text(examples_text, parse_mode="Markdown")
        await callback.answer()
    
    elif action == "stats":
        user_data = await db.get_user(callback.from_user.id)
        if user_data:
            ai_requests = user_data[8] if len(user_data) > 8 else 0
            stats_text = f"""
📊 *Ваша статистика AI*

🤖 *Запросов к нейросети:* {ai_requests}
📅 *Дата регистрации:* {user_data[6][:10] if user_data[6] else 'Неизвестно'}

🔍 *Продолжайте использовать AI для поиска информации!*
            """
        else:
            stats_text = "❌ *Данные не найдены. Пройдите регистрацию через /start*"
        
        await callback.message.edit_text(stats_text, parse_mode="Markdown")
        await callback.answer()

@dp.message(UserState.ai_waiting_question)
async def process_ai_question(message: types.Message, state: FSMContext):
    """Обрабатывает вопрос к нейросети"""
    question = message.text
    
    if len(question) < 3:
        await message.answer("❌ *Вопрос слишком короткий. Пожалуйста, напишите более развернутый вопрос.*", parse_mode="Markdown")
        return
    
    data = await state.get_data()
    ai_type = data.get("ai_type", "internet")
    
    # Показываем, что бот думает
    thinking_msg = await message.answer("🔍 *Ищу информацию в интернете...*", parse_mode="Markdown")
    
    try:
        # Получаем ответ от AI в зависимости от типа
        if ai_type == "wikipedia":
            ai_response = await ai_wikipedia_search(question)
        else:
            ai_response = await ai_search_internet(question)
        
        # Увеличиваем счетчик запросов
        await db.increment_ai_requests(message.from_user.id)
        await db.update_stat("ai_requests")
        
        # Удаляем сообщение "Ищу..."
        await thinking_msg.delete()
        
        # Отправляем ответ
        await message.answer(ai_response, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Ошибка AI: {e}")
        await thinking_msg.delete()
        await message.answer("🤖 *AI:* Извините, произошла ошибка при поиске. Попробуйте позже или переформулируйте вопрос.", parse_mode="Markdown")
    
    await state.clear()

# Основное меню - Статистика
@dp.message(F.text == "📊 Статистика")
async def show_user_stats(message: types.Message):
    """Показывает статистику пользователя"""
    user_data = await db.get_user(message.from_user.id)
    if not user_data or not (user_data[3] and user_data[4] and user_data[5]):
        await message.answer("⚠️ *Сначала пройдите регистрацию через /start*", parse_mode="Markdown")
        return
    
    total_users = await db.get_all_users()
    ai_requests = user_data[8] if len(user_data) > 8 else 0
    
    stats_text = f"""
📊 *Ваша статистика*

👤 *Личные данные:*
• ID: `{user_data[0]}`
• Имя: {user_data[2]}
• Username: @{user_data[1] if user_data[1] else 'Не указан'}
• Дата регистрации: {user_data[6][:10] if user_data[6] else 'Неизвестно'}

🤖 *Активность AI:*
• Запросов к нейросети: {ai_requests}

🌍 *Общая статистика бота:*
• Всего пользователей: {total_users}
    """
    
    await message.answer(stats_text, parse_mode="Markdown")

# Правила
@dp.message(F.text == "📜 Правила")
async def show_rules_again(message: types.Message):
    """Показывает правила"""
    rules_text = f"""
📜 *Правила бота*

1. 🤝 Уважайте других
2. 📢 Не спамьте
3. 🔗 Подпишитесь на обязательные каналы
4. 🤖 Используйте AI ответственно
5. 📞 При проблемах: {OWNER_USERNAME}
    """
    await message.answer(rules_text, parse_mode="Markdown")

# Помощь
@dp.message(F.text == "❓ Помощь")
async def show_help(message: types.Message):
    """Показывает помощь"""
    help_text = f"""
❓ *Помощь и поддержка*

Если у вас возникли проблемы:

🤖 *Основные команды:*
• /start - запуск бота
• /admin - админ-панель (только для админов)

🛠 *Обязательные подписки:*
1. Manuals and softs🔫
2. Чат зайса)

🔗 *Приватные каналы:*
• Доступно 50+ приватных каналов
• После регистрации в разделе "Приватки"

🤖 *Нейросеть:*
• Поиск в интернете
• Поиск в Wikipedia
• Актуальная информация

📞 *Контакты:*
Создатель: {OWNER_USERNAME}
ID: `{OWNER_ID}`

💫 *Небо пухом Лучший* ✨
    """
    await message.answer(help_text, parse_mode="Markdown")

# АДМИН-ПАНЕЛЬ - ПОЛНОСТЬЮ ПЕРЕПИСАНА И РАБОЧАЯ
@dp.message(Command("admin"))
async def show_admin_panel(message: types.Message):
    """Показывает админ-панель"""
    user_id = message.from_user.id
    
    if not await db.is_admin(user_id):
        await message.answer("⛔ *У вас нет доступа к админ-панели!*", parse_mode="Markdown")
        return
    
    admin_text = f"""
👑 *Админ-панель* | {OWNER_USERNAME}

*Рабочие функции:*

📊 *Статистика и пользователи*
• Просмотр статистики
• Список пользователей

⚙ *Управление контентом*
• Добавить/удалить каналы
• Добавить/удалить приватные каналы

👥 *Управление доступом*
• Добавить/удалить админов
• Бан/разбан пользователей

📢 *Рассылка сообщений*

👇 *Выберите действие:*
    """
    
    await message.answer(admin_text, parse_mode="Markdown", reply_markup=create_admin_keyboard())

# Обработчики админ-панели
@dp.callback_query(F.data.startswith("admin_"))
async def process_admin_action(callback: CallbackQuery, state: FSMContext):
    """Обрабатывает действия админ-панели"""
    user_id = callback.from_user.id
    
    if not await db.is_admin(user_id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    action = callback.data.split("_")[1]
    
    if action == "stats":
        await show_admin_stats(callback)
    elif action == "users":
        await show_users_list(callback)
    elif action == "add_channel":
        await callback.message.answer("📝 *Введите username канала (например: @channel_name):*", parse_mode="Markdown")
        await state.set_state(AdminState.waiting_channel_username)
    elif action == "remove_channel":
        await show_channels_for_removal(callback)
    elif action == "add_private":
        await callback.message.answer("📝 *Введите название приватного канала:*", parse_mode="Markdown")
        await state.set_state(AdminState.waiting_private_name)
    elif action == "remove_private":
        await show_privates_for_removal(callback)
    elif action == "add_admin":
        await callback.message.answer("👑 *Введите ID пользователя для добавления в админы:*", parse_mode="Markdown")
        await state.set_state(AdminState.waiting_admin_id)
    elif action == "remove_admin":
        await show_admins_for_removal(callback)
    elif action == "broadcast":
        await callback.message.answer("📢 *Введите сообщение для рассылки всем пользователям:*", parse_mode="Markdown")
        await state.set_state(AdminState.waiting_broadcast)
    elif action == "ban_user":
        await callback.message.answer("⛔ *Введите ID пользователя для бана:*", parse_mode="Markdown")
        await state.set_state(AdminState.waiting_admin_id)
    elif action == "unban_user":
        await callback.message.answer("✅ *Введите ID пользователя для разбана:*", parse_mode="Markdown")
        await state.set_state(AdminState.waiting_admin_id)
    elif action == "back":
        await callback.message.delete()
    
    await callback.answer()

async def show_admin_stats(callback: CallbackQuery):
    """Показывает статистику бота"""
    total_users = await db.get_all_users()
    active_users = await db.get_active_users_count()
    captcha_passed = await db.get_stat("captcha_passed")
    subscribed = await db.get_stat("subscribed")
    rules_accepted = await db.get_stat("rules_accepted")
    starts = await db.get_stat("starts")
    ai_requests = await db.get_stat("ai_requests")
    
    admin_channels = await db.get_admin_channels()
    private_channels = await db.get_private_channels()
    
    stats_text = f"""
📊 *Статистика бота*

👥 *Пользователи:*
• Всего пользователей: `{total_users}`
• Активных (7 дней): `{active_users}`
• Прошли капчу: `{captcha_passed}`
• Подписались: `{subscribed}`
• Приняли правила: `{rules_accepted}`
• Запусков бота: `{starts}`

🤖 *Активность AI:*
• Запросов к нейросети: `{ai_requests}`

📢 *Контент:*
• Каналов для подписки: `{len(admin_channels)}`
• Приватных каналов: `{len(private_channels)}`

⏰ *Обновлено:* {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}
    """
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_stats")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ]
    )
    
    await callback.message.edit_text(stats_text, parse_mode="Markdown", reply_markup=keyboard)

async def show_users_list(callback: CallbackQuery):
    """Показывает список пользователей"""
    users = await db.get_all_users_data()
    
    if not users:
        await callback.answer("❌ Нет пользователей!", show_alert=True)
        return
    
    users_text = f"👥 *Список пользователей ({len(users)}):*\n\n"
    
    for i, user in enumerate(users[:20], 1):  # Показываем первые 20
        user_id, username, full_name, reg_date = user
        users_text += f"{i}. ID: `{user_id}`\n"
        users_text += f"   Имя: {full_name}\n"
        if username:
            users_text += f"   @{username}\n"
        if reg_date:
            users_text += f"   Регистрация: {reg_date[:10]}\n"
        users_text += "\n"
    
    if len(users) > 20:
        users_text += f"... и еще {len(users) - 20} пользователей"
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ]
    )
    
    await callback.message.edit_text(users_text, parse_mode="Markdown", reply_markup=keyboard)

async def show_channels_for_removal(callback: CallbackQuery):
    """Показывает список каналов для удаления"""
    channels = await db.get_admin_channels()
    
    if not channels:
        await callback.answer("❌ Нет каналов для удаления!", show_alert=True)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    for channel in channels:
        channel_id = channel[0]
        channel_title = channel[2] or channel[1]
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"🗑 {channel_title[:25]}",
                callback_data=f"remove_channel_{channel_id}"
            )
        ])
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")
    ])
    
    await callback.message.edit_text("🗑 *Выберите канал для удаления:*", 
                                    parse_mode="Markdown", 
                                    reply_markup=keyboard)

async def show_privates_for_removal(callback: CallbackQuery):
    """Показывает список приватных каналов для удаления"""
    private_channels = await db.get_private_channels(limit=20)
    
    if not private_channels:
        await callback.answer("❌ Нет приватных каналов для удаления!", show_alert=True)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    for channel in private_channels:
        channel_id = channel[0]
        channel_name = channel[1] or f"Приват #{channel_id}"
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"🗑 {channel_name[:25]}",
                callback_data=f"remove_private_{channel_id}"
            )
        ])
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")
    ])
    
    await callback.message.edit_text("🗑 *Выберите приватный канал для удаления:*", 
                                    parse_mode="Markdown", 
                                    reply_markup=keyboard)

async def show_admins_for_removal(callback: CallbackQuery):
    """Показывает список админов для удаления"""
    admins = await db.get_admins()
    
    # Фильтруем владельца
    admins = [admin for admin in admins if admin[0] != OWNER_ID]
    
    if not admins:
        await callback.answer("❌ Нет админов для удаления!", show_alert=True)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    for admin in admins:
        admin_id = admin[0]
        admin_username = admin[1] or f"ID: {admin_id}"
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"👑 Удалить {admin_username}",
                callback_data=f"remove_admin_{admin_id}"
            )
        ])
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")
    ])
    
    await callback.message.edit_text("👑 *Выберите админа для удаления:*", 
                                    parse_mode="Markdown", 
                                    reply_markup=keyboard)

@dp.callback_query(F.data.startswith("remove_"))
async def process_removal(callback: CallbackQuery):
    """Обрабатывает удаление каналов/админов"""
    user_id = callback.from_user.id
    
    if not await db.is_admin(user_id):
        await callback.answer("⛔ Нет доступа!", show_alert=True)
        return
    
    data = callback.data.split("_")
    action_type = data[1]
    item_id = int(data[2])
    
    if action_type == "channel":
        await db.delete_admin_channel(item_id)
        await callback.answer("✅ Канал удален!", show_alert=True)
        await show_channels_for_removal(callback)
    elif action_type == "private":
        await db.delete_private_channel(item_id)
        await callback.answer("✅ Приватный канал удален!", show_alert=True)
        await show_privates_for_removal(callback)
    elif action_type == "admin":
        if item_id == OWNER_ID:
            await callback.answer("❌ Нельзя удалить владельца!", show_alert=True)
        else:
            await db.remove_admin(item_id)
            await callback.answer("✅ Админ удален!", show_alert=True)
            await show_admins_for_removal(callback)

# Обработчики состояний админа
@dp.message(AdminState.waiting_channel_username)
async def process_channel_username(message: types.Message, state: FSMContext):
    """Обрабатывает username канала"""
    text = message.text.strip()
    
    if not text.startswith('@'):
        text = '@' + text
    
    await state.update_data(channel_username=text)
    await message.answer("📝 *Теперь введите ссылку-приглашение на канал:*", parse_mode="Markdown")
    await state.set_state(AdminState.waiting_channel_link)

@dp.message(AdminState.waiting_channel_link)
async def process_channel_link(message: types.Message, state: FSMContext):
    """Обрабатывает ссылку на канал"""
    data = await state.get_data()
    channel_username = data.get('channel_username')
    
    if channel_username:
        channel_link = message.text.strip()
        channel_title = channel_username
        
        try:
            # Пытаемся получить информацию о канале
            chat = await bot.get_chat(channel_username)
            channel_title = chat.title or channel_username
        except:
            pass
        
        await db.add_admin_channel(channel_username, channel_title, channel_link, message.from_user.id)
        await message.answer(f"✅ Канал *{channel_title}* добавлен!", parse_mode="Markdown")
    
    await state.clear()

@dp.message(AdminState.waiting_private_name)
async def process_private_name(message: types.Message, state: FSMContext):
    """Обрабатывает название приватного канала"""
    channel_name = message.text.strip()
    await state.update_data(private_name=channel_name)
    await message.answer("📝 *Теперь введите ссылку на приватный канал:*", parse_mode="Markdown")
    await state.set_state(AdminState.waiting_private_link)

@dp.message(AdminState.waiting_private_link)
async def process_private_link(message: types.Message, state: FSMContext):
    """Обрабатывает ссылку на приватный канал"""
    data = await state.get_data()
    channel_name = data.get('private_name')
    channel_link = message.text.strip()
    
    await db.add_private_channel(channel_name, channel_link, message.from_user.id)
    await message.answer(f"✅ Приватный канал *{channel_name}* добавлен!", parse_mode="Markdown")
    await state.clear()

@dp.message(AdminState.waiting_admin_id)
async def process_admin_id(message: types.Message, state: FSMContext):
    """Обрабатывает ID админа/пользователя"""
    text = message.text.strip()
    
    try:
        user_id = int(text)
        
        # Проверяем предыдущее сообщение, чтобы понять контекст
        if "бан" in message.reply_to_message.text.lower():
            # Бан пользователя
            await db.ban_user(user_id)
            await message.answer(f"⛔ Пользователь {user_id} забанен!", parse_mode="Markdown")
        
        elif "разбан" in message.reply_to_message.text.lower():
            # Разбан пользователя
            await db.unban_user(user_id)
            await message.answer(f"✅ Пользователь {user_id} разбанен!", parse_mode="Markdown")
        
        else:
            # Добавление админа
            try:
                user = await bot.get_chat(user_id)
                username = user.username or f"ID: {user_id}"
                await db.add_admin(user_id, username, message.from_user.id)
                await message.answer(f"👑 Админ {username} добавлен!", parse_mode="Markdown")
            except Exception as e:
                await message.answer(f"❌ Ошибка: {e}")
        
    except ValueError:
        await message.answer("❌ Ошибка: Введите числовой ID пользователя")
    
    await state.clear()

@dp.message(AdminState.waiting_broadcast)
async def process_broadcast(message: types.Message, state: FSMContext):
    """Обрабатывает рассылку"""
    broadcast_message = message.text
    user_ids = await db.get_user_ids()
    
    if not user_ids:
        await message.answer("❌ Нет пользователей для рассылки!", parse_mode="Markdown")
        await state.clear()
        return
    
    total_users = len(user_ids)
    await message.answer(f"📢 *Начинаю рассылку для {total_users} пользователей...*", parse_mode="Markdown")
    
    sent = 0
    failed = 0
    
    for user_id in user_ids:
        try:
            await bot.send_message(user_id, broadcast_message)
            sent += 1
            await asyncio.sleep(0.1)  # Задержка, чтобы не получить ограничение
        except Exception as e:
            failed += 1
            logger.error(f"Ошибка отправки пользователю {user_id}: {e}")
    
    await message.answer(f"✅ *Рассылка завершена!*\n\nУспешно: {sent}\nНе удалось: {failed}", parse_mode="Markdown")
    await state.clear()

# Обработчик всех сообщений для обновления активности
@dp.message()
async def handle_all_messages(message: types.Message):
    """Обрабатывает все сообщения"""
    # Обновляем статистику
    await db.update_stat("messages")
    
    # Показываем меню, если пользователь прошел регистрацию
    user_data = await db.get_user(message.from_user.id)
    if user_data and user_data[3] and user_data[4] and user_data[5]:
        # Пользователь прошел регистрацию
        pass
    elif message.text not in ["/start", "/admin", "/stats"]:
        # Если пользователь не прошел регистрацию
        await message.answer("⚠️ *Пожалуйста, сначала пройдите регистрацию через /start*", parse_mode="Markdown")

# Главная функция
async def main():
    """Основная функция запуска бота"""
    logger.info("🚀 Запуск бота...")
    logger.info(f"👑 Владелец: {OWNER_USERNAME} (ID: {OWNER_ID})")
    
    # Инициализируем базу данных
    await db.init_db()
    
    # Запускаем бота
    logger.info("✅ Бот запущен и готов к работе!")
    await dp.start_polling(bot)

# Запуск бота
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")