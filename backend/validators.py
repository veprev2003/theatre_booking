"""Проверка данных форм (на сервере)."""
import re

LOGIN_RE = re.compile(r"^[A-Za-z0-9]{6,50}$")
PHONE_RE = re.compile(r"^8\(\d{3}\)\d{3}-\d{2}-\d{2}$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-zА-Яа-яЁё-]+(?: [A-Za-zА-Яа-яЁё-]+)+$")

PAYMENTS = {"cash": "Наличные", "card": "Банковская карта", "online": "Онлайн-платёж"}
MAX_TICKETS = 10


def validate_registration(values, login_exists):
    """Возвращает словарь ошибок {поле: текст}. Все поля обязательны."""
    errors = {}
    login = values.get("login", "").strip()
    password = values.get("password", "")
    full_name = " ".join(values.get("full_name", "").split())
    phone = values.get("phone", "").strip()
    email = values.get("email", "").strip()

    if not login:
        errors["login"] = "Введите логин."
    elif not LOGIN_RE.match(login):
        errors["login"] = "Логин: только латиница и цифры, не короче 6 символов."
    elif login_exists(login):
        errors["login"] = "Этот логин уже занят."
    if not password:
        errors["password"] = "Введите пароль."
    elif len(password) < 8:
        errors["password"] = "Пароль не короче 8 символов."
    if not full_name:
        errors["full_name"] = "Введите ФИО."
    elif not NAME_RE.match(full_name):
        errors["full_name"] = "ФИО: минимум два слова, только буквы."
    if not phone:
        errors["phone"] = "Введите телефон."
    elif not PHONE_RE.match(phone):
        errors["phone"] = "Телефон в формате 8(XXX)XXX-XX-XX."
    if not email:
        errors["email"] = "Введите e-mail."
    elif not EMAIL_RE.match(email) or len(email) > 100:
        errors["email"] = "Введите корректный e-mail."
    return errors


def validate_request_form(values, valid_performance_ids):
    """Проверка формы заявки. Возвращает (ошибки, очищенные значения)."""
    errors, clean = {}, {}
    try:
        clean["performance_id"] = int(values.get("performance_id", ""))
        if clean["performance_id"] not in valid_performance_ids:
            raise ValueError
    except ValueError:
        errors["performance_id"] = "Выберите спектакль из списка."
    try:
        clean["tickets_qty"] = int(values.get("tickets_qty", ""))
        if not 1 <= clean["tickets_qty"] <= MAX_TICKETS:
            raise ValueError
    except ValueError:
        errors["tickets_qty"] = "Количество билетов: от 1 до %d." % MAX_TICKETS
    clean["payment"] = values.get("payment", "")
    if clean["payment"] not in PAYMENTS:
        errors["payment"] = "Выберите способ оплаты."
    return errors, clean
