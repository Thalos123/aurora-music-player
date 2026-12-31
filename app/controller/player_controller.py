"""控制器层：连接视图信号与模型，按状态机驱动播放流程。"""
from __future__ import annotations

import os

from PySide6.QtCore import QObject

from ..model.engine import AudioEngine, probe_audio
from ..model.logger import EventLogger
from ..model.playlist import PlaylistModel
from ..model.state import InvalidStateTransition, PlayerEvent, PlayerState, StateMachine
from ..view.main_window import MainWindow


class PlayerController(QObject):
    def __init__(
        self,
        view: MainWindow,
        playlist: PlaylistModel,
        engine: AudioEngine,
        machine: StateMachine,
        logger: EventLogger,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.view = view
        self.playlist = playlist
        self.engine = engine
        self.machine = machine
        self.log = logger
        self._last_volume = 70
        self._bind()

    def _bind(self) -> None:
        v, e = self.view, self.engine
        v.openRequested.connect(self.open_files)
        v.addRequested.connect(self.add_files)
        v.playRequested.connect(self.play)
        v.pauseRequested.connect(self.pause)
        v.stopRequested.connect(self.stop)
        v.nextRequested.connect(self.next_track)
        v.seekRequested.connect(self.seek_ratio)
        v.volumeRequested.connect(self.set_volume)
        v.muteRequested.connect(self.toggle_mute)
        v.removeRequested.connect(self.remove_at)
        v.clearRequested.connect(self.clear_playlist)
        v.selectRequested.connect(self.play_at)
        v.quitRequested.connect(self.release)

        e.positionChanged.connect(self._on_position)
        e.durationChanged.connect(self._on_duration)
        e.errorOccurred.connect(self._on_engine_error)
        e.mediaStatusChanged.connect(self._on_media_status)

        self._refresh_state()

    def _refresh_state(self) -> None:
        state = self.machine.state
        self.view.apply_state(state, self.machine.button_flags())
        cur = self.playlist.current
        self.view.set_now_playing(cur.title if cur else "未加载", state.value)
        self.view.set_count(self.playlist.count)

    def _fire(self, event: PlayerEvent) -> PlayerState:
        try:
            new_state = self.machine.transition(event)
        except InvalidStateTransition as exc:
            self.log.warn("非法转换拦截", str(exc))
            self.view.set_status(str(exc))
            return self.machine.state
        self.log.info(
            "状态转换",
            f"{event.value} -> {new_state.value}（曲目：{self.playlist.current.title if self.playlist.current else '无'}）",
        )
        self._refresh_state()
        return new_state

    def _load_index(self, row: int, autoplay: bool) -> None:
        track = self.playlist.tracks[row]
        self.engine.release()  # 切换曲目前先释放上一首句柄
        try:
            self.engine.load(track.path)
        except Exception as exc:
            self.log.error("加载失败", f"{track.title}: {exc}")
            self.view.show_error(f"无法加载「{track.title}」：{exc}")
            return
        self.playlist.set_current(row)
        self._fire(PlayerEvent.OPEN)
        self.view.set_status(f"已加载：{track.title}")
        self.log.info("打开文件", track.path)
        if autoplay:
            self.play()

    # ---- 供视图调用的业务入口 ----
    def open_files(self, paths: list[str]) -> None:
        if not paths:
            return
        self.playlist.clear()
        self.engine.release()
        self.machine.force(PlayerState.IDLE)
        added = 0
        for p in paths:
            try:
                probe_audio(p)  # 前置校验：损坏文件不进入播放列表、不占用句柄
                self.playlist.add(p)
                added += 1
            except Exception as exc:
                self.log.error("打开失败", f"{p}: {exc}")
                self.view.show_error(f"打开「{os.path.basename(p)}」失败：{exc}")
        if added:
            self._load_index(0, autoplay=False)
        self._refresh_state()

    def add_files(self, paths: list[str]) -> None:
        added = 0
        for p in paths:
            try:
                probe_audio(p)
                self.playlist.add(p)
                added += 1
                self.log.info("加入列表", p)
            except Exception as exc:
                self.log.error("添加失败", f"{p}: {exc}")
                self.view.show_error(str(exc))
        self._refresh_state()
        if added and self.machine.state == PlayerState.IDLE:
            self._load_index(0, autoplay=False)

    def play(self) -> None:
        if self.playlist.count == 0:
            self.view.show_error("播放列表为空，请先打开音频文件。")
            self.log.warn("空列表播放", "已拦截")
            return
        if self.machine.state == PlayerState.PLAYING:
            self.log.warn("重复播放拦截", "当前已是播放中状态，不创建第二个播放实例")
            return
        if not self.engine.current_path and self.playlist.current_index >= 0:
            self._load_index(self.playlist.current_index, autoplay=False)
        try:
            self._fire(PlayerEvent.PLAY)
            self.engine.play()
            self.view.set_status(f"播放中：{self.playlist.current.title}")
            self.log.info("开始播放", self.engine.current_path)
        except Exception as exc:
            self.log.error("播放失败", str(exc))
            self.view.show_error(f"播放失败：{exc}")

    def pause(self) -> None:
        if not self.machine.can(PlayerEvent.PAUSE):
            return
        self._fire(PlayerEvent.PAUSE)
        self.engine.pause()
        self.view.set_status(f"已暂停于 {self.engine.position // 1000} 秒（可继续播放）")
        self.log.info("暂停", f"position={self.engine.position}ms")

    def stop(self) -> None:
        if not self.machine.can(PlayerEvent.STOP):
            return
        self._fire(PlayerEvent.STOP)
        self.engine.stop()
        self.view.set_position(0, self.engine.duration)
        self.view.set_status("已停止，播放位置归零")
        self.log.info("停止", "position=0")

    def next_track(self) -> None:
        nxt = self.playlist.next_index()
        if nxt < 0:
            self.stop()
            self.view.set_status("已是最后一首")
            return
        self._load_index(nxt, autoplay=True)

    def play_at(self, row: int) -> None:
        if 0 <= row < self.playlist.count:
            self._load_index(row, autoplay=True)

    def remove_at(self, row: int) -> None:
        """思考题 2：播放中删除当前曲目 -> 先停止释放，再更新列表与状态。"""
        cur = self.playlist.current_index
        try:
            track = self.playlist.remove(row)
        except IndexError:
            return
        self.log.info("删除曲目", track.title)
        if cur == row:
            self.engine.release()
            if self.machine.state in (PlayerState.PLAYING, PlayerState.PAUSED):
                self._fire(PlayerEvent.REMOVE_CURRENT)
            elif self.playlist.count == 0:
                self.machine.force(PlayerState.IDLE)
            self.view.set_position(0, 0)
            self.view.set_status(f"已删除正在播放的曲目「{track.title}」，播放已停止")
            self.log.warn("删除当前曲目", "先停止并释放句柄，状态回到停止/空闲")
        self._refresh_state()

    def clear_playlist(self) -> None:
        self.engine.release()
        self.playlist.clear()
        self._fire(PlayerEvent.CLEAR)
        self.view.set_position(0, 0)
        self.view.set_status("播放列表已清空")
        self.log.info("清空列表", "")

    def seek_ratio(self, ratio_value: int) -> None:
        dur = self.engine.duration
        if dur <= 0:
            return
        ms = round(ratio_value / 1000 * dur)
        self.engine.seek(ms)
        self.view.set_position(ms, dur)
        self.view.set_status(f"跳转至 {ms // 1000} 秒")
        self.log.info("进度跳转", f"{ms}ms / {dur}ms")

    def set_volume(self, value: int) -> None:
        if value > 0:
            self._last_volume = value
        self.engine.set_volume(value)
        self.engine.set_muted(False)
        self.view.set_volume_view(value, False)
        self.log.info("音量调节", f"{value}%")

    def toggle_mute(self) -> None:
        muted = not self.engine.muted
        if muted:
            self.engine.set_volume(0)
        else:
            self.engine.set_volume(self._last_volume)
        self.engine.set_muted(muted)
        self.view.set_volume_view(self._last_volume, muted)
        self.view.set_status("已静音" if muted else f"恢复音量 {self._last_volume}%")
        self.log.info("静音切换", "静音" if muted else "恢复")

    def release(self) -> None:
        self.engine.release()
        self.log.info("资源释放", "窗口关闭/退出，音频句柄已释放")

    def quit(self) -> None:
        """供菜单/关闭事件调用的退出入口。"""
        self.release()
        self.view.close()

    # ---- 引擎回调 ----
    def _on_position(self, ms: int) -> None:
        self.view.set_position(ms, self.engine.duration)

    def _on_duration(self, ms: int) -> None:
        self.view.set_position(self.engine.position, ms)
        if self.playlist.current and ms > 0:
            self.playlist.set_duration(self.playlist.current_index, ms)

    def _on_media_status(self, status_name: str) -> None:
        if "EndOfMedia" in status_name and self.machine.state == PlayerState.PLAYING:
            self.log.info("播放结束", self.engine.current_path)
            self._fire(PlayerEvent.FINISHED)
            if self.playlist.next_index() >= 0:
                self.next_track()
            else:
                self.view.set_status("列表播放完毕")
        elif "InvalidMedia" in status_name:
            self.log.error("解码失败", self.engine.current_path)
            self.view.show_error("音频文件损坏或格式不受支持，已跳过。")

    def _on_engine_error(self, message: str) -> None:
        self.log.error("播放异常", message)
        self.view.show_error(message)
