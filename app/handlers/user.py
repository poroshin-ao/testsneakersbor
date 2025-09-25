# app/handlers/user.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from app.database import get_connection
from app.keyboards import (
    user_main_menu,
    catalog_list,
    product_card,
    cart_list,
    cart_item_card
)
from aiogram.exceptions import TelegramBadRequest

router = Router(name="user")

@router.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Добро пожаловать в магазин кроссовок! 👟\nВыберите действие:",
        reply_markup=user_main_menu()
    )

@router.callback_query(F.data == "user_start")
async def back_to_start(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(
        "Добро пожаловать в магазин кроссовок! 👟\nВыберите действие:",
        reply_markup=user_main_menu()
    )

# --- Каталог ---
@router.callback_query(F.data == "user_catalog")
async def show_catalog(callback: CallbackQuery):
    await callback.answer()
    conn = await get_connection()
    try:
        rows = await conn.fetch("SELECT id, name, price FROM products ORDER BY name")
        if not rows:
            await callback.message.edit_text("Каталог пуст.", reply_markup=user_main_menu())
            return
        try:
            await callback.message.edit_text("Выберите модель:", reply_markup=catalog_list(rows))
        except TelegramBadRequest as e:
            if "there is no text in the message to edit" in str(e):
                await callback.message.delete()
                await callback.message.answer("Выберите модель:", reply_markup=catalog_list(rows))
        else:
            raise
    finally:
        await conn.close()

@router.callback_query(F.data.startswith("user_view_"))
async def view_product(callback: CallbackQuery):
    await callback.answer()
    product_id = int(callback.data.split("_")[2])
    left_product_id = int(callback.data.split("_")[3])
    right_product_id = int(callback.data.split("_")[4])
    conn = await get_connection()
    try:
        p = await conn.fetchrow(
            "SELECT name, price, image_file_id FROM products WHERE id = $1", product_id
        )
        if not p:
            await callback.message.edit_text("Товар не найден.", reply_markup=user_main_menu())
            return
        
        if left_product_id < 0:
            lp = await conn.fetchrow(
                "SELECT id FROM products WHERE id < $1 ORDER BY id DESC LIMIT 1;", product_id
            )
            if lp:
                left_product_id = lp['id']
        
        if right_product_id < 0:
            rp = await conn.fetchrow(
                "SELECT id FROM products WHERE id > $1 ORDER BY id LIMIT 1;", product_id
            )
            if rp:
                right_product_id = rp['id']

        caption = f"{p['name']}\nЦена: {p['price']} ₽"
        if p["image_file_id"]:
            await callback.message.delete()
            sent = await callback.message.answer_photo(
                photo=p["image_file_id"],
                caption=caption,
                reply_markup=product_card(product_id, left_product_id, right_product_id)
            )
        else:
            await callback.message.edit_text(caption, reply_markup=product_card(product_id, left_product_id, right_product_id))
    finally:
        await conn.close()

@router.callback_query(F.data.startswith("add_to_cart_"))
async def add_to_cart(callback: CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    product_id = int(callback.data.split("_")[3])
    conn = await get_connection()
    try:
        # INSERT OR IGNORE (уникальность по user_id + product_id)
        await conn.execute(
            "INSERT INTO cart (user_id, product_id) VALUES ($1, $2) ON CONFLICT DO NOTHING",
            user_id, product_id
        )
        try:
            await callback.message.edit_text("✅ Товар добавлен в корзину!", reply_markup=user_main_menu())
        except TelegramBadRequest as e:
            if "there is no text in the message to edit" in str(e):
                await callback.message.delete()
                await callback.message.answer("✅ Товар добавлен в корзину!", reply_markup=user_main_menu())
        else:
            raise
    finally:
        await conn.close()

# --- Корзина ---
@router.callback_query(F.data == "user_cart")
async def show_cart(callback: CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    conn = await get_connection()
    try:
        rows = await conn.fetch("""
            SELECT p.id, p.name
            FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = $1
            ORDER BY p.name
        """, user_id)

        if not rows:
            await callback.message.edit_text("Ваша корзина пуста.", reply_markup=user_main_menu())
            return

        try:
            await callback.message.edit_text("🛒 Ваша корзина:", reply_markup=cart_list(rows))
        except TelegramBadRequest as e:
            if "there is no text in the message to edit" in str(e):
                await callback.message.delete()
                await callback.message.answer("🛒 Ваша корзина:", reply_markup=cart_list(rows))
        else:
            raise
    finally:
        await conn.close()

@router.callback_query(F.data.startswith("cart_view_"))
async def view_cart_item(callback: CallbackQuery):
    await callback.answer()
    product_id = int(callback.data.split("_")[2])
    conn = await get_connection()
    try:
        p = await conn.fetchrow(
            "SELECT name, price, image_file_id FROM products WHERE id = $1", product_id
        )
        if not p:
            await callback.message.edit_text("Товар не найден.", reply_markup=user_main_menu())
            return

        caption = f"{p['name']}\nЦена: {p['price']} ₽"
        if p["image_file_id"]:
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=p["image_file_id"],
                caption=caption,
                reply_markup=cart_item_card(product_id)
            )
        else:
            await callback.message.edit_text(caption, reply_markup=cart_item_card(product_id))
    finally:
        await conn.close()

@router.callback_query(F.data.startswith("remove_from_cart_"))
async def remove_from_cart(callback: CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    product_id = int(callback.data.split("_")[3])
    conn = await get_connection()
    try:
        await conn.execute(
            "DELETE FROM cart WHERE user_id = $1 AND product_id = $2",
            user_id, product_id
        )
        await callback.message.edit_text("🗑 Товар удалён из корзины.", reply_markup=user_main_menu())
    finally:
        await conn.close()