# -*- coding: utf-8 -*-
"""Автообновление ссылки Serveo в инструкциях и отправка изменений на GitHub.

Запускается из SERVEO.bat после получения нового адреса туннеля.
Скрипт не прерывает работу туннеля: ошибки только пишутся в link_update.log.
"""
from __future__ import annotations

import os
import re
import socket
import subprocess
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
URL_FILE = BASE_DIR / "public_url.txt"
LOG_FILE = BASE_DIR / "link_update.log"
GUIDE_FILES = ("install.txt", "README.md", "ДОСТУП_ИЗ_ИНТЕРНЕТА.txt")

URL_RE = re.compile(r"https://[a-z0-9-]+\.serveousercontent\.com")
LAN_RE = re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b")
PUBLIC_IP_RE = re.compile(r"Публичный IP:[^\r\n]*")


def log(message: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def local_ip() -> str | None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return None
    finally:
        sock.close()


def public_ip_from_url(url: str) -> str | None:
    """Serveo выдаёт адрес вида <id>-<ip-через-дефисы>.serveousercontent.com."""
    host = url.split("://", 1)[-1].split("/", 1)[0].split(".", 1)[0]
    parts = host.split("-")
    if len(parts) == 5 and all(part.isdigit() for part in parts[1:]):
        return ".".join(parts[1:])
    return None


def run_git(args: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main() -> int:
    try:
        url = URL_FILE.read_text(encoding="ascii", errors="ignore").strip()
    except OSError as exc:
        log(f"не удалось прочитать public_url.txt: {exc}")
        return 1

    if not re.fullmatch(r"https://[a-z0-9-]+\.serveousercontent\.com", url):
        log(f"некорректная ссылка: {url!r}")
        return 1

    public_ip = public_ip_from_url(url)
    lan_ip = local_ip()
    changed: list[str] = []

    for name in GUIDE_FILES:
        path = BASE_DIR / name
        if not path.exists():
            continue
        original = path.read_bytes().decode("utf-8")
        text = URL_RE.sub(url, original)
        if public_ip:
            text = PUBLIC_IP_RE.sub(
                "Публичный IP: %s (может измениться; проверка: https://api.ipify.org)" % public_ip,
                text,
            )
        if lan_ip:
            text = LAN_RE.sub(lan_ip, text)
        if text != original:
            path.write_bytes(text.encode("utf-8"))
            changed.append(name)

    if changed:
        log("обновлены файлы: " + ", ".join(changed))

    add = run_git(["add", "--", *GUIDE_FILES])
    if add.returncode != 0:
        log("git add: " + (add.stderr or add.stdout).strip())
        return 1

    status = run_git(["status", "--porcelain", "--", *GUIDE_FILES])
    if status.stdout.strip():
        commit = run_git(
            ["commit", "-m", f"Актуальная ссылка Serveo: {url}", "--", *GUIDE_FILES]
        )
        if commit.returncode != 0:
            log("git commit: " + (commit.stderr or commit.stdout).strip())
            return 1
        log("создан коммит")

    push = run_git(["push", "origin", "main"])
    if push.returncode != 0:
        log("git push: " + (push.stderr or push.stdout).strip())
        return 1

    log(f"GitHub обновлён: {url}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        log(f"ошибка: {exc}")
        raise SystemExit(1)
