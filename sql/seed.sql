INSERT INTO status (id, name) VALUES
(1, 'Новая'),
(2, 'Подтверждена'),
(3, 'Оплачена'),
(4, 'Отменена');

INSERT INTO users (id, login, password_hash, full_name, phone, email, role) VALUES
(1, 'admin123', 'pbkdf2:sha256:1000000$XoI1qhR8UJ5DERQX$c6f79791a007c00646b42ff607b381b9c15a36789460d0765227dd87f0358de6', 'Системный Администратор', '8(900)000-00-01', 'admin@theatre.example', 'admin');
