# -*- coding: utf-8 -*-
"""
ЭтноКод — запуск без консоли.
Файл лежит на рабочем столе (не в папке проекта), поэтому в папке
ЭтноКод остаются только файлы проекта. Двойной клик поднимает
FastAPI-сервер с директорией проекта и открывает квест в браузере.
"""

import ctypes
import os
import socket
import threading
import time
import webbrowser

import uvicorn

# Явный путь к проекту
PROJECT = r"C:\Users\Егор\Desktop\ЭтноКод"
PORT = 8000
URL = "http://127.0.0.1:%d/" % PORT   # FastAPI сам отдаст index.html на "/"

# Добавляем папку проекта в sys.path, чтобы можно было импортировать main
import sys
sys.path.insert(0, PROJECT)


def port_busy(port: int) -> bool:
    """Проверяет, занят ли порт."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main() -> None:
    # 1. Проверяем, что файлы проекта на месте
    if not os.path.isfile(os.path.join(PROJECT, "main.py")):
        ctypes.windll.user32.MessageBoxW(
            0,
            "Файл main.py не найден в папке ЭтноКод на рабочем столе.",
            "ЭтноКод",
            0x10,
        )
        return

    # 2. Если порт свободен — поднимаем сервер
    if not port_busy(PORT):
        # Импортируем приложение из main.py
        try:
            from main import app
        except Exception as e:
            ctypes.windll.user32.MessageBoxW(
                0,
                f"Ошибка при импорте main.py:\n{e}",
                "ЭтноКод",
                0x10,
            )
            return

        # Запускаем uvicorn в отдельном потоке
        def run_server():
            uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="error")

        threading.Thread(target=run_server, daemon=True).start()

        # Ждём, пока сервер поднимется (максимум 5 секунд)
        for _ in range(50):
            if port_busy(PORT):
                break
            time.sleep(0.1)

    # 3. Открываем браузер
    webbrowser.open(URL)


if __name__ == "__main__":
    main()
