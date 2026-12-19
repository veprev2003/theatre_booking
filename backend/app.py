"""Театр: репертуар и билеты. Модуль 2 — адаптивный интерфейс, проверка логина, фильтры админ-панели."""
import logging
import os
import secrets
from datetime import datetime
from functools import wraps
from logging.handlers import RotatingFileHandler

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import db
from applog import get_error_logger
from config import ROOT, Config
from validators import (LOGIN_RE, PAYMENTS, validate_registration,
                        validate_request_form)

PER_PAGE = 10
REQUEST_COLUMNS = """
    SELECT r.id, r.tickets_qty, r.payment, r.status_id, r.created_at,
           u.full_name, u.login, pr.title, p.starts_at, p.base_price,
           h.name AS hall_name, s.name AS status_name,
           r.tickets_qty * p.base_price AS total
"""
REQUEST_FROM = """
    FROM requests r
    JOIN users u ON u.id = r.user_id
    JOIN performances p ON p.id = r.performance_id
    JOIN productions pr ON pr.id = p.production_id
    JOIN halls h ON h.id = p.hall_id
    JOIN status s ON s.id = r.status_id
"""
REQUEST_SELECT = REQUEST_COLUMNS + REQUEST_FROM


def setup_logging():
    """Действия администратора пишутся в logs/admin.log."""
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    logger = logging.getLogger("admin_actions")
    if logger.handlers:
        return
    handler = RotatingFileHandler(os.path.join(ROOT, "logs", "admin.log"),
                                  maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def upcoming_performances():
    """Спектакли, которые ещё не начались (для афиши и формы заявки)."""
    return db.query("""
        SELECT p.id, p.starts_at, p.base_price, pr.title, pr.genre, pr.age_rating,
               pr.duration_min, h.name AS hall_name
        FROM performances p
        JOIN productions pr ON pr.id = p.production_id
        JOIN halls h ON h.id = p.hall_id
        WHERE p.starts_at >= ?
        ORDER BY p.starts_at""", (now_str(),))


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.user is None:
            flash("Войдите в систему.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def create_app():
    app = Flask(__name__,
                static_folder=os.path.join(ROOT, "frontend", "static"),
                template_folder=os.path.join(ROOT, "frontend", "templates"))
    app.config.from_object(Config)
    setup_logging()
    app.teardown_appcontext(db.close_db)

    @app.before_request
    def load_user_and_check_csrf():
        g.user = None
        if session.get("uid"):
            g.user = db.query("SELECT id, login, full_name, role FROM users WHERE id = ?",
                              (session["uid"],), one=True)
            if g.user is None:
                session.clear()
        if request.method == "POST":
            token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf", "")
            if not expected or not token or not secrets.compare_digest(token, expected):
                abort(400)

    @app.context_processor
    def inject_globals():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return {"csrf_token": lambda: session["csrf"], "current_user": g.user,
                "PAYMENTS": PAYMENTS}

    @app.template_filter("dt")
    def format_datetime(value, fmt="%d.%m.%Y %H:%M"):
        if isinstance(value, str):
            value = datetime.strptime(value[:19], "%Y-%m-%d %H:%M:%S")
        return value.strftime(fmt)

    @app.template_filter("money")
    def format_money(value):
        return "{:,.0f}".format(float(value)).replace(",", " ") + " ₽"

    # ---------- афиша ----------
    @app.route("/")
    def index():
        return render_template("index.html", performances=upcoming_performances())

    # ---------- регистрация и вход ----------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("dashboard"))
        values, errors = request.form.to_dict(), {}
        if request.method == "POST":
            errors = validate_registration(
                values, lambda login: db.query("SELECT id FROM users WHERE login = ?",
                                               (login,), one=True) is not None)
            if not errors:
                db.execute(
                    "INSERT INTO users (login, password_hash, full_name, phone, email, role, created_at)"
                    " VALUES (?, ?, ?, ?, ?, 'user', ?)",
                    (values["login"].strip(),
                     generate_password_hash(values["password"], method="pbkdf2:sha256"),
                     " ".join(values["full_name"].split()), values["phone"].strip(),
                     values["email"].strip(), now_str()))
                flash("Регистрация прошла успешно. Теперь войдите.", "success")
                return redirect(url_for("login"))
        return render_template("register.html", values=values, errors=errors)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("dashboard"))
        values, error = request.form.to_dict(), None
        if request.method == "POST":
            login_value, password = values.get("login", "").strip(), values.get("password", "")
            if not login_value or not password:
                error = "Введите логин и пароль."
            else:
                user = db.query("SELECT id, password_hash, role FROM users WHERE login = ?",
                                (login_value,), one=True)
                if user is None or not check_password_hash(user["password_hash"], password):
                    error = "Неверный логин или пароль."
                else:
                    session.clear()
                    session["uid"] = user["id"]
                    return redirect(url_for("admin_panel" if user["role"] == "admin" else "dashboard"))
        return render_template("login.html", values=values, error=error)

    @app.post("/logout")
    def logout():
        session.clear()
        flash("Вы вышли из системы.", "info")
        return redirect(url_for("index"))

    @app.route("/api/check-login")
    def check_login():
        """Проверка логина при регистрации: формат и уникальность."""
        login_value = request.args.get("login", "").strip()
        if not LOGIN_RE.match(login_value):
            return jsonify(login=login_value, available=False,
                           message="Логин: только латиница и цифры, не короче 6 символов.")
        taken = db.query("SELECT id FROM users WHERE login = ?", (login_value,), one=True)
        return jsonify(login=login_value, available=taken is None,
                       message="Этот логин уже занят." if taken else "")

    # ---------- кабинет пользователя ----------
    def render_dashboard(errors=None, values=None):
        my_requests = db.query(REQUEST_SELECT + " WHERE r.user_id = ?"
                               " ORDER BY r.created_at DESC, r.id DESC", (g.user["id"],))
        return render_template("dashboard.html", my_requests=my_requests,
                               performances=upcoming_performances(),
                               errors=errors or {}, values=values or {})

    @app.route("/dashboard")
    @login_required
    def dashboard():
        return render_dashboard()

    @app.route("/new-request", methods=["GET", "POST"])
    @login_required
    def new_request():
        if request.method == "GET":
            return redirect(url_for("dashboard"))
        values = request.form.to_dict()
        errors, clean = validate_request_form(
            values, [p["id"] for p in upcoming_performances()])
        if errors:
            return render_dashboard(errors, values)
        db.execute("INSERT INTO requests (user_id, performance_id, status_id, tickets_qty,"
                   " payment, created_at) VALUES (?, ?, 1, ?, ?, ?)",
                   (g.user["id"], clean["performance_id"], clean["tickets_qty"],
                    clean["payment"], now_str()))
        flash("Заявка создана со статусом «Новая».", "success")
        return redirect(url_for("dashboard"))

    # ---------- панель администратора ----------
    @app.route("/admin")
    @admin_required
    def admin_panel():
        filters = {"q": request.args.get("q", "").strip()[:100],
                   "status": request.args.get("status", "")}
        where, params = [], []
        if filters["q"]:
            where.append("(u.full_name LIKE ? OR u.login LIKE ? OR pr.title LIKE ?)")
            params += ["%" + filters["q"] + "%"] * 3
        if filters["status"].isdigit():
            where.append("r.status_id = ?")
            params.append(int(filters["status"]))
        condition = (" WHERE " + " AND ".join(where)) if where else ""
        total = db.query("SELECT COUNT(*) AS n" + REQUEST_FROM + condition, params, one=True)["n"]
        pages = max(1, -(-total // PER_PAGE))
        page = min(max(request.args.get("page", 1, type=int), 1), pages)
        rows = db.query(REQUEST_SELECT + condition + " ORDER BY r.created_at DESC, r.id DESC"
                        " LIMIT ? OFFSET ?", params + [PER_PAGE, (page - 1) * PER_PAGE])
        statuses = db.query("SELECT id, name FROM status ORDER BY id")

        def page_url(number):
            args = {k: v for k, v in filters.items() if v}
            return url_for("admin_panel", page=number, **args)

        return render_template("admin.html", rows=rows, statuses=statuses, filters=filters,
                               total=total, page=page, pages=pages, page_url=page_url,
                               back_url=page_url(page))

    @app.post("/admin/set-status/<int:req_id>")
    @admin_required
    def set_status(req_id):
        status = db.query("SELECT id, name FROM status WHERE id = ?",
                          (request.form.get("status_id", type=int),), one=True)
        if status is None or db.query("SELECT id FROM requests WHERE id = ?",
                                      (req_id,), one=True) is None:
            abort(400)
        db.execute("UPDATE requests SET status_id = ? WHERE id = ?", (status["id"], req_id))
        logging.getLogger("admin_actions").info(
            "admin=%s request=%s new_status=%s", g.user["login"], req_id, status["name"])
        flash("Статус заявки №%d: «%s»." % (req_id, status["name"]), "success")
        back = request.form.get("back", "")
        if back.startswith("/admin") and not back.startswith("//"):
            return redirect(back)
        return redirect(url_for("admin_panel"))

    # ---------- страницы ошибок ----------
    messages = {400: "Некорректный запрос.", 403: "Доступ запрещён.",
                404: "Страница не найдена.", 500: "Внутренняя ошибка сервера."}

    for code, text in messages.items():
        def handler(e, code=code, text=text):
            if code == 500:  # ошибки сервера записываются в logs/errors.log
                get_error_logger().error("Ошибка на %s %s", request.method, request.path,
                                         exc_info=getattr(e, "original_exception", None) or e)
            return render_template("error.html", code=code, text=text), code
        app.register_error_handler(code, handler)

    return app


if __name__ == "__main__":
    try:
        db.init_db(Config.DATABASE_URL)
    except Exception:
        get_error_logger().exception("Не удалось подготовить базу данных")
        print("ОШИБКА: не удалось подготовить базу данных. Подробности в logs/errors.log")
        raise
    # HOST=0.0.0.0 включает START.bat, чтобы сайт открывался и с телефона по Wi-Fi.
    host = os.getenv("HOST", "127.0.0.1")
    create_app().run(host=host, port=5000, debug=(host == "127.0.0.1"))
