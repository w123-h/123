# -*- coding: utf-8 -*-
"""Запуск доски на Windows без консоли.

Слушает 0.0.0.0, поэтому к доске могут подключиться другие люди в сети.
Открывает локальный браузер; остальным нужно зайти на http://<IP-сервера>:8000
"""
import ctypes
import os
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PORT = 8000
URL = "http://127.0.0.1:%d/" % PORT
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)


def port_busy(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main() -> None:
    try:
        import main as app_module  # noqa: F401  (имя файла main.py)
    except Exception as exc:
        ctypes.windll.user32.MessageBoxW(
            0, "Ошибка загрузки main.py:\n%s" % exc, "Kanban", 0x10
        )
        return

    if not port_busy(PORT):
        def run_server() -> None:
            uvicorn.run(app_module.app, host="0.0.0.0", port=PORT, log_level="warning")

        threading.Thread(target=run_server, daemon=True).start()
        for _ in range(50):
            if port_busy(PORT):
                break
            time.sleep(0.1)

    webbrowser.open(URL)


if __name__ == "__main__":
    main()
