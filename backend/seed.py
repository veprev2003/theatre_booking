"""Создаёт базу и таблицы, заполняет тестовыми данными.  Запуск: python backend/seed.py"""
from config import Config
import db
from applog import get_error_logger

try:
    db.init_db(Config.DATABASE_URL)
except Exception:
    get_error_logger().exception("Не удалось создать таблицы или загрузить данные")
    print("ОШИБКА: не удалось подготовить базу данных. Подробности в logs/errors.log")
    raise
print("База данных готова. Администратор: admin123 / Admin123!, пользователи: ivan2026, anna2026 / User12345")
