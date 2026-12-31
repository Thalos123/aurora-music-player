"""用 Qt QPainter 生成架构图与状态机图（PNG，无第三方绘图库依赖）。"""
from __future__ import annotations

import os

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen, QPolygonF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")


def font(size: int, bold: bool = False) -> QFont:
    f = QFont("Microsoft YaHei", size)
    f.setBold(bold)
    return f


def box(p: QPainter, x, y, w, h, fill, border="#cbd5e1", radius=12, border_w=2):
    p.setBrush(QColor(fill))
    p.setPen(QPen(QColor(border), border_w))
    p.drawRoundedRect(int(x), int(y), int(w), int(h), radius, radius)


def text(p: QPainter, x, y, s, size=14, bold=False, color="#1f2937", align=None):
    p.setFont(font(size, bold))
    p.setPen(QColor(color))
    r = p.drawText(int(x), int(y), s)
    return r


def arrow(p: QPainter, x1, y1, x2, y2, color="#2563eb", width=3):
    p.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor(color))
    p.drawLine(int(x1), int(y1), int(x2), int(y2))
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    L = 13
    a1 = ang + math.pi - 0.38
    a2 = ang + math.pi + 0.38
    pts = [QPointF(x2, y2),
           QPointF(x2 + L * math.cos(a1), y2 + L * math.sin(a1)),
           QPointF(x2 + L * math.cos(a2), y2 + L * math.sin(a2))]
    p.drawPolygon(QPolygonF(pts))


def gen_architecture():
    img = QImage(1400, 820, QImage.Format.Format_RGB32)
    img.fill(QColor("#f8fafc"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    text(p, 60, 58, "MelodyDesk 桌面音频播放器 · MVC 分层架构与事件流", 26, True, "#0f172a")
    text(p, 60, 92, "技术栈：Python 3.13 + PySide6 6.12 (QtWidgets / QtMultimedia) + PyInstaller", 14, False, "#64748b")

    # 顶部事件流条
    box(p, 60, 125, 1280, 110, "#ffffff", "#e2e8f0", 12)
    text(p, 82, 156, "事件驱动主流程", 15, True, "#0f172a")
    flow = ["用户操作\n点击 / 拖动 / 按键 / 拖放", "Qt 事件循环\n信号与槽派发",
            "Controller\n事件处理与状态转换", "Model\n状态 / 列表 / 音频引擎",
            "View 刷新\n按钮 / 进度条 / 列表"]
    fw, gap = 224, 27
    x0 = 82
    for i, label in enumerate(flow):
        x = x0 + i * (fw + gap)
        box(p, x, 168, fw, 54, "#eff6ff" if i in (2, 3) else "#f1f5f9", "#bfdbfe" if i in (2, 3) else "#cbd5e1", 8, 1)
        p.setFont(font(11, True))
        p.setPen(QColor("#1e293b"))
        p.drawText(int(x), 168, int(fw), 54, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter, label)
        if i < len(flow) - 1:
            arrow(p, x + fw + 3, 195, x + fw + gap - 3, 195, "#2563eb", 2)

    # 三层卡片
    layers = [
        (60, "View 视图层", "#ecfeff", "#06b6d4", [
            "app/view/main_window.py",
            "• QVBoxLayout / QHBoxLayout 布局管理",
            "• 菜单栏 + 快捷键（空格 / Ctrl+O / Ctrl+M）",
            "• 播放列表 QListView、进度与音量滑块",
            "• 只发出用户意图信号，不操作播放引擎",
        ]),
        (515, "Controller 控制层", "#eff6ff", "#2563eb", [
            "app/controller/player_controller.py",
            "• 绑定 View 信号与 Model 接口",
            "• 依状态转换表驱动 play/pause/stop",
            "• 播放结束自动下一首、异常捕获与日志",
            "• 切歌/关闭时释放音频句柄",
        ]),
        (970, "Model 模型层", "#f0fdf4", "#16a34a", [
            "state.py / playlist.py / engine.py / logger.py",
            "• StateMachine：空闲/播放/暂停/停止四态",
            "• PlaylistModel：队列与当前索引",
            "• AudioEngine：QMediaPlayer 封装",
            "• EventLogger：时间 级别 事件 详情",
        ]),
    ]
    for x, title, bg, accent, items in layers:
        box(p, x, 275, 370, 330, bg, accent, 14, 2)
        box(p, x, 275, 370, 48, accent, accent, 14, 0)
        p.setFont(font(17, True))
        p.setPen(QColor("#ffffff"))
        p.drawText(int(x), 275, 370, 48, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter, title)
        for j, s in enumerate(items):
            text(p, x + 18, 352 + j * 46, s, 12 if j else 11, j == 0, "#0f172a" if j == 0 else "#334155")

    # 层间箭头
    arrow(p, 432, 440, 510, 440, "#2563eb", 3)
    arrow(p, 887, 440, 965, 440, "#16a34a", 3)
    text(p, 430, 420, "信号", 11, True, "#2563eb")
    text(p, 888, 420, "调用", 11, True, "#16a34a")

    box(p, 60, 640, 1280, 130, "#ffffff", "#e2e8f0", 12)
    text(p, 82, 674, "工程规范与证据沉淀", 15, True, "#0f172a")
    text(p, 82, 708, "• 资源释放：切换曲目 / 关闭窗口前调用 AudioEngine.release()，停止播放并清空 QMediaPlayer 源", 13, False, "#334155")
    text(p, 82, 738, "• 线程与定时器：Qt 信号槽均在主线程投递，positionChanged 直接刷新 UI，无跨线程控件访问", 13, False, "#334155")
    text(p, 82, 768, "• 可验证证据：架构图、状态机图、10 张运行截图、T01~T12 测试清单、D01~D03 缺陷案例、打包可执行文件", 13, False, "#334155")
    p.end()
    out = os.path.join(DOCS, "architecture.png")
    img.save(out)
    print("diagram:", out)


def gen_state_machine():
    img = QImage(1400, 780, QImage.Format.Format_RGB32)
    img.fill(QColor("#f8fafc"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    text(p, 60, 56, "播放器状态机 · 四态转换图", 26, True, "#0f172a")
    text(p, 60, 90, "状态由 StateMachine.TRANSITIONS 显式约束，按钮启用状态由 button_flags() 派生", 14, False, "#64748b")

    states = [
        (90, 320, 200, 90, "空闲 IDLE", "#f1f5f9", "#64748b"),
        (420, 320, 220, 90, "停止 STOPPED", "#dbeafe", "#2563eb"),
        (810, 170, 230, 90, "播放中 PLAYING", "#dcfce7", "#16a34a"),
        (810, 460, 230, 90, "暂停 PAUSED", "#fef3c7", "#d97706"),
    ]
    for x, y, w, h, label, bg, border in states:
        box(p, x, y, w, h, bg, border, 18, 3)
        p.setFont(font(18, True))
        p.setPen(QColor("#0f172a"))
        p.drawText(int(x), int(y), int(w), int(h), Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter, label)

    # 空闲 -> 停止（打开）
    arrow(p, 292, 365, 414, 365, "#2563eb", 3)
    text(p, 292, 335, "打开（校验格式）", 12, True, "#1e40af")

    # 停止 -> 播放中（播放）
    arrow(p, 610, 342, 806, 240, "#16a34a", 3)
    text(p, 620, 260, "播放", 13, True, "#166534")
    # 播放中 -> 暂停（暂停）
    arrow(p, 875, 262, 875, 456, "#d97706", 3)
    text(p, 680, 350, "暂停（记录位置）", 13, True, "#92400e")
    # 暂停 -> 播放中（播放续播）
    arrow(p, 985, 458, 985, 264, "#16a34a", 3)
    text(p, 1000, 350, "播放（续播）", 13, True, "#166534")
    # 播放中 -> 停止（停止 / 播放结束无下一首）
    arrow(p, 810, 240, 636, 320, "#dc2626", 3)
    text(p, 560, 145, "停止 / 播放结束（无下一首，位置归零）", 12, True, "#b91c1c")
    # 暂停 -> 停止（停止）
    arrow(p, 808, 502, 642, 412, "#dc2626", 3)
    text(p, 650, 505, "停止", 13, True, "#b91c1c")

    # 清空 / 删除当前曲目 -> 空闲（下方通道）
    p.setPen(QPen(QColor("#64748b"), 2))
    p.drawLine(530, 412, 530, 655)
    p.drawLine(530, 655, 190, 655)
    arrow(p, 190, 655, 190, 414, "#64748b", 2)
    text(p, 560, 625, "清空列表 → 空闲；删除当前曲目 → 停止 / 空闲", 12, True, "#475569")

    box(p, 60, 695, 1280, 68, "#ffffff", "#e2e8f0", 12)
    text(p, 82, 722, "非法转换拦截（InvalidStateTransition）与自动续播", 14, True, "#b91c1c")
    text(p, 82, 750, "• 空闲不能直接「播放」或「暂停」   • 播放中不能直接「打开」（须先停止释放设备，见 D02）   • 播放结束有下一首时自动切换并继续播放", 12, False, "#334155")
    p.end()
    out = os.path.join(DOCS, "state_machine.png")
    img.save(out)
    print("diagram:", out)


if __name__ == "__main__":
    app = QGuiApplication([])
    gen_architecture()
    gen_state_machine()
