# Командный Kanban (реальное время)

Веб-приложение для совместной работы команды в реальном времени. Три колонки (`todo`, `in_progress`, `done`); создание, перемещение и удаление задач мгновенно видны всем участникам.

**Публичная ссылка (HTTPS-туннель Serveo):**
https://2193b23965bfd5a6-95-215-209-168.serveousercontent.com

> Бесплатный анонимный туннель Serveo периодически переподключается и меняет адрес. Актуальная ссылка всегда сохраняется в `public_url.txt` при запуске `SERVEO.bat`. При первом открытии нажмите «Continue to Site» на странице-предупреждении Serveo.

## Быстрое подключение

1. Установите зависимости (Python 3.10+):
   ```bash
   python -m pip install -r requirements.txt
   ```
2. Запустите `SERVEO.bat` двойным щелчком — он поднимет сервер на `0.0.0.0:8000` (если тот не запущен), создаст HTTPS-туннель Serveo и запишет ссылку в `public_url.txt`.
3. Откройте ссылку из `public_url.txt` и войдите с логином из `login.txt` (например, `admin` / `Admin123!`) или зарегистрируйтесь на `/login`.

Подробная инструкция — в [`install.txt`](install.txt), доступ из интернета и запасные варианты — в [`ДОСТУП_ИЗ_ИНТЕРНЕТА.txt`](ДОСТУП_ИЗ_ИНТЕРНЕТА.txt).

## Состав проекта

| Файл | Назначение |
|------|------------|
| `main.py` | FastAPI: БД, REST, WebSocket |
| `index.html` | доска |
| `login.html` | вход/регистрация |
| `i18n.js` | словарь RU/EN |
| `start_board.pyw` | запуск на Windows без консоли |
| `SERVEO.bat` | рабочий HTTPS-туннель Serveo + автозапуск сервера |
| `ТУННЕЛЬ.bat` | запасной туннель Cloudflare (на текущей сети не заработал) |
| `ЗАПУСК_ИНТЕРНЕТ.bat` | правило брандмауэра и запуск сервера для локальной сети |
| `requirements.txt` | зависимости |
| `backup.sql`, `tasks.db.bak` | бэкап БД |
| `install.txt` | подключение и запуск |
| `ДОСТУП_ИЗ_ИНТЕРНЕТА.txt` | доступ из интернета, ограничения, безопасность |
| `login.txt` | демонстрационные логины и пароли |

`tasks.db`, `public_url.txt`, `public_ip.txt`, `serveo.log`, `cloudflared.exe` создаются во время работы и в репозиторий не входят.

## Архитектура

Клиент ↔ FastAPI ↔ SQLAlchemy ↔ SQLite (`tasks.db`).

- Регистрация — `POST /api/register`; язык RU/EN хранится в `users` и меняется через `POST /api/me/language`.
- Синхронизация — WebSocket `/ws` (события `new_task`, `update_task`, `delete_task`, `online_status`).
- Авторизация — cookie `kanban_session` (таблица `sessions`), пароли — PBKDF2. За HTTPS-туннелем cookie получает флаг `Secure` (учитывается `X-Forwarded-Proto`).

## REST API

| Метод | Путь | Тело | Описание |
|-------|------|------|----------|
| POST | `/api/login` | `{"username","password"}` | вход |
| POST | `/api/register` | `{"username","display_name","password","language"}` | регистрация |
| POST | `/api/logout` | — | выход |
| GET | `/api/me` | — | текущий пользователь |
| POST | `/api/me/language` | `{"language":"ru"\|"en"}` | смена языка |
| GET | `/api/tasks` | — | все задачи |
| POST | `/api/tasks` | `{"title"}` | новая задача |
| PATCH | `/api/tasks/{id}` | `{"status"}` | смена колонки |
| DELETE | `/api/tasks/{id}` | — | удаление |

WebSocket: `ws://<host>/ws` (за HTTPS — `wss://<host>/ws`), пример сообщения:
```json
{"type":"online_status","count":2,"users":["Алиса","Борис"]}
```

## Ручной запуск

```bash
git clone https://github.com/w123-h/123.git
cd 123
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips=*
```

Туннель Serveo вручную (второе окно):
```bash
ssh -o ConnectTimeout=10 -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL ^
    -o PreferredAuthentications=keyboard-interactive -o NumberOfPasswordPrompts=1 ^
    -o ServerAliveInterval=15 -o ExitOnForwardFailure=yes ^
    -p 443 -R 80:127.0.0.1:8000 serveo@serveo.net
```

Локально: http://127.0.0.1:8000 · В локальной сети: http://192.168.88.168:8000 (IP может измениться).

Репозиторий: https://github.com/w123-h/123 (зеркало: https://github.com/w123-h/sait)

Для продакшена: PostgreSQL вместо SQLite, секрет сессий в переменных окружения, разграничение прав (сейчас все авторизованные меняют любые задачи), замена демо-паролей из `login.txt`.
