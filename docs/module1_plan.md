# Модуль 1. План работы (этап 1: анализ предметной области)

Предметная область: **Театр — репертуар и билеты**.

| Сущность | Основные поля | Ключ | Связи |
|---|---|---|---|
| users | id, login, password_hash, full_name, phone, email, role | PK id | 1 → N requests |
| status | id, name | PK id | 1 → N requests |
| halls | id, name, capacity | PK id | 1 → N performances |
| productions | id, title, genre, duration_min, age_rating, description | PK id | 1 → N performances |
| performances | id, production_id, hall_id, starts_at, base_price | PK id, FK | 1 → N requests |
| requests | id, user_id, performance_id, status_id, tickets_qty, payment | PK id, FK | N → 1 users / performances / status |

Что нужно сделать в модуле: схема БД и ER-диаграмма, регистрация и вход с проверками, кабинет пользователя
(список своих заявок и форма новой заявки), панель администратора (все заявки, смена статуса — минимум 3 статуса),
README и коммиты «старт» и «финиш».
