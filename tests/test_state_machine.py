"""状态机与播放队列的纯逻辑单元测试（不依赖 GUI，可自动运行）。"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.model.state import (  # noqa: E402
    InvalidStateTransition, PlayerEvent, PlayerState, StateMachine,
)


class TestStateMachine(unittest.TestCase):
    def test_normal_flow(self):
        m = StateMachine()
        self.assertEqual(m.state, PlayerState.IDLE)
        self.assertEqual(m.transition(PlayerEvent.OPEN), PlayerState.STOPPED)
        self.assertEqual(m.transition(PlayerEvent.PLAY), PlayerState.PLAYING)
        self.assertEqual(m.transition(PlayerEvent.PAUSE), PlayerState.PAUSED)
        self.assertEqual(m.transition(PlayerEvent.PLAY), PlayerState.PLAYING)
        self.assertEqual(m.transition(PlayerEvent.FINISHED), PlayerState.STOPPED)

    def test_idempotent_play(self):
        """思考题 1：播放中再次点击播放，状态保持 PLAYING，不产生重复实例。"""
        m = StateMachine()
        m.transition(PlayerEvent.OPEN)
        m.transition(PlayerEvent.PLAY)
        self.assertEqual(m.transition(PlayerEvent.PLAY), PlayerState.PLAYING)
        self.assertEqual(len([h for h in m.history if h[1] == "播放"]), 2)
        self.assertEqual(m.state, PlayerState.PLAYING)

    def test_illegal_transitions(self):
        m = StateMachine()
        with self.assertRaises(InvalidStateTransition):
            m.transition(PlayerEvent.PAUSE)   # 空闲时不能暂停
        with self.assertRaises(InvalidStateTransition):
            m.transition(PlayerEvent.PLAY)    # 空闲时不能直接播放
        m.transition(PlayerEvent.OPEN)
        m.transition(PlayerEvent.PLAY)
        with self.assertRaises(InvalidStateTransition):
            m.transition(PlayerEvent.OPEN)    # 播放中不能再次打开（须先停止）

    def test_delete_current(self):
        """思考题 2：删除正在播放曲目 -> 先停止释放，状态转 STOPPED。"""
        m = StateMachine()
        m.transition(PlayerEvent.OPEN)
        m.transition(PlayerEvent.PLAY)
        self.assertEqual(m.transition(PlayerEvent.REMOVE_CURRENT), PlayerState.STOPPED)

    def test_button_flags(self):
        m = StateMachine()
        self.assertFalse(m.button_flags()["play"])
        m.transition(PlayerEvent.OPEN)
        self.assertTrue(m.button_flags()["play"])
        self.assertFalse(m.button_flags()["pause"])
        m.transition(PlayerEvent.PLAY)
        self.assertTrue(m.button_flags()["pause"])
        self.assertTrue(m.button_flags()["stop"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
