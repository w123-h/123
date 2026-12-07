BEGIN TRANSACTION;
CREATE TABLE sessions (
	token VARCHAR(64) NOT NULL, 
	username VARCHAR(64) NOT NULL, 
	created_at DATETIME, 
	expires_at DATETIME NOT NULL, 
	PRIMARY KEY (token)
);
CREATE TABLE tasks (
	id INTEGER NOT NULL, 
	title VARCHAR(500) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	created_by VARCHAR(64) NOT NULL, 
	created_at DATETIME, 
	updated_at DATETIME, 
	PRIMARY KEY (id)
);
INSERT INTO "tasks" VALUES(1,'Согласовать макет главной страницы','todo','alice','2026-12-07 10:08:29.494209','2026-12-07 11:08:29.494243');
INSERT INTO "tasks" VALUES(2,'Подготовить данные для отчёта','todo','bob','2026-12-07 09:08:29.494354','2026-12-07 10:08:29.494357');
INSERT INTO "tasks" VALUES(3,'Провести созвон с заказчиком','in_progress','admin','2026-12-07 08:08:29.494384','2026-12-07 09:08:29.494386');
INSERT INTO "tasks" VALUES(4,'Настроить окружение для команды','done','alice','2026-12-07 07:08:29.494413','2026-12-07 08:08:29.494415');
INSERT INTO "tasks" VALUES(5,'добавить возможность регестрироваться','todo','alice','2026-12-07 12:00:22.773603','2026-12-07 12:00:32.200226');
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(64) NOT NULL, 
	password_hash VARCHAR(200) NOT NULL, 
	display_name VARCHAR(128) NOT NULL, language VARCHAR(8) DEFAULT 'ru' NOT NULL, 
	PRIMARY KEY (id)
);
INSERT INTO "users" VALUES(1,'admin','1255b2cb98d58aef17416c8543551992$9c9749f234acfe02329df0ba79f86b896823ccfd5bea03a8fa186f146cf7072c','Администратор','ru');
INSERT INTO "users" VALUES(2,'alice','e7999dcd47d6f77bf630ef70805ef4af$b7467c118265d0525b42f320af976243d1787615de71fb8b8c3c51529f0b978b','Алиса','ru');
INSERT INTO "users" VALUES(3,'bob','43e328195a7305f5a0bf9013b11ff0b3$bf9a7f945dea8f6ff28fc1bddc29e432dc843eab9b76be9ff0a9743e237d0970','Борис','ru');
CREATE UNIQUE INDEX ix_users_username ON users (username);
CREATE INDEX ix_users_id ON users (id);
CREATE INDEX ix_sessions_username ON sessions (username);
CREATE INDEX ix_tasks_id ON tasks (id);
COMMIT;
