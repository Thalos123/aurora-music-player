# MelodyDesk 桌面音频播放器（智能软件工程 · 实验三）

## 技术栈与选型理由
- **Python 3.13.14**：语法简洁，标准库与第三方生态完善，便于快速实现与调试。
- **PySide6 6.12.1（QtWidgets + QtMultimedia）**：Qt 信号/槽天然契合事件驱动模型；`QVBoxLayout/QHBoxLayout` 等布局管理器支持窗口自适应；`QMediaPlayer + QAudioOutput` 通过 Windows 多媒体后端支持 MP3/WAV/OGG，无需自行解码；Qt Designer 与 Qt 文档成熟。
- **PyInstaller 6.22.3**：一键打包为独立可执行程序，便于在未安装 Python 的机器上运行。
- **lameenc 1.9.0**：生成无版权 MP3 测试素材（WAV 由标准库 `wave` 合成）。

## MVC 分层
```
app/
├── main.py                    # 入口，组装 MVC，--demo 自动取证
├── model/
│   ├── state.py               # PlayerState 枚举 + TRANSITIONS 状态转换表 + StateMachine
│   ├── playlist.py            # PlaylistModel(QAbstractListModel)：队列数据与当前索引
│   ├── engine.py              # AudioEngine：QMediaPlayer/QAudioOutput 封装
│   └── logger.py              # EventLogger：「时间 级别 事件 详情」
├── view/
│   └── main_window.py         # MainWindow：布局、控件、快捷键、拖放，只发信号
└── controller/
    └── player_controller.py   # PlayerController：信号绑定、状态机驱动、异常与日志
assets/
├── demo_chord.wav             # 自制 8s C 大调分解和弦（44100Hz 16bit 单声道）
└── demo_melody.mp3            # 自制 10s C 大调旋律（128kbps MP3）
tests/
├── test_state_machine.py      # 状态机与播放列表单元测试
└── test_checklist.md          # T01~T09 功能测试清单与结果
docs/
├── architecture.png           # MVC 架构与事件流图
├── state_machine.png          # 四态状态机转换图
└── screenshots/               # 10 张真实运行界面截图
tools/
└── gen_assets.py              # 音频素材合成脚本
```

## 运行
```bash
pip install -r requirements.txt
python -m app.main              # 启动播放器
python -m app.main --demo       # 自动演示并保存 10 张界面截图
```

## 打包
```bash
pyinstaller --noconfirm --clean --onedir --windowed --name MelodyDesk \
  --add-data "assets;assets" \
  --add-binary "<PySide6>/plugins/multimedia;PySide6/plugins/multimedia" \
  launcher.py
# 产物：dist_v1/MelodyDesk/MelodyDesk.exe（约 132 MB）
```

说明：`launcher.py` 将项目根目录加入 `sys.path`，保证 PyInstaller 正确分析 `app` 包与 `PySide6.QtMultimedia`；`--add-binary` 补齐 ffmpegmediaplugin.dll / windowsmediaplugin.dll 多媒体后端插件。

## 快捷键
| 按键 | 功能 |
|---|---|
| 空格 | 播放 / 暂停 |
| Ctrl+O | 打开音频 |
| Ctrl+M | 静音切换 |
| Ctrl+Q | 退出 |
| Delete | 删除选中曲目 |
| 拖拽文件 | 添加到播放列表 |
