# -*- coding: utf-8 -*-
"""
Real-time Kanban — совместная работа команды в реальном времени.

Стек: FastAPI + SQLAlchemy (SQLite) + WebSocket.
Авторизация: пользователь/пароль -> сессионный cookie (таблица sessions).
Все изменения доски рассылаются подключённым клиентам через WebSocket.
"""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from sqlalchemy import Column, DateTime, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "tasks.db"

SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

SESSION_COOKIE = "kanban_session"
SESSION_TTL_SECONDS = 60 * 60 * 12
VALID_STATUSES = ("todo", "in_progress", "done")

# Логины по умолчанию (дублируются в login.txt). Пароли в БД хранятся хэшем.
DEFAULT_USERS = (
    ("admin", "Admin123!", "Администратор"),
    ("alice", "Alice123!", "Алиса"),
    ("bob", "Bob123!", "Борис"),
)


# ---------- Модели ----------

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    display_name = Column(String(128), nullable=False)
    language = Column(String(8), default="ru", nullable=False)


class Session(Base):
    __tablename__ = "sessions"

    token = Column(String(64), primary_key=True)
    username = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False)
    status = Column(String(32), default="todo", nullable=False)
    created_by = Column(String(64), default="", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ---------- Пароли и сессии ----------

def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt).split("$", 1)[1]
    return hmac.compare_digest(candidate, digest)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def user_by_token(token: Optional[str]) -> Optional[User]:
    if not token:
        return None
    with SessionLocal() as db:
        row = (
            db.query(Session)
            .filter(Session.token == token, Session.expires_at > datetime.utcnow())
            .first()
        )
        if not row:
            return None
        return db.query(User).filter(User.username == row.username).first()


def current_user(request: Request) -> User:
    user = user_by_token(request.cookies.get(SESSION_COOKIE))
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    return user


# ---------- WebSocket: онлайн-статус и рассылка событий ----------

class ConnectionManager:
    def __init__(self) -> None:
        self.active: Dict[WebSocket, str] = {}  # socket -> display_name

    async def connect(self, websocket: WebSocket, display_name: str) -> None:
        await websocket.accept()
        self.active[websocket] = display_name
        await self.broadcast_online_status()

    async def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self.active:
            del self.active[websocket]
            await self.broadcast_online_status()

    async def broadcast(self, message: dict) -> None:
        dead: List[WebSocket] = []
        for socket in list(self.active):
            try:
                await socket.send_json(message)
            except Exception:
                dead.append(socket)
        for socket in dead:
            self.active.pop(socket, None)
        if dead and self.active:
            await self.broadcast_online_status()

    async def broadcast_online_status(self) -> None:
        users = sorted({name for name in self.active.values() if name})
        await self.broadcast(
            {"type": "online_status", "count": len(self.active), "users": users}
        )


manager = ConnectionManager()


# ---------- Инициализация БД ----------

def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        conn.exec_driver_sql("PRAGMA journal_mode=WAL")
        # Миграция для баз, созданных до появления языковых настроек.
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(users)")}
        if "language" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE users ADD COLUMN language VARCHAR(8) DEFAULT 'ru' NOT NULL"
            )
            conn.exec_driver_sql("UPDATE users SET language = 'ru' WHERE language IS NULL")
        conn.commit()
    with SessionLocal() as db:
        if db.query(User).count() == 0:
            for username, password, display_name in DEFAULT_USERS:
                db.add(
                    User(
                        username=username,
                        password_hash=hash_password(password),
                        display_name=display_name,
                        language="ru",
                    )
                )
            db.commit()


init_db()

app = FastAPI(title="Real-time Kanban")


# ---------- Страницы ----------

@app.get("/")
async def index(request: Request):
    if not user_by_token(request.cookies.get(SESSION_COOKIE)):
        return RedirectResponse("/login", status_code=303)
    return FileResponse(BASE_DIR / "index.html")


@app.get("/login")
async def login_page():
    return FileResponse(BASE_DIR / "login.html")


@app.get("/i18n.js")
async def i18n_script():
    return FileResponse(BASE_DIR / "i18n.js", media_type="application/javascript")


@app.get("/health")
async def health():
    return {"status": "ok"}


# ---------- Авторизация и регистрация ----------

@app.post("/api/login")
async def login(body: dict):
    username = str(body.get("username", "")).strip()
    password = str(body.get("password", ""))
    with SessionLocal() as db:
        user = db.query(User).filter(User.username == username).first()
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(status_code=401, detail="Неверный логин или пароль")

        db.query(Session).filter(Session.expires_at <= datetime.utcnow()).delete(
            synchronize_session=False
        )
        token = secrets.token_urlsafe(32)
        db.add(
            Session(
                token=token,
                username=user.username,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + timedelta(seconds=SESSION_TTL_SECONDS),
            )
        )
        db.commit()
        payload = {
            "username": user.username,
            "display_name": user.display_name,
            "language": user.language or "ru",
        }

    response = JSONResponse({"ok": True, "user": payload})
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
    )
    return response


@app.post("/api/register")
async def register(body: dict):
    """Регистрация пользователя, который зашёл впервые."""
    username = str(body.get("username", "")).strip()
    display_name = str(body.get("display_name", "")).strip() or username
    password = str(body.get("password", ""))
    language = str(body.get("language", "ru"))
    if language not in ("ru", "en"):
        language = "ru"

    if not (3 <= len(username) <= 32) or not all(
        char.isalnum() or char in "._-" for char in username
    ):
        raise HTTPException(status_code=400, detail="Некорректный логин")
    if not display_name or len(display_name) > 128:
        raise HTTPException(status_code=400, detail="Некорректное имя")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Пароль слишком короткий")

    with SessionLocal() as db:
        if db.query(User).filter(User.username == username).first():
            raise HTTPException(status_code=409, detail="Логин уже занят")
        user = User(
            username=username,
            password_hash=hash_password(password),
            display_name=display_name[:128],
            language=language,
        )
        db.add(user)
        db.flush()
        token = secrets.token_urlsafe(32)
        db.add(
            Session(
                token=token,
                username=username,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + timedelta(seconds=SESSION_TTL_SECONDS),
            )
        )
        db.commit()
        payload = {
            "username": username,
            "display_name": user.display_name,
            "language": language,
        }

    response = JSONResponse({"ok": True, "user": payload})
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
    )
    return response


@app.post("/api/logout")
async def logout(request: Request):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        with SessionLocal() as db:
            db.query(Session).filter(Session.token == token).delete(
                synchronize_session=False
            )
            db.commit()
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE)
    return response


@app.get("/api/me")
async def me(user: User = Depends(current_user)):
    return {
        "username": user.username,
        "display_name": user.display_name,
        "language": user.language or "ru",
    }


@app.post("/api/me/language")
async def update_language(
    body: dict,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    language = str(body.get("language", "ru"))
    if language not in ("ru", "en"):
        raise HTTPException(status_code=400, detail="Неподдерживаемый язык")
    stored_user = db.query(User).filter(User.username == user.username).first()
    stored_user.language = language
    db.commit()
    return {"language": language}


# ---------- Задачи ----------

def task_to_dict(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "created_by": task.created_by,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }


@app.get("/api/tasks")
async def get_tasks(user: User = Depends(current_user), db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.id).all()
    return [task_to_dict(task) for task in tasks]


@app.post("/api/tasks")
async def create_task(
    body: dict,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    title = str(body.get("title", "")).strip()
    if not title:
        raise HTTPException(status_code=400, detail="Пустое название задачи")
    task = Task(title=title[:500], status="todo", created_by=user.username)
    db.add(task)
    db.commit()
    db.refresh(task)
    data = task_to_dict(task)
    await manager.broadcast({"type": "new_task", "task": data})
    return data


@app.patch("/api/tasks/{task_id}")
async def update_task(
    task_id: int,
    body: dict,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    status = str(body.get("status", ""))
    if status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Недопустимый статус")
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    task.status = status
    db.commit()
    await manager.broadcast(
        {"type": "update_task", "task_id": task_id, "status": status}
    )
    return task_to_dict(task)


@app.delete("/api/tasks/{task_id}")
async def delete_task(
    task_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    db.delete(task)
    db.commit()
    await manager.broadcast({"type": "delete_task", "task_id": task_id})
    return {"ok": True}


# ---------- WebSocket ----------

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    user = user_by_token(websocket.cookies.get(SESSION_COOKIE))
    if not user:
        await websocket.close(code=4401)
        return

    await manager.connect(websocket, user.display_name)
    try:
        while True:
            # Клиент отправляет только service-сообщения; изменения идут через REST.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        await manager.disconnect(websocket)
