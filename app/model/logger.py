"""运行日志：格式「时间 级别 事件 详情」。"""
from __future__ import annotations

import datetime
import os
import threading


class EventLogger:
    def __init__(self, path: str) -> None:
        self.path = path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(self, level: str, event: str, detail: str = "") -> None:
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"{stamp} {level:<5} {event} {detail}".rstrip()
        with self._lock:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")

    def info(self, event: str, detail: str = "") -> None:
        self.log("INFO", event, detail)

    def warn(self, event: str, detail: str = "") -> None:
        self.log("WARN", event, detail)

    def error(self, event: str, detail: str = "") -> None:
        self.log("ERROR", event, detail)

    def tail(self, n: int = 5) -> str:
        if not os.path.isfile(self.path):
            return ""
        with open(self.path, "r", encoding="utf-8") as f:
            return "".join(f.readlines()[-n:])
