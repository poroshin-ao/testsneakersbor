# app/keyboards.py
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

def admin_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👀 Показать каталог", callback_data="admin_catalog")],
        [InlineKeyboardButton(text="➕ Добавить товар", callback_data="admin_add_product")]
    ])

def admin_product_list(products) -> InlineKeyboardMarkup:
    buttons = []
    for p in products:
        buttons.append([
            InlineKeyboardButton(text=p["name"], callback_data=f"admin_view_{p['id']}"),
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"admin_del_confirm_{p['id']}")
        ])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def admin_product_card(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑 Удалить товар", callback_data=f"admin_del_confirm_{product_id}")],
        [InlineKeyboardButton(text="⬅️ Назад к каталогу", callback_data="admin_catalog")]
    ])

def cancel_button() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="admin_cancel")]
    ])

def confirm_delete_keyboard(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"admin_delete_{product_id}"),
            InlineKeyboardButton(text="❌ Нет", callback_data=f"admin_view_{product_id}")
        ]
    ])

# --- Главное меню пользователя ---
def user_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👟 Каталог", callback_data="user_catalog")],
        [InlineKeyboardButton(text="🛒 Корзина", callback_data="user_cart")]
    ])

def catalog_list(products) -> InlineKeyboardMarkup:
    n_product = len(products)
    buttons = []
    for i in range(n_product):
        buttons.append([InlineKeyboardButton(text=products[i]["name"]+"  "+str(products[i]["price"])+"р",
            callback_data=f"user_view_{products[i]['id']}_{-1}_{-1}")])
        
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="user_start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def product_card(product_id: int, left_product_id: int, right_product_id: int) -> InlineKeyboardMarkup:
    pag_buttons = []
    if left_product_id > 0:
        pag_buttons.append(InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data=f"user_view_{left_product_id}_{-1}_{product_id}"
        ))
    if right_product_id > 0:
        pag_buttons.append(InlineKeyboardButton(
            text="Вперёд ➡️",
            callback_data=f"user_view_{right_product_id}_{product_id}_{-1}"
        ))

    buttons = [pag_buttons,
        [InlineKeyboardButton(text="🛒 Добавить в корзину", callback_data=f"add_to_cart_{product_id}")],
        [InlineKeyboardButton(text="⬅️ Назад к каталогу", callback_data="user_catalog")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def cart_list(items) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(text=item["name"], callback_data=f"cart_view_{item['id']}"),
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"remove_from_cart_{item['id']}")
        ]
        for item in items
    ]
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="user_start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def cart_item_card(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗑 Удалить из корзины", callback_data=f"remove_from_cart_{product_id}")],
        [InlineKeyboardButton(text="⬅️ Назад к корзине", callback_data="user_cart")]
    ])