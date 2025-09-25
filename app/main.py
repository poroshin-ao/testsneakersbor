import asyncio 
from app.config import BOT_TOKEN
from aiogram import Bot, Dispatcher
from app.handlers import user, admin  # ← импортируем admin


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.include_router(user.router)
    dp.include_router(admin.router)  # ← подключаем

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())