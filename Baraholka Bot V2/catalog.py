"""Категорії, підкатегорії та визначення категорії за назвою гілки."""

CATEGORIES = [
    {
        "key": "техніка",
        "title": "📱 Техніка",
        "subs": ["Телефони", "Комп'ютери", "Побутова техніка", "Інше"],
    },
    {
        "key": "авто",
        "title": "🚗 Авто",
        "subs": ["Запчастини", "Диски та шини", "Аксесуари", "Інше"],
    },
    {
        "key": "одяг",
        "title": "👕 Одяг",
        "subs": ["Чоловіче", "Жіноче", "Дитяче", "Взуття", "Інше"],
    },
    {
        "key": "ігри",
        "title": "🎮 Ігри",
        "subs": ["Консолі", "Ігри", "Аксесуари", "Інше"],
    },
    {
        "key": "інше",
        "title": "📦 Інше",
        "subs": [],
    },
]

CATEGORY_TITLE = {c["key"]: c["title"] for c in CATEGORIES}

# Гілки, у яких бот не працює і не видаляє повідомлення.
IGNORED_TOPIC_WORDS = ("правила", "спілкування", "загальне", "флуд", "offtop")

# Ключові слова для автовизначення категорії за назвою теми.
TOPIC_KEYWORDS = {
    "техніка": ("техніка", "техника", "технік", "електроніка"),
    "авто": ("авто", "автомобіл", "машин"),
    "одяг": ("одяг", "одеж", "взуття", "речі"),
    "ігри": ("ігри", "игри", "ігр", "консол"),
    "інше": ("інше", "прочее", "різне", "всякое"),
}


def detect_category(topic_name: str):
    """Повертає ключ категорії за назвою гілки або None."""
    if not topic_name:
        return None
    low = " ".join(topic_name.lower().split())
    for word in IGNORED_TOPIC_WORDS:
        if word in low:
            return None
    for key, words in TOPIC_KEYWORDS.items():
        if any(word in low for word in words):
            return key
    return None


def subcategories(category_key: str):
    for cat in CATEGORIES:
        if cat["key"] == category_key:
            return cat["subs"]
    return []
