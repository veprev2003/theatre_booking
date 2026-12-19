-- Театр: репертуар и билеты. Модуль 3: доработка БД (миграция v3).
-- Применяется автоматически один раз (backend/db.py -> init_db) и записывается в таблицу schema_migrations.
-- Строка «-- @mysql» перед запросом означает: выполнять только в MySQL/MariaDB (SQLite не умеет добавлять ограничения).

CREATE TABLE request_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL,
    old_status INT NULL,
    new_status INT NOT NULL,
    changed_by INT NOT NULL,
    changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (request_id) REFERENCES requests(id),
    FOREIGN KEY (old_status) REFERENCES status(id),
    FOREIGN KEY (new_status) REFERENCES status(id),
    FOREIGN KEY (changed_by) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- расширяем таблицу заявок: время последнего изменения и комментарий клиента
ALTER TABLE requests ADD COLUMN updated_at DATETIME NULL;

ALTER TABLE requests ADD COLUMN note VARCHAR(255) NULL;

-- индексы под реальные запросы: фильтр по статусу и дате, афиша, история заявки
CREATE INDEX idx_requests_status_created ON requests (status_id, created_at);

CREATE INDEX idx_requests_user_created ON requests (user_id, created_at);

CREATE INDEX idx_performances_starts ON performances (starts_at);

CREATE INDEX idx_request_log_request ON request_log (request_id, changed_at);

-- @mysql
ALTER TABLE requests ADD CONSTRAINT chk_payment CHECK (payment IN ('cash', 'card', 'online'));

-- @mysql
ALTER TABLE requests ADD CONSTRAINT chk_tickets_qty CHECK (tickets_qty BETWEEN 1 AND 10);

-- @mysql
ALTER TABLE halls ADD CONSTRAINT chk_capacity CHECK (capacity > 0);

-- @mysql
ALTER TABLE performances ADD CONSTRAINT chk_price CHECK (base_price >= 0);

-- история уже существующих заявок: запись «создана» со статусом на момент миграции
INSERT INTO request_log (request_id, old_status, new_status, changed_by, changed_at)
SELECT id, NULL, status_id, user_id, created_at FROM requests;
