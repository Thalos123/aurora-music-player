"""播放器状态机：空闲 / 播放中 / 暂停 / 停止。

把「当前状态下允许做什么」显式化为转换表，避免界面按钮状态与播放引擎脱节。
"""
from __future__ import annotations

from enum import Enum


class PlayerState(str, Enum):
    IDLE = "空闲"
    PLAYING = "播放中"
    PAUSED = "暂停"
    STOPPED = "停止"


class PlayerEvent(str, Enum):
    OPEN = "打开"
    PLAY = "播放"
    PAUSE = "暂停"
    STOP = "停止"
    FINISHED = "播放结束"
    NEXT = "下一首"
    REMOVE_CURRENT = "删除当前曲目"
    CLEAR = "清空列表"


# 状态转换表： (当前状态, 事件) -> 目标状态；未列出的组合一律视为非法
TRANSITIONS: dict[tuple[PlayerState, PlayerEvent], PlayerState] = {
    (PlayerState.IDLE, PlayerEvent.OPEN): PlayerState.STOPPED,
    (PlayerState.STOPPED, PlayerEvent.OPEN): PlayerState.STOPPED,
    (PlayerState.PAUSED, PlayerEvent.OPEN): PlayerState.STOPPED,
    # 注意：PLAYING 状态下不允许直接 OPEN，须先 STOP 以释放设备（缺陷修复点 D02）

    (PlayerState.STOPPED, PlayerEvent.PLAY): PlayerState.PLAYING,
    (PlayerState.PAUSED, PlayerEvent.PLAY): PlayerState.PLAYING,
    (PlayerState.PLAYING, PlayerEvent.PLAY): PlayerState.PLAYING,  # 幂等，防止重复实例

    (PlayerState.PLAYING, PlayerEvent.PAUSE): PlayerState.PAUSED,
    (PlayerState.PLAYING, PlayerEvent.STOP): PlayerState.STOPPED,
    (PlayerState.PAUSED, PlayerEvent.STOP): PlayerState.STOPPED,
    (PlayerState.STOPPED, PlayerEvent.STOP): PlayerState.STOPPED,

    (PlayerState.PLAYING, PlayerEvent.FINISHED): PlayerState.STOPPED,
    (PlayerState.PLAYING, PlayerEvent.NEXT): PlayerState.PLAYING,
    (PlayerState.PAUSED, PlayerEvent.NEXT): PlayerState.PLAYING,
    (PlayerState.STOPPED, PlayerEvent.NEXT): PlayerState.PLAYING,

    (PlayerState.PLAYING, PlayerEvent.REMOVE_CURRENT): PlayerState.STOPPED,
    (PlayerState.PAUSED, PlayerEvent.REMOVE_CURRENT): PlayerState.STOPPED,
    (PlayerState.STOPPED, PlayerEvent.REMOVE_CURRENT): PlayerState.STOPPED,
    (PlayerState.IDLE, PlayerEvent.CLEAR): PlayerState.IDLE,
    (PlayerState.STOPPED, PlayerEvent.CLEAR): PlayerState.IDLE,
    (PlayerState.PAUSED, PlayerEvent.CLEAR): PlayerState.IDLE,
    (PlayerState.PLAYING, PlayerEvent.CLEAR): PlayerState.IDLE,
}


class InvalidStateTransition(ValueError):
    """当事件在当前状态下不被允许时抛出。"""


class StateMachine:
    """纯状态转换逻辑，不依赖 Qt，可独立单元测试。"""

    def __init__(self) -> None:
        self._state = PlayerState.IDLE
        self.history: list[tuple[str, str, str]] = []

    @property
    def state(self) -> PlayerState:
        return self._state

    def can(self, event: PlayerEvent) -> bool:
        return (self._state, event) in TRANSITIONS

    def transition(self, event: PlayerEvent) -> PlayerState:
        key = (self._state, event)
        if key not in TRANSITIONS:
            raise InvalidStateTransition(
                f"非法状态转换：{self._state.value} --{event.value}--> ?"
            )
        old = self._state
        self._state = TRANSITIONS[key]
        self.history.append((old.value, event.value, self._state.value))
        return self._state

    def force(self, state: PlayerState) -> None:
        """仅在初始化或严重错误恢复时使用。"""
        self._state = state

    def button_flags(self) -> dict[str, bool]:
        """由状态表派生按钮启用状态，视图层只读取不判断。"""
        return {
            "play": self.can(PlayerEvent.PLAY),
            "pause": self.can(PlayerEvent.PAUSE),
            "stop": self.can(PlayerEvent.STOP),
            "next": self.can(PlayerEvent.NEXT),
        }
