"""播放列表模型：基于 QAbstractListModel，供 QListView 显示与高亮。"""
from __future__ import annotations

import os
from dataclasses import dataclass

from PySide6.QtCore import QAbstractListModel, Qt, QModelIndex

SUPPORTED_SUFFIXES = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}


@dataclass
class Track:
    path: str
    title: str
    duration_ms: int = 0

    @property
    def suffix(self) -> str:
        return os.path.splitext(self.path)[1].lower()


def is_supported_audio(path: str) -> bool:
    return os.path.isfile(path) and Track(path, "").suffix in SUPPORTED_SUFFIXES


class PlaylistModel(QAbstractListModel):
    """只负责队列数据，不触碰播放引擎与界面控件。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._tracks: list[Track] = []
        self._current = -1

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else len(self._tracks)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._tracks)):
            return None
        track = self._tracks[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            mark = "▶ " if index.row() == self._current else "   "
            return f"{mark}{track.title}"
        if role == Qt.ItemDataRole.ToolTipRole:
            return track.path
        if role == Qt.ItemDataRole.UserRole:
            return track
        return None

    @property
    def tracks(self) -> list[Track]:
        return list(self._tracks)

    @property
    def count(self) -> int:
        return len(self._tracks)

    @property
    def current_index(self) -> int:
        return self._current

    @property
    def current(self) -> Track | None:
        return self._tracks[self._current] if 0 <= self._current < len(self._tracks) else None

    def add(self, path: str) -> int:
        if not os.path.isfile(path):
            raise FileNotFoundError(f"文件不存在：{path}")
        if Track(path, "").suffix not in SUPPORTED_SUFFIXES:
            raise ValueError(f"不支持的音频格式：{os.path.basename(path)}")
        row = len(self._tracks)
        self.beginInsertRows(QModelIndex(), row, row)
        self._tracks.append(Track(path, os.path.basename(path)))
        self.endInsertRows()
        return row

    def remove(self, row: int) -> Track:
        if not (0 <= row < len(self._tracks)):
            raise IndexError(f"列表索引越界：{row}")
        self.beginRemoveRows(QModelIndex(), row, row)
        removed = self._tracks.pop(row)
        self.endRemoveRows()
        if row == self._current:
            self._current = -1
        elif row < self._current:
            self._current -= 1
        return removed

    def clear(self) -> None:
        if not self._tracks:
            return
        self.beginRemoveRows(QModelIndex(), 0, len(self._tracks) - 1)
        self._tracks.clear()
        self.endRemoveRows()
        self._current = -1

    def set_current(self, row: int) -> None:
        old = self._current
        self._current = row if (0 <= row < len(self._tracks)) else -1
        if 0 <= old < len(self._tracks):
            self.dataChanged.emit(self.index(old), self.index(old))
        if self._current >= 0:
            self.dataChanged.emit(self.index(self._current), self.index(self._current))

    def next_index(self) -> int:
        return self._current + 1 if 0 <= self._current + 1 < len(self._tracks) else -1

    def set_duration(self, row: int, ms: int) -> None:
        if 0 <= row < len(self._tracks):
            self._tracks[row].duration_ms = ms
