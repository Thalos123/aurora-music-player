"""音频引擎：封装 QtMultimedia 的 QMediaPlayer 与 QAudioOutput。

Model 层唯一的音频出口；所有解码/设备异常在这里捕获并以信号上报，
不直接操作任何界面控件。
"""
from __future__ import annotations

import os
import wave

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from .playlist import is_supported_audio


def probe_audio(path: str) -> int:
    """同步预校验文件完整性并返回时长提示（毫秒），拦截损坏文件。"""
    suffix = os.path.splitext(path)[1].lower()
    if suffix == ".wav":
        try:
            with wave.open(path, "rb") as w:
                frames, rate = w.getnframes(), w.getframerate()
                if frames <= 0 or rate <= 0:
                    raise ValueError("WAV 头信息无效")
                return int(frames / rate * 1000)
        except (wave.Error, EOFError, OSError) as exc:
            raise ValueError(f"WAV 文件损坏：{exc}") from exc
    if suffix == ".mp3":
        with open(path, "rb") as f:
            head = f.read(65536)
        if head.startswith(b"ID3"):
            head = head[10:]
        sync = any(
            head[i] == 0xFF and (head[i + 1] & 0xE0) == 0xE0
            for i in range(len(head) - 1)
        )
        if not sync:
            raise ValueError("MP3 文件无有效音频帧，可能已损坏或并非音频")
        return int(os.path.getsize(path) / 16000 * 1000)
    return 0


class AudioEngine(QObject):
    positionChanged = Signal("qlonglong")
    durationChanged = Signal("qlonglong")
    mediaStatusChanged = Signal(str)
    errorOccurred = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._player = QMediaPlayer(self)
        self._output = QAudioOutput(self)
        self._player.setAudioOutput(self._output)
        self._output.setVolume(0.7)
        self._current_path = ""
        self._duration_hint = 0

        self._player.positionChanged.connect(self.positionChanged)
        self._player.durationChanged.connect(self.durationChanged)
        self._player.errorOccurred.connect(self._on_media_error)
        self._player.mediaStatusChanged.connect(self._on_status)

    def _on_media_error(self, error, message: str) -> None:
        self.errorOccurred.emit(f"解码/设备错误（{error}）：{message or '未知错误'}")

    def _on_status(self, status) -> None:
        name = str(status).split(".")[-1].split(":")[0]
        self.mediaStatusChanged.emit(name)
        if "EndOfMedia" in name:
            self._player.stop()

    @property
    def current_path(self) -> str:
        return self._current_path

    @property
    def position(self) -> int:
        return self._player.position()

    @property
    def duration(self) -> int:
        """优先取解码器报告的真实时长，尚未就绪时退回同步解析的时长提示。"""
        d = self._player.duration()
        return d if d > 0 else self._duration_hint

    @property
    def volume(self) -> int:
        return round(self._output.volume() * 100)

    @property
    def muted(self) -> bool:
        return self._output.isMuted()

    def load(self, path: str) -> None:
        """加载文件；先校验存在性、格式与头部完整性，避免把损坏文件交给解码器。"""
        self._player.stop()
        if not os.path.isfile(path):
            raise FileNotFoundError(f"文件不存在：{path}")
        if not is_supported_audio(path):
            raise ValueError(f"不支持的音频格式：{os.path.basename(path)}")
        self._duration_hint = probe_audio(path)
        self._current_path = path
        self._player.setSource(QUrl.fromLocalFile(os.path.abspath(path)))

    def play(self) -> None:
        if not self._current_path:
            raise RuntimeError("尚未加载音频文件")
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def stop(self) -> None:
        self._player.stop()

    def seek(self, ms: int) -> None:
        dur = self.duration
        if dur > 0:
            self._player.setPosition(max(0, min(ms, dur)))

    def set_volume(self, value: int) -> None:
        self._output.setVolume(max(0, min(100, value)) / 100.0)

    def set_muted(self, muted: bool) -> None:
        self._output.setMuted(muted)

    def release(self) -> None:
        """释放音频句柄与设备，关闭窗口/切换曲目前调用。"""
        self._player.stop()
        self._player.setSource(QUrl())
        self._current_path = ""
        self._duration_hint = 0
