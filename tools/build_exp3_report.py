# -*- coding: utf-8 -*-
"""生成实验三报告：可复制 HTML（内嵌 14 张图）+ 心得 HTML。"""
from __future__ import annotations

import base64
import io
import os
import re

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, Qt
from PySide6.QtGui import QGuiApplication, QImage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESK = r"C:\Users\33134_zbon5dy\Desktop"
DOCS = os.path.join(ROOT, "docs")

IMAGES = [
    os.path.join(DOCS, "architecture.png"),
    os.path.join(DOCS, "state_machine.png"),
    os.path.join(DOCS, "screenshots", "01_idle.png"),
    os.path.join(DOCS, "screenshots", "02_loaded.png"),
    os.path.join(DOCS, "screenshots", "03_playing.png"),
    os.path.join(DOCS, "screenshots", "04_paused.png"),
    os.path.join(DOCS, "screenshots", "05_seek.png"),
    os.path.join(DOCS, "screenshots", "06_volume.png"),
    os.path.join(DOCS, "screenshots", "07_mute.png"),
    os.path.join(DOCS, "screenshots", "08_next_track.png"),
    os.path.join(DOCS, "screenshots", "09_stopped.png"),
    os.path.join(DOCS, "screenshots", "10_remove_current.png"),
    os.path.join(DOCS, "缺陷案例_D01_修复前_QSS列表文字空白.png"),
    os.path.join(DOCS, "缺陷案例_D01_修复后_列表正常显示.png"),
]


def img_data_uri(path: str, max_width: int = 1000, quality: int = 78) -> str:
    im = QImage(path)
    if im.width() > max_width:
        im = im.scaledToWidth(max_width, Qt.TransformationMode.SmoothTransformation)
    ba = QByteArray()
    buf = QBuffer(ba)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    im.save(buf, "JPEG", quality)
    buf.close()
    return "data:image/jpeg;base64," + base64.b64encode(bytes(ba)).decode("ascii")


def ent(s: str) -> str:
    return "".join(c if ord(c) < 128 else "&#x%X;" % ord(c) for c in s)


def build_report() -> str:
    checklist = open(os.path.join(ROOT, "tests", "test_checklist.md"), encoding="utf-8").read()
    rows = []
    for line in checklist.splitlines():
        if re.match(r"^\| T\d\d", line):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) >= 5:
                rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells[:5]) + "</tr>")
    test_table = "<table><tr><th>编号</th><th>测试场景</th><th>预期结果</th><th>实际结果</th><th>结论</th></tr>" + "".join(rows) + "</table>"

    body = f"""
<p style="font-weight:700;font-size:16pt;">智能软件工程实验三 · 桌面音频播放器（MelodyDesk）实验报告</p>
<p>姓名：郑依琳　　学号：116902024007　　课程：智能软件工程　　实验时长：约 180 分钟</p>

<p style="font-weight:700;font-size:14pt;">一、需求分析与架构设计</p>
<p>本实验要求独立开发一个桌面 GUI 音频播放器，覆盖从需求分析、架构设计、界面搭建、播放核心、列表与进度音量控制、异常处理、系统测试到打包部署的完整工程闭环。功能边界如下：核心功能包括打开本地音频文件、播放/暂停/停止、进度显示与拖动跳转、音量调节与静音、播放列表管理；扩展功能包括 MP3/WAV/OGG 等常见格式支持、播放结束自动下一首、快捷键、拖拽文件到窗口、日志输出与资源释放。</p>
<p>按 MVC 模式分层：Model 层由 StateMachine（四态状态机与转换表）、PlaylistModel（基于 QAbstractListModel 的队列模型）、AudioEngine（QMediaPlayer + QAudioOutput 封装）和 EventLogger 组成，只管理状态、队列与音频设备；View 层 MainWindow 负责窗口、控件、布局管理、菜单栏与快捷键，只发出「用户意图」信号，不直接调用播放引擎；Controller 层 PlayerController 订阅 View 信号与引擎回调，依据状态转换表驱动播放流程并同步刷新界面。事件流为：用户操作（点击/拖动/按键/拖放）→ Qt 事件循环 → View 信号 → Controller 处理与状态转换 → Model 更新 → 信号通知 → View 刷新。</p>
<p style="text-align:center;"><img src="{{{{IMG:1}}}}" style="max-width:100%;" alt="图 1 MVC 架构与事件流图"></p>
<p>目录结构：app/model/（state.py、playlist.py、engine.py、logger.py）、app/view/main_window.py、app/controller/player_controller.py、app/main.py（入口与自动取证）、assets/（两个自制音频）、tests/（单元测试与 T01~T12 验收）、docs/（架构图、状态机图、10 张界面截图、缺陷案例）、tools/（素材生成与绘图脚本）。Git 仓库初始化于项目根目录，首个提交记录技术栈选型与架构决策。</p>

<p style="font-weight:700;font-size:14pt;">二、技术栈选型理由与环境版本</p>
<p>选用 Python 3.13 + PySide6 6.12（QtWidgets + QtMultimedia）+ PyInstaller 6.22.3。选型理由：① Qt 的信号/槽机制与桌面应用的事件驱动模型天然对应，View 只需 emit 信号即可与 Controller 解耦，避免回调地狱；② QVBoxLayout/QHBoxLayout 等布局管理器可让控件随窗口缩放按比例调整，满足「用布局管理器而非绝对定位」的要求；③ QtMultimedia 的 QMediaPlayer + QAudioOutput 通过本机 FFmpeg/Windows Media 后端直接解码 MP3、WAV、OGG，上层无需处理音频采样数据，且 positionChanged/durationChanged/mediaStatusChanged 信号便于实现定时器进度刷新与播放结束自动切歌；④ PyInstaller 能将 Qt 运行时与资源一并打包为独立目录程序，便于分发；⑤ Python 语法简洁、标准库 wave 可直接合成 WAV 测试素材，配合 lameenc 生成 MP3，素材完全自制、无版权风险。</p>
<table>
<tr><th>组件</th><th>版本 / 说明</th></tr>
<tr><td>操作系统</td><td>Windows 11（x64）</td></tr>
<tr><td>语言与解释器</td><td>Python 3.13.14</td></tr>
<tr><td>GUI 与多媒体框架</td><td>PySide6-Essentials / Addons 6.12.1，shiboken6 6.12.1；QtWidgets、QtCore、QtGui、QtMultimedia</td></tr>
<tr><td>多媒体后端</td><td>QtMultimedia FFmpeg 后端（FFmpeg 内置解码 MP3/WAV/OGG）</td></tr>
<tr><td>打包工具</td><td>PyInstaller 6.22.3（onedir --windowed）</td></tr>
<tr><td>IDE 与工具</td><td>VS Code、Git 2.55.0、lameenc 1.9.0（生成 MP3 素材）</td></tr>
<tr><td>音频素材</td><td>assets/demo_chord.wav（自制 8s C 大调分解和弦，22050Hz/16bit 单声道，344 KB）；assets/demo_melody.mp3（自制 10s C 大调旋律，128kbps，157 KB）</td></tr>
</table>
<p>环境搭建阶段按「空窗口 → 绑定关闭事件 → 加载音频并播放 3 秒 → 停止并确认进程退出」完成最小验证；先验证后端可用再展开业务开发，避免了写完界面才发现无法解码的问题。</p>

<p style="font-weight:700;font-size:14pt;">三、GUI 界面设计与布局</p>
<p>主窗口由 QVBoxLayout 纵向组织五个区域：标题与状态徽章、当前曲目、播放列表（QListView，占剩余空间 stretch=1）、控制按钮行（QHBoxLayout 均匀拉伸）、进度区与音量区（QHBoxLayout），底部 QStatusBar 显示实时状态。所有控件均通过布局管理器定位，窗口缩放时按钮等比例伸缩、列表自适应占满剩余高度。</p>
<p>控件初始状态与模型初始状态严格一致：列表为空时 StateMachine 处于「空闲」，播放/暂停/停止/下一首按钮全部禁用，进度条与时间归零；打开文件后状态转为「停止」，播放与下一首按钮启用，暂停按钮禁用；播放中暂停按钮启用、播放按钮禁用（通过 button_flags() 由状态表派生，避免散落的 if 判断）。菜单栏提供「文件(F)、播放(P)、帮助(H)」，并绑定快捷键。</p>
<table><tr><th>快捷键</th><th>功能</th><th>快捷键</th><th>功能</th></tr>
<tr><td>空格</td><td>播放 / 暂停切换</td><td>Ctrl+O</td><td>打开音频文件</td></tr>
<tr><td>Ctrl+M</td><td>静音切换</td><td>Ctrl+Q</td><td>退出并释放资源</td></tr>
<tr><td>Delete</td><td>删除选中曲目</td><td>拖拽文件</td><td>追加到播放列表</td></tr>
</table>
<p style="text-align:center;"><img src="{{{{IMG:3}}}}" style="max-width:100%;" alt="图 2 初始空闲界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:4}}}}" style="max-width:100%;" alt="图 3 打开 WAV 与 MP3 后的界面"></p>

<p style="font-weight:700;font-size:14pt;">四、播放器状态机与核心功能实现</p>
<p>播放器抽象为「空闲 IDLE、播放中 PLAYING、暂停 PAUSED、停止 STOPPED」四种状态，所有合法转换集中定义在 app/model/state.py 的 TRANSITIONS 字典中，未列出的组合一律抛出 InvalidStateTransition 并记录告警日志。状态转换表如下：</p>
<table>
<tr><th>当前状态</th><th>事件</th><th>目标状态</th><th>说明</th></tr>
<tr><td>空闲</td><td>打开</td><td>停止</td><td>校验存在性、格式与文件头后加载</td></tr>
<tr><td>停止 / 暂停</td><td>打开</td><td>停止</td><td>先释放上一首句柄再加载</td></tr>
<tr><td>停止 / 暂停</td><td>播放</td><td>播放中</td><td>停止从 0 秒开始；暂停从记录位置续播</td></tr>
<tr><td>播放中</td><td>播放</td><td>播放中</td><td>幂等保护，不创建第二个播放实例</td></tr>
<tr><td>播放中</td><td>暂停</td><td>暂停</td><td>QMediaPlayer.pause() 保留当前位置</td></tr>
<tr><td>播放中 / 暂停</td><td>停止</td><td>停止</td><td>位置归零，进度条重置</td></tr>
<tr><td>播放中</td><td>播放结束</td><td>停止 / 播放中</td><td>有下一首自动切换播放，无下一首回到停止</td></tr>
<tr><td>播放中 / 暂停</td><td>删除当前曲目</td><td>停止</td><td>先停止并释放句柄，再更新列表</td></tr>
<tr><td>任意状态</td><td>清空列表</td><td>空闲</td><td>清空队列并释放设备</td></tr>
</table>
<p style="text-align:center;"><img src="{{{{IMG:2}}}}" style="max-width:100%;" alt="图 4 播放器四态状态机转换图"></p>
<p>核心功能演示：① 打开与播放——QFileDialog 选择多个音频或把文件拖入窗口，Controller 调用 probe_audio() 同步校验后加入 PlaylistModel，_load_index() 先释放旧句柄再 QMediaPlayer.setSource()，日志记「打开文件」与「开始播放」；② 暂停与停止——暂停记录位置以便续播，停止把 position 归零，二者语义分离；③ 进度显示与拖动跳转——positionChanged 信号在主线程刷新 QSlider 与时间标签（00:12 / 03:45 格式），拖动时 _dragging 标志暂停自动刷新，sliderReleased 按 0~1000 比例换算毫秒调用 setPosition()；④ 音量与静音——QSlider 0~100 映射到 QAudioOutput.setVolume(v/100)，静音保存原音量并置 0，取消静音恢复；⑤ 播放列表与下一首——PlaylistModel 维护队列与当前索引，双击列表项播放并高亮「▶」标记，播放结束 EndOfMedia 自动触发下一首。</p>
<p style="text-align:center;"><img src="{{{{IMG:5}}}}" style="max-width:100%;" alt="图 5 播放中界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:6}}}}" style="max-width:100%;" alt="图 6 暂停界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:7}}}}" style="max-width:100%;" alt="图 7 进度拖动跳转界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:8}}}}" style="max-width:100%;" alt="图 8 音量调节界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:9}}}}" style="max-width:100%;" alt="图 9 静音切换界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:10}}}}" style="max-width:100%;" alt="图 10 播放结束/下一首切换至 MP3"></p>
<p style="text-align:center;"><img src="{{{{IMG:11}}}}" style="max-width:100%;" alt="图 11 停止界面"></p>
<p style="text-align:center;"><img src="{{{{IMG:12}}}}" style="max-width:100%;" alt="图 12 删除当前曲目后界面"></p>

<p style="font-weight:700;font-size:14pt;">五、异常处理与状态管理</p>
<p>针对实验要求的边界情况建立分层防御：文件不存在、格式不支持由 PlaylistModel.add 校验；文件损坏由 engine.probe_audio() 同步校验（WAV 读 wave 头，MP3 检查 MPEG 帧同步头）后拦截，避免异步解码失败留下坏条目或占用文件句柄；设备占用、解码失败由 QMediaPlayer.errorOccurred / mediaStatusChanged(InvalidMedia) 捕获，给出 QMessageBox 友好提示并写入日志；空列表点击播放、快速连续点击播放由 Controller 依据状态机拦截；拖动进度条与 positionChanged 刷新通过 _dragging 互斥，避免互相干扰。</p>
<p>资源释放时机明确：切换曲目时先 engine.release() 停止并 setSource(QUrl()) 清空源；关闭窗口/退出时 quit() → release()，取消定时器、释放音频设备并写日志。日志采用「时间 级别 事件 详情」格式，例如：2026-12-31 15:23:29 INFO 状态转换 播放 -&gt; 播放中（曲目：demo_chord.wav），保存于 logs/player.log，覆盖打开、播放、暂停、跳转、音量、错误与释放等事件。</p>

<p style="font-weight:700;font-size:14pt;">六、测试清单与缺陷案例</p>
<p>编写 tests/test_state_machine.py 对状态转换、幂等播放、非法转换、按钮标志进行单元测试（5/5 通过），并编写 tests/run_gui_tests.py 在真实 Model/View/Controller 与 QtMultimedia 后端上自动执行 T01~T12 验收，结果 12/12 全部通过：</p>
{test_table}
<p>完整缺陷案例 D01（播放列表曲目文字不显示）：<b>现象</b>——打开 2 个音频后，列表标题显示「2 首」、状态栏显示已加载，但 QListView 区域完全空白，看不到曲目行。<b>复现步骤</b>——启动程序 → 点击「打开文件」选择 demo_chord.wav 与 demo_melody.mp3 → 观察列表区域。<b>定位过程</b>——打印 model.rowCount()==2、data(index(0))=="▶ demo_chord.wav"、visualRect(index(0))==QRect(0,0,630,47)，确认模型与布局均正常；临时替换为最简 QSS 后文字立即出现，锁定问题在样式表。<b>原因分析</b>——QSS 中对 QListView::item 设置了 padding 与 border-radius，Qt 样式表对视图项应用盒模型 padding 时改变了项委托的文本绘制区域，导致文字被裁切不可见。<b>修复方案</b>——删除 QListView::item 的 padding/border-radius 规则，仅保留 :selected 与 :hover 背景，并在 QListView 显式设置 color: #1f2937。<b>验证结果</b>——重新运行演示，02~10 号截图中曲目与「▶」当前标记均正常显示，T01~T12 回归全部通过。</p>
<p style="text-align:center;"><img src="{{{{IMG:13}}}}" style="max-width:100%;" alt="图 13 缺陷 D01 修复前：列表空白"></p>
<p style="text-align:center;"><img src="{{{{IMG:14}}}}" style="max-width:100%;" alt="图 14 缺陷 D01 修复后：列表正常显示"></p>
<p>另记录两处修复：D02 状态机误允许「播放中直接打开」，单元测试 test_illegal_transitions 暴露后从 TRANSITIONS 删除该组合（T10 回归通过）；D03 损坏文件异步解码未回滚与进度条拖动抖动，新增 probe_audio() 前置校验与 _dragging 互斥（T03/T06/T12 回归通过），详见 docs/defect_case.md。</p>

<p style="font-weight:700;font-size:14pt;">七、打包部署与提交</p>
<p>使用 launcher.py 作为 PyInstaller 入口，执行 pyinstaller --noconfirm --clean --onedir --windowed --name MelodyDesk --add-data "assets;assets" --add-binary "PySide6/plugins/multimedia;PySide6/plugins/multimedia" launcher.py，产物为 dist_v1/MelodyDesk/MelodyDesk.exe（约 132 MB，含 Qt 运行时、Qt6Multimedia、ffmpegmediaplugin.dll、windowsmediaplugin.dll 与 assets 素材）。首次打包曾因入口脚本路径导致 app 包与 QtMultimedia 插件未被收集，改为 launcher.py 显式将项目根加入 sys.path 并补充多媒体插件目录后解决；在打包后的 exe 上以 --demo 实测启动、解码 WAV/MP3、状态转换、10 张截图采集与正常退出（exit=0），不依赖本机 Python 开发环境。</p>
<table><tr><th>打包检查项</th><th>结果</th></tr>
<tr><td>可执行文件在目标机器启动</td><td>通过（dist_v1/MelodyDesk/MelodyDesk.exe，--demo 验证 exit=0）</td></tr>
<tr><td>不依赖本机额外开发环境配置</td><td>通过（Qt 运行时与插件随包分发）</td></tr>
<tr><td>音频素材随程序分发</td><td>通过（assets 内置 WAV 与 MP3 各 1 个）</td></tr>
<tr><td>窗口关闭后进程完全退出</td><td>通过（T09 资源释放验证）</td></tr>
<tr><td>首次启动无报错弹窗</td><td>通过</td></tr>
</table>
<p>源代码仓库：本地 Git 仓库 C:\\Users\\33134_zbon5dy\\Desktop\\audio-player，已提交全部源码、素材、测试、文档与界面截图并打标签 v1.0.0（.gitignore 排除 __pycache__、build、build_v1、dist、dist_v1、logs）；远程 Gitee/GitHub 链接待推送后补充。交付物：源代码仓库、可执行文件路径 dist_v1/MelodyDesk/MelodyDesk.exe、本实验报告、音频素材说明与 logs/player.log。</p>

<p style="font-weight:700;font-size:14pt;">八、思考题解答</p>
<p>1. 如果用户在播放过程中再次点击「播放」，可能出现重复播放或多个音频实例，如何用状态机约束？答：在 TRANSITIONS 中显式定义 (PLAYING, PLAY) → PLAYING 的幂等自转换，并在 Controller.play() 入口先检查 machine.state == PLAYING，若成立只记录 WARN「重复播放拦截」并直接 return，不再调用 QMediaPlayer.play()。同时 QMediaPlayer 本身是单实例音频输出资源，load() 前必先 release()，从模型层保证不会叠加两个解码/输出实例；T08 连续快速点击 20 次的验收测试证实状态稳定为 PLAYING、无重复实例。</p>
<p>2. 如果用户在播放过程中删除正在播放的列表项，应如何处理？答：在 Controller.remove_at(row) 中先比对 row 与 playlist.current_index。若删除的是当前曲目：第一步调用 engine.release() 停止播放、清空媒体源并释放设备；第二步按状态机触发 REMOVE_CURRENT 事件，将 PLAYING/PAUSED 转为 STOPPED（若列表已空则复位 IDLE）；第三步把进度条与时间标签归零、刷新列表高亮，状态栏提示「已删除正在播放的曲目，播放已停止」，日志记 WARN「删除当前曲目」。若删除非当前曲目且位于当前索引之前，仅将 current_index 减一，播放不中断。T11 验证通过。</p>
<p>3. 结合本课程主题，若用 AI 辅助编程生成播放器代码，如何验证其事件处理与资源管理的正确性？哪些问题必须人工审查？答：验证分三层：① 静态与单元层，对状态机转换表、非法转换、幂等播放、按钮标志与播放队列增删编写单元测试，确保「事件→状态→按钮」三者一致；② 运行时与日志层，在真实 QtMultimedia 后端执行 T01~T12 清单，检查 logs/player.log 中每次打开/切歌/退出是否成对出现释放记录，并用任务管理器确认关闭后无残留进程、文件句柄可被删除；③ 边界与回归层，注入损坏文件、空列表、快速连击、拖动进度条等异常输入做回归。必须人工审查的问题包括：音频句柄与设备资源的释放时机是否覆盖所有异常路径、跨线程 UI 更新是否安全、状态语义混淆（暂停记录位置 vs 停止位置归零）、版权与素材来源合规性，以及 AI 可能臆造的不存在 API（如把 QMediaPlayer.positionChanged 信号错误连接到 Signal(int) 导致运行期 RuntimeError，本次开发中即由真实运行暴露并修正为 Signal("qlonglong")）。</p>

<p style="font-weight:700;font-size:14pt;">九、实验结果分析与心得</p>
<p>本次实验完整走通了桌面 GUI 应用从 MVC 架构设计、状态机建模、QtMultimedia 播放核心、异常处理与日志、系统测试到 PyInstaller 打包的工程闭环，交付了可运行程序、自制双格式音频、14 张图证与 12/12 通过的验收记录。最大收获是把「状态机驱动界面」落到实处：用 TRANSITIONS 显式列出所有合法事件组合后，按钮启用状态由 button_flags() 统一派生，播放/暂停/停止与进度条的同步问题显著减少，也自然解决了重复播放与删除当前曲目等边界场景。排障过程让我认识到桌面应用与命令行程序的根本差异：事件驱动与异步解码会带来样式委托、信号签名、媒体就绪时序等隐蔽问题——QSS 中一行 QListView::item padding 就让列表文字完全消失，Qt 信号 qlonglong 与 int 不匹配在运行期才报错，损坏文件若不做同步预校验会留下被占用的句柄。这些缺陷通过打印模型数据、最小 QSS 对照、查看日志与单元测试逐一被定位并沉淀为缺陷案例。后续可进一步引入播放历史持久化、均衡器与自动化 UI 回归框架，并在真实未安装开发环境的独立机器上做分发验证。</p>
"""
    for i, path in enumerate(IMAGES, 1):
        uri = img_data_uri(path)
        body = body.replace("{{IMG:%d}}" % i, uri)
    return body


HEART = """本次实验用 Python + PySide6 + QtMultimedia 完成了桌面音频播放器 MelodyDesk，走通了 MVC 分层、状态机建模、GUI 布局、播放核心、异常日志到 PyInstaller 打包的完整闭环。收获最大的是把「状态机驱动界面」落到实践：用 TRANSITIONS 显式定义空闲、播放中、暂停、停止四态的合法转换，再由 button_flags() 派生按钮状态，使播放控制、进度同步、重复播放拦截和删除当前曲目有了统一依据，比散落的 if 判断可靠得多。排障过程让我体会到事件驱动与异步解码的细节：QSS 一行 QListView::item padding 导致列表文字空白，靠打印模型数据与最小样式对照才定位；QMediaPlayer 信号签名不匹配在运行期才暴露；损坏 MP3 不同步预校验会留下被占用的句柄。最终 12 项功能验收与 5 项单元测试全部通过，并复盘缺陷案例、验证打包结果，使我对资源释放与工程化测试有了更具体的认识。"""

if __name__ == "__main__":
    app = QGuiApplication([])
    html = build_report()
    out1 = os.path.join(DESK, "实验三报告_实验报告内容_可复制.html")
    open(out1, "w", encoding="utf-8").write(ent(html))
    heart_html = '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><title>智能软件工程实验三 心得</title></head><body style="font-family:SimSun,宋体,serif;font-size:12pt;max-width:760px;margin:20px auto;"><p style="margin:0;line-height:1.6;">' + ent(HEART) + '</p></body></html>'
    out2 = os.path.join(DESK, "实验三报告_结果分析与心得_可复制.html")
    open(out2, "w", encoding="utf-8").write(heart_html)
    plain = re.sub(r"<[^>]+>", "", html)
    plain = re.sub(r"\n{3,}", "\n\n", plain)
    out3 = os.path.join(DESK, "实验三报告_可复制纯文本版.txt")
    open(out3, "w", encoding="utf-8").write(plain.strip())
    print("OK", len(html), "chars;", len(ent(html)), "bytes html;", len(HEART), "heart chars")
