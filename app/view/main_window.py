"""视图层：窗口、控件、布局与用户事件信号。

只负责呈现与发出「用户意图」信号，不直接调用播放引擎、不修改模型状态。
"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListView,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..model.playlist import SUPPORTED_SUFFIXES
from ..model.state import PlayerState

QSS = """
QMainWindow, QWidget#root { background: #f4f6fb; color: #1f2937; }
QMenuBar { background: #ffffff; border-bottom: 1px solid #e2e8f0; }
QMenuBar::item:selected { background: #e0e7ff; }
QMenu { background: #ffffff; border: 1px solid #cbd5e1; }
QLabel#title { font-size: 18px; font-weight: 700; color: #111827; }
QLabel#subtitle { font-size: 11px; color: #64748b; }
QLabel#badge { font-size: 12px; font-weight: 700; padding: 4px 12px;
               border-radius: 12px; background: #e2e8f0; color: #334155; }
QLabel#badge_playing { background: #dcfce7; color: #166534; }
QLabel#badge_paused  { background: #fef3c7; color: #92400e; }
QLabel#badge_stopped { background: #dbeafe; color: #1e40af; }
QListView { background: #ffffff; color: #1f2937; border: 1px solid #e2e8f0;
            border-radius: 6px; font-size: 13px; padding: 4px; outline: 0; }
QListView::item:selected { background: #dbeafe; color: #1e3a8a; }
QListView::item:hover { background: #f1f5f9; }
QPushButton { background: #2563eb; color: #ffffff; border: 0; border-radius: 7px;
              padding: 8px 14px; font-size: 13px; font-weight: 600; }
QPushButton:hover:enabled { background: #1d4ed8; }
QPushButton:disabled { background: #cbd5e1; color: #64748b; }
QPushButton#secondary { background: #e2e8f0; color: #1e293b; }
QPushButton#secondary:hover:enabled { background: #cbd5e1; }
QPushButton#danger { background: #dc2626; }
QPushButton#danger:hover:enabled { background: #b91c1c; }
QSlider::groove:horizontal { height: 6px; background: #e2e8f0; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #2563eb; border-radius: 3px; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -4px 0;
                             background: #2563eb; border-radius: 7px; }
QStatusBar { background: #ffffff; border-top: 1px solid #e2e8f0; color: #475569; font-size: 11px; }
"""


def fmt_time(ms: int) -> str:
    s = max(0, ms // 1000)
    return f"{s // 60:02d}:{s % 60:02d}"


class MainWindow(QMainWindow):
    # 用户意图信号：Controller 订阅这些信号
    openRequested = Signal(list)
    addRequested = Signal(list)
    playRequested = Signal()
    pauseRequested = Signal()
    stopRequested = Signal()
    nextRequested = Signal()
    seekRequested = Signal(int)
    volumeRequested = Signal(int)
    muteRequested = Signal()
    removeRequested = Signal(int)
    clearRequested = Signal()
    selectRequested = Signal(int)
    quitRequested = Signal()

    def __init__(self, playlist_model, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("MelodyDesk · 桌面音频播放器")
        self.resize(780, 620)
        self.setAcceptDrops(True)
        self.setStyleSheet(QSS)

        self._playlist_model = playlist_model
        self._dragging = False  # 拖动进度条期间暂停定时器刷新（缺陷修复点）
        self._last_volume = 70
        self._build_ui()
        self._bind_actions()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(18, 14, 18, 12)
        lay.setSpacing(12)

        # 标题与状态徽章
        top = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        t = QLabel("MelodyDesk 桌面音频播放器")
        t.setObjectName("title")
        s = QLabel("MVC 分层 · 状态机驱动 · QtMultimedia 后端")
        s.setObjectName("subtitle")
        title_box.addWidget(t)
        title_box.addWidget(s)
        top.addLayout(title_box)
        top.addStretch(1)
        self.badge = QLabel("空闲")
        self.badge.setObjectName("badge")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(self.badge)
        lay.addLayout(top)

        self.now_label = QLabel("当前曲目：未加载")
        self.now_label.setStyleSheet("font-size:13px;color:#334155;font-weight:600;")
        lay.addWidget(self.now_label)

        # 播放列表
        list_head = QHBoxLayout()
        lh = QLabel("播放列表（双击播放 · 拖拽文件到窗口 · Delete 删除）")
        lh.setStyleSheet("font-size:12px;color:#475569;font-weight:600;")
        list_head.addWidget(lh)
        list_head.addStretch(1)
        self.count_label = QLabel("0 首")
        self.count_label.setStyleSheet("font-size:12px;color:#64748b;")
        list_head.addWidget(self.count_label)
        lay.addLayout(list_head)

        self.list_view = QListView()
        self.list_view.setModel(self._playlist_model)
        self.list_view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.list_view.doubleClicked.connect(lambda idx: self.selectRequested.emit(idx.row()))
        lay.addWidget(self.list_view, 1)

        # 控制按钮
        btn_row = QHBoxLayout()
        self.btn_open = QPushButton("打开文件")
        self.btn_add = QPushButton("添加多个")
        self.btn_add.setObjectName("secondary")
        self.btn_play = QPushButton("▶ 播放")
        self.btn_pause = QPushButton("⏸ 暂停")
        self.btn_stop = QPushButton("⏹ 停止")
        self.btn_next = QPushButton("下一首 ⏭")
        self.btn_clear = QPushButton("清空列表")
        self.btn_clear.setObjectName("danger")
        for b in (self.btn_open, self.btn_add, self.btn_play, self.btn_pause,
                  self.btn_stop, self.btn_next, self.btn_clear):
            btn_row.addWidget(b)
        lay.addLayout(btn_row)

        # 进度区
        prog_row = QHBoxLayout()
        self.time_cur = QLabel("00:00")
        self.time_cur.setFixedWidth(46)
        self.progress = QSlider(Qt.Orientation.Horizontal)
        self.progress.setRange(0, 1000)
        self.progress.setValue(0)
        self.time_tot = QLabel("00:00")
        self.time_tot.setFixedWidth(46)
        prog_row.addWidget(self.time_cur)
        prog_row.addWidget(self.progress, 1)
        prog_row.addWidget(self.time_tot)
        lay.addLayout(prog_row)

        # 音量区
        vol_row = QHBoxLayout()
        vol_lbl = QLabel("音量")
        vol_lbl.setFixedWidth(36)
        self.btn_mute = QPushButton("🔊")
        self.btn_mute.setObjectName("secondary")
        self.btn_mute.setFixedWidth(42)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(70)
        self.volume.setFixedWidth(200)
        self.vol_value = QLabel("70%")
        self.vol_value.setFixedWidth(38)
        hint = QLabel("空格 播放/暂停   Ctrl+O 打开   Ctrl+M 静音")
        hint.setObjectName("subtitle")
        vol_row.addWidget(vol_lbl)
        vol_row.addWidget(self.btn_mute)
        vol_row.addWidget(self.volume)
        vol_row.addWidget(self.vol_value)
        vol_row.addStretch(1)
        vol_row.addWidget(hint)
        lay.addLayout(vol_row)

        self.statusBar().showMessage("就绪：请打开音频文件或拖入窗口")

        # 菜单栏
        mb = self.menuBar()
        m_file = mb.addMenu("文件(&F)")
        a_open = QAction("打开音频…  Ctrl+O", self)
        a_open.setShortcut(QKeySequence("Ctrl+O"))
        a_add = QAction("添加多个音频…", self)
        a_clear = QAction("清空列表", self)
        a_quit = QAction("退出  Ctrl+Q", self)
        a_quit.setShortcut(QKeySequence("Ctrl+Q"))
        for a in (a_open, a_add, a_clear, a_quit):
            m_file.addAction(a)

        m_play = mb.addMenu("播放(&P)")
        a_play = QAction("播放 / 暂停  空格", self)
        a_play.setShortcut(QKeySequence("Space"))
        a_stop = QAction("停止", self)
        a_next = QAction("下一首", self)
        a_mute = QAction("静音切换  Ctrl+M", self)
        a_mute.setShortcut(QKeySequence("Ctrl+M"))
        for a in (a_play, a_stop, a_next, a_mute):
            m_play.addAction(a)

        m_help = mb.addMenu("帮助(&H)")
        a_about = QAction("快捷键与关于", self)
        m_help.addAction(a_about)

        self._actions = dict(
            a_open=a_open, a_add=a_add, a_clear=a_clear, a_quit=a_quit,
            a_play=a_play, a_stop=a_stop, a_next=a_next,
            a_mute=a_mute, a_about=a_about,
        )

    def _bind_actions(self) -> None:
        self.btn_open.clicked.connect(self._choose_files(False))
        self.btn_add.clicked.connect(self._choose_files(True))
        self.btn_play.clicked.connect(self.playRequested)
        self.btn_pause.clicked.connect(self.pauseRequested)
        self.btn_stop.clicked.connect(self.stopRequested)
        self.btn_next.clicked.connect(self.nextRequested)
        self.btn_clear.clicked.connect(self.clearRequested)
        self.btn_mute.clicked.connect(self.muteRequested)
        self.volume.valueChanged.connect(self._on_volume_changed)
        self.progress.sliderPressed.connect(self._on_slider_pressed)
        self.progress.sliderReleased.connect(self._on_slider_released)
        self.list_view.pressed.connect(lambda idx: self.selectRequested.emit(idx.row()))

        a = self._actions
        a["a_open"].triggered.connect(self._choose_files(False))
        a["a_add"].triggered.connect(self._choose_files(True))
        a["a_clear"].triggered.connect(self.clearRequested)
        a["a_quit"].triggered.connect(self.quitRequested)
        a["a_play"].triggered.connect(self._toggle_play_pause)
        a["a_stop"].triggered.connect(self.stopRequested)
        a["a_next"].triggered.connect(self.nextRequested)
        a["a_mute"].triggered.connect(self.muteRequested)
        a["a_about"].triggered.connect(self._show_about)

    def _choose_files(self, append: bool):
        def handler():
            filt = "音频文件 (" + " ".join("*" + s for s in SUPPORTED_SUFFIXES) + ");;所有文件 (*)"
            paths, _ = QFileDialog.getOpenFileNames(self, "选择音频文件", "", filt)
            if paths:
                (self.addRequested if append else self.openRequested).emit(paths)
        return handler

    def _toggle_play_pause(self) -> None:
        if self.btn_pause.isEnabled():
            self.pauseRequested.emit()
        elif self.btn_play.isEnabled():
            self.playRequested.emit()

    def _on_volume_changed(self, v: int) -> None:
        if v > 0:
            self._last_volume = v
        self.vol_value.setText(f"{v}%")
        self.btn_mute.setText("🔇" if v == 0 else "🔊")
        self.volumeRequested.emit(v)

    def _on_slider_pressed(self) -> None:
        self._dragging = True

    def _on_slider_released(self) -> None:
        self._dragging = False
        self.seekRequested.emit(self.progress.value())

    def _show_about(self) -> None:
        QMessageBox.information(
            self, "关于 MelodyDesk",
            "MelodyDesk 桌面音频播放器\n"
            "技术栈：Python 3.13 + PySide6 6.12 + QtMultimedia\n"
            "架构：Model / View / Controller 分层 + 播放器状态机\n\n"
            "快捷键：\n  空格 播放/暂停   Ctrl+O 打开文件\n"
            "  Ctrl+M 静音切换   Ctrl+Q 退出   Delete 删除选中曲目",
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if event.mimeData().hasUrls() and any(
            os.path.splitext(u.toLocalFile())[1].lower() in SUPPORTED_SUFFIXES
            for u in event.mimeData().urls()
        ):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        paths = [u.toLocalFile() for u in event.mimeData().urls()]
        if paths:
            self.addRequested.emit(paths)
        event.acceptProposedAction()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Delete:
            row = self.list_view.currentIndex().row()
            if row >= 0:
                self.removeRequested.emit(row)
        super().keyPressEvent(event)

    # ---- 视图刷新接口：只接收状态与数值，不做业务判断 ----
    def apply_state(self, state: PlayerState, flags: dict[str, bool]) -> None:
        self.badge.setText(state.value)
        self.badge.setObjectName({
            PlayerState.IDLE: "badge",
            PlayerState.PLAYING: "badge_playing",
            PlayerState.PAUSED: "badge_paused",
            PlayerState.STOPPED: "badge_stopped",
        }[state])
        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        self.btn_play.setEnabled(flags["play"])
        self.btn_pause.setEnabled(flags["pause"])
        self.btn_stop.setEnabled(flags["stop"])
        self.btn_next.setEnabled(flags["next"])

    def set_now_playing(self, title: str, status: str = "") -> None:
        self.now_label.setText(f"当前曲目：{title}" + (f"   ·   {status}" if status else ""))

    def set_count(self, n: int) -> None:
        self.count_label.setText(f"{n} 首")

    def set_position(self, pos_ms: int, dur_ms: int) -> None:
        if self._dragging:
            return  # 拖动期间忽略引擎回调，防止进度条被反向覆盖
        ratio = pos_ms / dur_ms if dur_ms > 0 else 0.0
        self.progress.setValue(round(ratio * 1000))
        self.time_cur.setText(fmt_time(pos_ms))
        self.time_tot.setText(fmt_time(dur_ms))

    def set_volume_view(self, value: int, muted: bool) -> None:
        self.volume.blockSignals(True)
        self.volume.setValue(0 if muted else value)
        self.volume.blockSignals(False)
        self.vol_value.setText("静音" if muted else f"{value}%")
        self.btn_mute.setText("🔇" if muted else "🔊")

    def set_status(self, text: str) -> None:
        self.statusBar().showMessage(text)

    def show_error(self, text: str) -> None:
        QMessageBox.warning(self, "提示", text)
        self.set_status("错误：" + text)
