"""MelodyDesk 桌面音频播放器入口：组装 Model / View / Controller。"""
from __future__ import annotations

import os
import sys
import traceback

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from app.controller.player_controller import PlayerController
from app.model.engine import AudioEngine
from app.model.logger import EventLogger
from app.model.playlist import PlaylistModel
from app.model.state import StateMachine
from app.view.main_window import MainWindow

if getattr(sys, "frozen", False):
    ROOT = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    OUT_DIR = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    OUT_DIR = ROOT
ASSETS = os.path.join(ROOT, "assets")
LOGS = os.path.join(OUT_DIR, "logs")
SHOTS = os.path.join(OUT_DIR, "docs", "screenshots")


def build_mvc():
    logger = EventLogger(os.path.join(LOGS, "player.log"))
    logger.info("程序启动", "Python + PySide6 + QtMultimedia；MVC 分层")
    playlist = PlaylistModel()
    engine = AudioEngine()
    machine = StateMachine()
    view = MainWindow(playlist)
    ctrl = PlayerController(view, playlist, engine, machine, logger)
    return view, ctrl, logger


def run_demo(view: MainWindow, ctrl: PlayerController, logger: EventLogger) -> None:
    """自动演示并保存关键界面截图，用于实验取证与回归验证。"""
    os.makedirs(SHOTS, exist_ok=True)
    wav = os.path.join(ASSETS, "demo_chord.wav")
    mp3 = os.path.join(ASSETS, "demo_melody.mp3")

    def snap(name: str) -> None:
        view.list_view.viewport().update()
        view.repaint()
        QApplication.processEvents()
        view.grab().save(os.path.join(SHOTS, name))
        logger.info("界面截图", name)

    steps = [
        (300, lambda: (view.set_status("初始为空闲状态，播放/暂停/停止按钮禁用"),
                       snap("01_idle.png"))),
        (900, lambda: ctrl.open_files([wav, mp3])),
        (1400, lambda: (view.set_status("已打开 WAV 与 MP3 两个不同格式音频"),
                        snap("02_loaded.png"))),
        (1900, lambda: ctrl.play()),
        (3000, lambda: snap("03_playing.png")),
        (3800, lambda: (ctrl.pause(), snap("04_paused.png"))),
        (4600, lambda: (ctrl.seek_ratio(450), snap("05_seek.png"))),
        (5400, lambda: (ctrl.set_volume(35), snap("06_volume.png"))),
        (6200, lambda: (ctrl.toggle_mute(), snap("07_mute.png"))),
        (7000, lambda: (ctrl.toggle_mute(), ctrl.next_track(), snap("08_next_track.png"))),
        (8600, lambda: (ctrl.stop(), snap("09_stopped.png"))),
        (9400, lambda: (ctrl.remove_at(1), snap("10_remove_current.png"))),
        (10200, lambda: (logger.info("演示完成", "10 张界面截图已保存"),
                         view.set_status("演示完成：截图已保存到 docs/screenshots"),
                         QTimer.singleShot(600, QApplication.quit))),
    ]
    for delay, fn in steps:
        QTimer.singleShot(delay, fn)


def main() -> int:
    app = QApplication(sys.argv)
    view, ctrl, logger = build_mvc()
    view.show()
    if "--demo" in sys.argv:
        run_demo(view, ctrl, logger)
    code = app.exec()
    logger.info("程序退出", f"exit={code}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
