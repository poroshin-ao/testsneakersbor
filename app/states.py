# app/states.py
from aiogram.fsm.state import State, StatesGroup

class AddProduct(StatesGroup):
    name = State()
    price = State()
    photo = State()