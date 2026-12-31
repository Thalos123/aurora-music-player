# 缺陷案例与修复记录

本次开发中通过界面验收、单元测试与日志定位到 3 个真实缺陷，均已完成修复与回归测试。

## 主缺陷案例 D01：播放列表曲目文字不显示

| 项目 | 内容 |
|---|---|
| 现象 | 打开 2 个音频后，列表标题显示「2 首」、状态栏显示「已加载」，但 `QListView` 区域完全空白，看不到任何曲目行（证据：`缺陷案例_D01_修复前_QSS列表文字空白.png`） |
| 复现步骤 | 1. 启动程序；2. 点击「打开文件」选择 `demo_chord.wav` 与 `demo_melody.mp3`；3. 观察播放列表区域 |
| 定位过程 | 打印 `PlaylistModel.rowCount()==2`、`data(index(0))=="▶ demo_chord.wav"`、`visualRect(index(0))==QRect(0,0,630,47)`，说明模型与布局均正常；临时替换为最简 QSS 后文字立即出现，确认问题出在样式表 |
| 原因分析 | QSS 中对 `QListView::item` 设置了 `padding: 8px 6px; border-radius: 5px;`。Qt 样式表对视图项（view item）应用盒模型 padding 时改变了项委托的文本绘制区域，导致文字被裁切到不可见区域 |
| 修复方案 | 删除 `QListView::item` 的 padding/border-radius 规则，仅保留 `QListView::item:selected` 与 `:hover` 背景色，并在 `QListView` 上显式设置 `color: #1f2937`（`app/view/main_window.py`） |
| 验证结果 | 重新运行自动演示，`02_loaded.png`~`10_remove_current.png` 中两首曲目、当前曲目「▶」标记均正常显示；证据：`缺陷案例_D01_修复后_列表正常显示.png` |

## 缺陷案例 D02：状态机允许「播放中直接打开」导致设备未先释放

| 项目 | 内容 |
|---|---|
| 现象 | 单元测试 `test_illegal_transitions` 失败：`(PLAYING, OPEN)` 被状态转换表允许，播放过程中直接触发打开会绕过「先停止释放设备」的流程 |
| 复现步骤 | 运行 `python tests/test_state_machine.py`，观察 `test_illegal_transitions` 报 `AssertionError: InvalidStateTransition not raised` |
| 原因分析 | `app/model/state.py` 初始转换表中误将 `(PLAYING, PlayerEvent.OPEN)` 列入合法转换；而控制器 `open_files()` 的前置逻辑是先 `engine.release()` 并 `machine.force(IDLE)` 再触发 `OPEN`，两者语义冲突，状态表没能约束非法入口 |
| 修复方案 | 从 `TRANSITIONS` 删除 `(PLAYING, OPEN)`，并保留控制器中「先释放句柄→复位空闲→再加载」的正确顺序 |
| 验证结果 | 单元测试 5/5 通过；GUI 验收 T10（非法转换拦截）通过 |

## 缺陷案例 D03：损坏文件异步解码异常与进度条拖动抖动

| 项目 | 内容 |
|---|---|
| 现象 | ① 打开伪装成 `.mp3` 的损坏文件后，QMediaPlayer 异步报解码错误，但损坏条目仍留在列表中且文件句柄被占用（删除临时文件报 `WinError 32`）；② 拖动进度条时引擎 `positionChanged` 回调反向覆盖滑块位置，导致拖动抖动 |
| 原因分析 | ① 仅校验后缀与存在性，未同步校验文件头，异步解码失败未回滚列表；② 定时器/信号刷新与用户拖动共享同一个 `QSlider`，缺少拖动状态互斥 |
| 修复方案 | ① 新增 `probe_audio()` 同步预校验（WAV 读 `wave` 头、MP3 检查 MPEG 帧同步头），在加入列表前拦截损坏文件，并从探针获得时长提示避免异步时长未就绪时无法跳转；② 视图增加 `_dragging` 标志，`sliderPressed` 置位期间忽略 `set_position()`，`sliderReleased` 再执行 `seek` |
| 验证结果 | GUI 验收 T03（进度跳转）、T06（损坏文件）、T12（拖动防冲突回归）全部通过；12/12 测试通过 |
