"""Кроки створення оголошення (FSM)."""

from aiogram.fsm.state import State, StatesGroup


class AdForm(StatesGroup):
    category = State()
    subcategory = State()
    photos = State()
    title = State()
    description = State()
    price = State()
    price_value = State()
    city = State()
    delivery = State()
    contact = State()
    preview = State()


STEP_STATE = {
    "category": AdForm.category,
    "subcategory": AdForm.subcategory,
    "photos": AdForm.photos,
    "title": AdForm.title,
    "description": AdForm.description,
    "price": AdForm.price,
    "price_value": AdForm.price_value,
    "city": AdForm.city,
    "delivery": AdForm.delivery,
    "contact": AdForm.contact,
    "preview": AdForm.preview,
}
