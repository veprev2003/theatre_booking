"""Доступ к базе данных: MySQL/MariaDB через PyMySQL, запасной вариант — SQLite.

В запросах везде используется знак ? вместо параметров: для MySQL он
автоматически заменяется на %s. Значения всегда передаются параметрами
(защита от SQL-инъекций).
"""
import glob
import os
import re
import sqlite3
from urllib.parse import unquote, urlparse

from flask import current_app, g

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL_DIR = os.path.join(ROOT, "sql")


def _parts(url):
    parsed = urlparse(url)
    return ("sqlite" if parsed.scheme.startswith("sqlite") else "mysql"), parsed


def connect(url, with_database=True):
    """Открывает соединение с БД по адресу из DATABASE_URL."""
    kind, p = _parts(url)
    if kind == "sqlite":
        path = unquote(p.path)[1:]
        if not os.path.isabs(path):
            path = os.path.join(ROOT, path)
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    import pymysql
    return pymysql.connect(
        host=p.hostname or "127.0.0.1", port=p.port or 3306,
        user=unquote(p.username or "root"), password=unquote(p.password or ""),
        database=p.path.lstrip("/") if with_database else None,
        charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)


def _sql(sql, kind):
    return sql if kind == "sqlite" else sql.replace("?", "%s")


def _kind():
    return _parts(current_app.config["DATABASE_URL"])[0]


def get_conn():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_URL"])
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query(sql, params=(), one=False):
    """SELECT: возвращает список словарей (или один словарь, или None)."""
    cur = get_conn().cursor()
    cur.execute(_sql(sql, _kind()), params)
    rows = [dict(r) for r in cur.fetchall()]
    cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=()):
    """INSERT/UPDATE/DELETE с фиксацией; возвращает id добавленной записи."""
    return run_transaction([(sql, params)])[0]


LAST_ID = object()  # в параметрах запроса заменяется на id предыдущей вставки


def run_transaction(statements):
    """Выполняет несколько запросов как одну транзакцию (всё или ничего)."""
    conn, kind, ids = get_conn(), _kind(), []
    try:
        for sql, params in statements:
            params = tuple(ids[-1] if p is LAST_ID else p for p in params)
            cur = conn.cursor()
            cur.execute(_sql(sql, kind), params)
            ids.append(cur.lastrowid)
            cur.close()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return ids


# ---------- создание схемы, миграции и тестовые данные ----------

def _to_sqlite(sql):
    sql = re.sub(r"\)\s*ENGINE=[^;]*;", ");", sql)
    sql = sql.replace("INT AUTO_INCREMENT PRIMARY KEY",
                      "INTEGER PRIMARY KEY AUTOINCREMENT")
    return re.sub(r"\s+ON UPDATE CURRENT_TIMESTAMP", "", sql)


def _statements(text, kind):
    """Режет SQL-файл на запросы. Метка «-- @mysql» — запрос только для MySQL."""
    for chunk in re.split(r";[ \t]*(?:\r?\n|$)", text):
        lines = chunk.strip().splitlines()
        mysql_only = bool(lines) and lines[0].strip() == "-- @mysql"
        body = "\n".join(x for x in lines if not x.strip().startswith("--")).strip()
        if not body or (mysql_only and kind == "sqlite"):
            continue
        yield _to_sqlite(body + ";") if kind == "sqlite" else body


def _run_file(conn, kind, filename):
    with open(os.path.join(SQL_DIR, filename), encoding="utf-8") as f:
        text = f.read()
    cur = conn.cursor()
    for stmt in _statements(text, kind):
        cur.execute(stmt)
    conn.commit()
    cur.close()


def _scalar(conn, kind, sql, params=()):
    cur = conn.cursor()
    cur.execute(_sql(sql, kind), params)
    row = cur.fetchone()
    cur.close()
    return None if row is None else list(dict(row).values())[0]


def init_db(url):
    """Создаёт БД и таблицы (sql/schema.sql), заполняет тестовыми данными
    (sql/seed.sql) и применяет миграции sql/schema_v*.sql, если они есть."""
    kind, p = _parts(url)
    if kind == "mysql":
        conn = connect(url, with_database=False)
        cur = conn.cursor()
        cur.execute("CREATE DATABASE IF NOT EXISTS `%s` DEFAULT CHARACTER SET utf8mb4"
                    % p.path.lstrip("/"))
        conn.commit()
        conn.close()
    conn = connect(url)
    try:
        if kind == "sqlite":
            has_users = _scalar(conn, kind, "SELECT name FROM sqlite_master "
                                "WHERE type = 'table' AND name = ?", ("users",))
        else:
            has_users = _scalar(conn, kind, "SELECT table_name FROM information_schema.tables "
                                "WHERE table_schema = DATABASE() AND table_name = ?", ("users",))
        if not has_users:
            _run_file(conn, kind, "schema.sql")
        if not _scalar(conn, kind, "SELECT COUNT(*) FROM users"):
            _run_file(conn, kind, "seed.sql")
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS schema_migrations ("
                    "version VARCHAR(100) PRIMARY KEY, "
                    "applied_at DATETIME DEFAULT CURRENT_TIMESTAMP)")
        conn.commit()
        cur.close()
        for path in sorted(glob.glob(os.path.join(SQL_DIR, "schema_v*.sql"))):
            name = os.path.basename(path)
            if _scalar(conn, kind, "SELECT version FROM schema_migrations WHERE version = ?", (name,)):
                continue
            _run_file(conn, kind, name)
            cur = conn.cursor()
            cur.execute(_sql("INSERT INTO schema_migrations (version) VALUES (?)", kind), (name,))
            conn.commit()
            cur.close()
    finally:
        conn.close()
