<div align="center">

<h1><img src="docs/assets/hero.svg" width="100%" alt="FLowstate"></h1>

### 说一句话，FL Studio 里就有一首完整的歌。

真实的音符写进你的钢琴卷帘，用真实的乐器演奏，随你修改。<br>
不需要懂乐理，也不需要会用 FL Studio。免费开源。

[![免费安装](https://img.shields.io/badge/%E5%85%8D%E8%B4%B9%E5%AE%89%E8%A3%85-FF8A1F?style=for-the-badge)](#安装windowsfl-studio-2024-及以上) [![查看对比](https://img.shields.io/badge/%E6%9F%A5%E7%9C%8B%E5%AF%B9%E6%AF%94-343946?style=for-the-badge)](#与其他-mcp-对比)

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md) · **简体中文**

[![Tests](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml/badge.svg)](https://github.com/O3O-2022/FLowstate/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![FL Studio](https://img.shields.io/badge/FL%20Studio-2024%2B-FF7F00)
![MCP](https://img.shields.io/badge/MCP-server-6E56CF)
![License](https://img.shields.io/badge/license-MIT-blue)

[![Discord](https://img.shields.io/badge/Discord-%EC%B0%B8%EC%97%AC%ED%95%98%EA%B8%B0-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/fQasmAYw9D) [![Ko-fi](https://img.shields.io/badge/Ko--fi-%ED%9B%84%EC%9B%90%ED%95%98%EA%B8%B0-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/zip_yogurt)

</div>

<p align="center">
  <img src="docs/assets/demo.gif" width="560" alt="FLowstate 在 FL Studio 中制作一首伤感 lo-fi 歌曲">
</p>

> “帮我做一首伤感的 lo-fi”（演示中用韩语说：“슬픈 로파이 곡 만들어줘”）
>
> → FL 打开一个带鼓、Sub 贝斯、Pad 和钢琴的 chillout 模板，设为 E minor、
> 86 BPM，写出 40 小节的歌曲：前奏–主歌–副歌–主歌–副歌–尾奏。
> （真实录制；旋律从第 13 小节的副歌开始。）

<p align="center">
  <img src="docs/assets/song.svg" alt="FLowstate 写出的歌曲：各段落与各声部的音符">
</p>

## 为什么选择 FLowstate

大多数 FL Studio MCP 给 AI 一套操作工具，音乐则交给 AI 自己写。
FLowstate 有自己的**作曲引擎**。

- **是整首歌，不是一段循环。** 选好风格和情绪，鼓、贝斯、和弦、旋律会按段落写好，
  每次副歌都会回到同一个 hook。
- **是音符，不是音频文件。** 一切都写进钢琴卷帘。改和弦、换合成器、只留喜欢的声部，都可以。
- **先由你决定。** Claude 用简单的选择题提问，并先展示计划。你说“好”之前，什么都不会写入。
- **麻烦的设置自动完成。** 一条命令创建 MIDI 端口、填好 FL 的 MIDI 设置并注册到 Claude。
- **在咖啡馆也放心。** 打开仅耳机模式（在 MCP 配置中设置
  `FLOWSTATE_HEADPHONES_ONLY=1`）后，FLowstate 会拒绝通过扬声器播放。

## 歌曲是怎样做出来的

<p align="center">
  <img src="docs/assets/chat.zh-CN.svg" alt="从提出需求到完成">
</p>

1. **你说：**“帮我做一首歌。”
2. **Claude 反问**（选择题）：风格、情绪、速度、长度，以及使用哪些乐器
   - **风格模板：** FL 自带的风格模板，整套乐器已就绪
   - **只用我的通道：** 只使用工程里现有的声音
   - **自动添加：** 保留工程，只补上缺少的乐器
3. **Claude 展示计划：** 调性、速度、和弦进行、段落、各乐器负责什么
4. **你说“好”**，FLowstate 就把每个声部写进 FL。

## 能做什么

| | |
|---|---|
| 🎼 **一句话一首歌** | 11 种风格（含 Phonk）× 7 种情绪，任意时长、段落结构、每次副歌都会回来的 Hook |
| 💬 **动手前先提问** | 以选择题询问风格、情绪、速度、长度和使用的乐器，先展示计划 |
| 🎹 **直接写进钢琴卷帘** | 有声部进行的和弦、跟随和弦的贝斯、好唱的旋律、鼓组律动 |
| 🎚️ **自动添加乐器** | 缺少贝斯、Pad 或 Lead？自动添加通道、设计音色并分配混音轨 |
| 🎛️ **读取和修改工程** | 通道、混音台（dB 音量、Hz 单位 EQ、路由、效果槽）、按名称查找插件参数、预设、Pattern、标记、速度 |
| 🩺 **混音诊断** | 找出削波、余量不足、过响或过轻的轨道、偏离中央的低音、缺少的低切、相互冲突的 EQ 提升；只修复你同意的项目，也可以原样恢复 |
| 📈 **测量** | 播放时各轨道峰值表、增益分级报告 |
| ↩️ **安全** | 可恢复的混音修复、防止 FL 插件 API 崩溃、公共场所用的仅耳机模式 |
| 🧩 **其他一切** | `fl_api_call` 可调用约 400 个 FL 脚本函数 |

共 56 个工具，Claude 通过附带的技能学会使用方法。只要是 Claude 能理解的语言，
用哪种语言说都可以。

下面每张卡片都是该风格真实的鼓点，并按各自的速度循环：

<p align="center">
  <img src="docs/assets/genres.svg" alt="11 种风格的鼓点与速度，以及 7 种情绪">
</p>

## 混音医生

问一句“我的混音还行吗？”它会找出问题，用通俗的话解释，只修复你同意的部分。
不满意的话，说一声就能恢复原样。

<p align="center">
  <img src="docs/assets/mixdoctor.svg" alt="示例混音在混音医生修复前后的对比">
</p>

<p align="center"><sub>对示例混音运行真实诊断的结果：左侧为修复前的峰值 (dBFS)，右侧为调整推子后的预计值。</sub></p>

## 与其他 MCP 对比

| | **FLowstate** | [karl-andres](https://github.com/karl-andres/fl-studio-mcp) | [rosasynthesiz](https://github.com/rosasynthesiz/flstudio-mcp) | [fLMCP](https://github.com/geezoria/FLStudioMCP) | [PostFader](https://github.com/synopsys0/postfader-fl-studio-mcp) |
|---|---|---|---|---|---|
| 按风格和情绪生成整首歌 | ✅ 一次调用，直接写入钢琴卷帘 | — | AI 自己写音符，导出为 MIDI 文件 | 分声部生成器，或用 AI 写的模式生成工程文件 | 多步骤草稿计划 |
| 在 Windows 上自动填写 FL 的 MIDI 设置 | ✅ | 手动 | 手动 | ✅ | 手动 |
| 阻止扬声器播放 | ✅ 可选 | — | — | — | — |
| 韩语、日语、中文说明 | ✅ | — | — | — | — |
| 混音诊断 | ✅ | — | ✅ | ✅ | ✅ |
| 响度 (LUFS) | — | — | — | ✅ | ✅ |
| macOS | 暂不支持 | ✅ | ✅ | ✅ 大部分工具 | ✅ |
| FL Studio 版本 | 2024+ | 20.7+ | 2025+ | 2024+ | 2026 |

于 2026 年 12 月 10 日根据各项目的 README 和源代码核对；“—”表示没有找到。
如有过时内容，请[提交 issue](https://github.com/O3O-2022/FLowstate/issues)。

**一句话：** 想把灵感变成整首歌，就用 FLowstate。如果现在就需要 macOS 或响度测量，
fLMCP 和 PostFader 也是不错的选择。

## 安装（Windows，FL Studio 2024 及以上）

1. 安装 [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)
   （FLowstate 专用端口 `FLowstate In` 由安装程序创建）。
2. 安装 [uv](https://docs.astral.sh/uv/)。
3. 关闭 FL Studio，然后运行：

```bash
git clone https://github.com/O3O-2022/FLowstate.git
cd FLowstate
uv sync
uv run flowstate-setup --register
```

`flowstate-setup` 会一次完成：创建 MIDI 端口、复制 FL 脚本、设置 FL 的 MIDI、安装 Claude 技能、
在 Claude Code 和 Claude Desktop 中注册 MCP 服务器。之后打开 FL Studio，对 Claude
说话即可。

**每次启动 FL Studio 后第一次：** 在任意钢琴卷帘中运行一次
**Tools › Scripting › FLowstate**。FL 重启后会忘记“上次使用的脚本”，而 FLowstate
用 Ctrl+Alt+Y 重新运行它。

## 试着这样说

- “做一个暗黑风格的 Trap 节拍”
- “G 大调 110 BPM 的欢快流行歌，只用我的通道”
- “加一个 Pad，在上面铺和弦”
- “底鼓太响了，降 3dB，再把 Pad 的低频切掉一些”
- “找到 Lead 合成器的截止频率，让它暗一点”

## 使用你自己的声音

FLowstate 可以为 **工程中已有的任何乐器或采样** 写音乐：你喜欢的贝斯合成器、
采样器里的人声切片、FPC 鼓组、第三方 VST 都可以。把声音拖进通道机架一次，
然后告诉它用哪个通道：

- “把贝斯线写在我的 *Reese Bass* 通道上”
- “用 *Kick*、*Snare* 和 *Hats* 做一个 Boom Bap 律动”
- “做一首 lo-fi，但和弦放在 *Rhodes* 上”

内部使用 `fl_make_song(instruments_mode="existing", roles={"bass": 3, ...})`、
`fl_compose_*(channel=...)`、用于步进音序器采样的 `fl_drum_groove(channels_map=...)`、
用于鼓插件的 `fl_drum_groove(fpc_channel=...)`，以及补充缺失乐器的
`fl_add_instrument(role)`。

## 工作原理

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Claude → FLowstate 服务器 → FL Studio">
</p>

FL Studio 的 Python 沙盒屏蔽了套接字、文件、管道、共享内存和 ctypes，因此
FLowstate 通过专用虚拟 MIDI 端口上的 SysEx 消息与 FL 通信（每次约 1ms，压力测试中每秒 1,400 次以上无错误）。音符由每次
任务重新生成的钢琴卷帘脚本写入。FL 的 API 不能创建通道，所以新乐器是用 FL 自带的
Alt+C 复制工程中已有的合成器，再重新设计音色得到的。

## 常见问题

**需要会 FL Studio 或乐理吗？** 不需要。用自己的话说出想法，其余的 Claude 会问你。

**结果可以修改吗？** 可以。就是普通通道里的普通钢琴卷帘音符。

**能用我自己的插件和采样吗？** 可以，工程里的任何通道都行。
请看[使用你自己的声音](#使用你自己的声音)。

**要花多少钱？** FLowstate 采用 MIT 许可证，免费。你需要有 FL Studio 和 Claude。

**会上传我的工程吗？** FLowstate 在你的电脑上运行，自身不会访问互联网。
通道名称、电平等工具返回的信息会被 Claude 看到。

## 局限（坦白说）

- FL 的脚本 API 无法在播放列表中放置 Pattern，所以整首歌在一个很长的 Pattern
  里（请用 Pattern 模式播放）。
- FL 的 API 不能从零创建通道。添加乐器是复制工程中已有的合成器（3x Osc 会按角色
  设计音色，FLEX 保留预设、只调整包络）。完全没有合成器的工程需要使用风格模板，
  或先拖入一个合成器。
- 钢琴卷帘的音符无法读回，FLowstate 只记得自己写过的音符。
- 写入音符和添加乐器时，FL 会被切到前台约 0.2 秒。
- FL 的风格模板可能包含你的版本没有的插件（例如 Fruity Edition 中的 Harmless、
  Maximus）。它们会以试用版播放，但保存后再次打开时会被锁定。如果介意，请选择
  “只用我的通道”或“自动添加”。
- 暂无音频演示；渲染需要已保存的工程。
- 目前仅支持 Windows。

## 开发

```bash
uv sync --extra dev
uv run pytest               # 65 个测试，无需 FL Studio（模拟的 FL 模块）
uv run python scripts/smoke_mcp.py fl_ping   # 通过 MCP 与运行中的 FL 通信
```

README 中的图片和视频都可以重新生成：`scripts/make_readme_svgs.py` 根据真实的歌曲
计划、鼓点和工具数量绘制 SVG，`scripts/record_demo.py` 在制作歌曲时只录制 FL 窗口，
`scripts/prepare_demo_frames.py` 裁剪并添加字幕，FilmCraft 生成 `demo.gif` /
`demo.mp4`，`scripts/optimize_gif.py` 合并重复帧。

后续计划见 [docs/ROADMAP.md](docs/ROADMAP.md)。

## 许可证

MIT。FL Studio 是 Image-Line 的商标，FLowstate 与 Image-Line 无关。
