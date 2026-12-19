"""Театр: репертуар и билеты. Модуль 1 (старт): каркас проекта и подключение к БД."""
import os

from flask import Flask, render_template, request

import db
from applog import get_error_logger
from config import ROOT, Config


def create_app():
    app = Flask(__name__,
                static_folder=os.path.join(ROOT, "frontend", "static"),
                template_folder=os.path.join(ROOT, "frontend", "templates"))
    app.config.from_object(Config)
    app.teardown_appcontext(db.close_db)

    @app.route("/")
    def index():
        users = db.query("SELECT COUNT(*) AS n FROM users", one=True)["n"]
        return render_template("index.html", users=users)

    for code, text in {404: "Страница не найдена.", 500: "Внутренняя ошибка сервера."}.items():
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
    host = os.getenv("HOST", "127.0.0.1")
    create_app().run(host=host, port=5000, debug=(host == "127.0.0.1"))
