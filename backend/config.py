"""Настройки приложения."""
import os

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret")
    # Если .env нет, сайт стартует на SQLite (только для быстрой проверки).
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///theatre.db")
