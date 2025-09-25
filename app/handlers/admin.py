# app/handlers/admin.py
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command
from aiogram.exceptions import TelegramBadRequest
from app.config import ADMIN_USER_IDS
from app.database import get_connection
from app.keyboards import admin_main_menu, admin_product_list, admin_product_card, cancel_button, confirm_delete_keyboard
from app.states import AddProduct

router = Router(name="admin")
router.message.filter(lambda msg: msg.from_user.id in ADMIN_USER_IDS)
router.callback_query.filter(lambda cb: cb.from_user.id in ADMIN_USER_IDS)

# --- /admin → одно сообщение с кнопками ---
@router.message(Command("admin"))
async def cmd_admin(message: Message):
    await message.answer("🛠 Админ-панель", reply_markup=admin_main_menu())

# --- Навигация ---
@router.callback_query(F.data == "admin_menu")
async def back_to_admin(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text("🛠 Админ-панель", reply_markup=admin_main_menu())

# --- Каталог (всё в одном сообщении) ---
@router.callback_query(F.data == "admin_catalog")
async def show_catalog(callback: CallbackQuery):
    await callback.answer()
    conn = await get_connection()
    try:
        rows = await conn.fetch("SELECT id, name FROM products ORDER BY id")
        if not rows:
            text = "📦 Каталог пуст."
            kb = admin_main_menu()
        else:
            text = "📦 Выберите товар для просмотра или удаления:"
            kb = admin_product_list(rows)
        try:
            await callback.message.edit_text(text, reply_markup=kb)
        except TelegramBadRequest as e:
            if "there is no text in the message to edit" in str(e):
                await callback.message.delete()
                await callback.message.answer(text, reply_markup=kb)
            else:
                raise
    finally:
        await conn.close()

# --- Просмотр товара (в том же сообщении или с фото) ---
@router.callback_query(F.data.startswith("admin_view_"))
async def view_product(callback: CallbackQuery):
    await callback.answer()
    product_id = int(callback.data.split("_")[2])
    conn = await get_connection()
    try:
        p = await conn.fetchrow(
            "SELECT name, price, image_file_id FROM products WHERE id = $1", product_id
        )
        if not p:
            await callback.message.edit_text("Товар не найден.", reply_markup=admin_main_menu())
            return

        caption = f"{p['name']}\nЦена: {p['price']} ₽"
        if p["image_file_id"]:
            # Удаляем старое сообщение и отправляем фото + кнопки
            await callback.message.delete()
            sent = await callback.message.answer_photo(
                photo=p["image_file_id"],
                caption=caption,
                reply_markup=admin_product_card(product_id)
            )
        else:
            await callback.message.edit_text(caption, reply_markup=admin_product_card(product_id))
    finally:
        await conn.close()

# --- Подтверждение и удаление ---
@router.callback_query(F.data.startswith("admin_del_confirm_"))
async def confirm_delete(callback: CallbackQuery):
    await callback.answer()
    pid = int(callback.data.split("_")[3])
    conn = await get_connection()
    try:
        name = await conn.fetchval("SELECT name FROM products WHERE id = $1", pid)
        if not name:
            await callback.message.edit_text("Товар уже удалён.", reply_markup=admin_main_menu())
            return
        try:
            await callback.message.edit_text(
            f"❓ Удалить {name}?",
            reply_markup=confirm_delete_keyboard(pid))
        except TelegramBadRequest as e:
            if "there is no text in the message to edit" in str(e):
                await callback.message.delete()
                await callback.message.answer(
                    f"❓ Удалить {name}?",
                    reply_markup=confirm_delete_keyboard(pid))
            else:
                raise
    finally:
        await conn.close()

@router.callback_query(F.data.startswith("admin_delete_"))
async def delete_product(callback: CallbackQuery):
    await callback.answer()
    pid = int(callback.data.split("_")[2])
    conn = await get_connection()
    try:
        await conn.execute("DELETE FROM products WHERE id = $1", pid)
        await callback.message.edit_text("✅ Товар удалён.", reply_markup=admin_main_menu())
    finally:
        await conn.close()

# --- Добавление товара (FSM, но с редактированием сообщения) ---
@router.callback_query(F.data == "admin_add_product")
async def start_add(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_text("✏️ Введите название товара:", reply_markup=cancel_button())
    await state.set_state(AddProduct.name)

@router.message(AddProduct.name)
async def process_name(message: Message, state: FSMContext):
    if not message.text or not message.text.strip():
        await message.reply("Название не может быть пустым.", reply_markup=cancel_button())
        return
    await state.update_data(name=message.text.strip())
    # Редактируем последнее сообщение от бота (если оно есть)
    await message.answer("💰 Введите цену (целое число):", reply_markup=cancel_button())
    await state.set_state(AddProduct.price)

@router.message(AddProduct.price)
async def process_price(message: Message, state: FSMContext):
    if not message.text or not message.text.isdigit():
        await message.reply("Цена должна быть числом.", reply_markup=cancel_button())
        return
    price = int(message.text)
    if price <= 0:
        await message.reply("Цена должна быть > 0.", reply_markup=cancel_button())
        return
    await state.update_data(price=price)
    await message.answer("🖼 Отправьте фото товара:", reply_markup=cancel_button())
    await state.set_state(AddProduct.photo)

@router.message(AddProduct.photo, F.photo)
async def process_photo(message: Message, state: FSMContext, bot: Bot):
    photo = message.photo[-1]
    file_id = photo.file_id
    data = await state.get_data()

    conn = await get_connection()
    try:
        await conn.execute(
            "INSERT INTO products (name, price, image_file_id) VALUES ($1, $2, $3)",
            data["name"], data["price"], file_id
        )
        await message.answer("✅ Товар добавлен!", reply_markup=admin_main_menu())
    finally:
        await conn.close()
        await state.clear()

@router.callback_query(F.data == "admin_cancel")
async def cancel(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.edit_text("❌ Отменено.", reply_markup=admin_main_menu())