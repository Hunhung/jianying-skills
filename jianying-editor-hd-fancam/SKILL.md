---
name: jianying-editor-hd-fancam
description: 「高清直拍」固定栏目专用剪辑流程——把一批直拍/饭拍素材套成统一的成片规格（4K 竖屏 9:16 / 100 Mbps、固定滤镜与调节、竖排字幕与 HuHu 文字蒙版），批量产出风格一致的视频。当用户说「高清直拍」「直拍成片」「做直拍」「批量出直拍」「套直拍模板」，或要按他固定发的那类视频规格出片时使用。通用的旅游混剪、多素材整合、没有固定栏目要求的剪辑请用 jianying-editor。底层沿用 JianYing Editor Skill 的 JyWrapper API 与全部实测规则。
---

# JianYing Editor · 高清直拍专用版

Use this skill when the user wants to produce his fixed-format "高清直拍" videos. For general-purpose editing (travel clips, mixed media, one-off edits), use the sibling skill `jianying-editor` instead.

## 🎬 高清直拍：固定规格 + 完整工作流（2026-11-25 用户口述）

这一节是本 skill 独有的栏目规格与操作流程，**通用版没有**。每次出片都按这里对齐，不要每次重问。

### 成片规格
- 画布：**4K 竖屏 9:16 = 2160×3840**（不是 1080×1920；4K 素材按 `rules/media.md` 的旋转/缩放规则适配，不要靠裁剪）
- 素材：EOS R7 4K60p、`RF 100-400`/`200-800` 长焦直拍
- 导出：**H.264 / 4K60p / VBR 100 Mbps**（原来 80 Mbps 作废）
- 文件名：**`高清直拍_<主题或明星>_<YYYYMMDDHHmm>.mp4`**（时间戳取实际导出那一刻）
- ⚠️ 画布必须在 `JyProject(...)` 显式传宽高，否则会被首个素材覆盖（见下方 CRITICAL 规则 5）

### ⚠️ 这个 skill 在哪一步用（人机分工，先读这条）

**本质**：本 skill 是**剪映草稿生成器**——把"能用代码写进草稿 JSON 的参数化操作"提前搭好，生成草稿文件；**不是**能自动操作剪映全部 UI 的机器人。剪映的 GPU 实时特效、AI 识别、以及 AE 环节，代码一律调不动，必须人工。

图例：【🤖 skill】= 生成草稿自动完成　【👤 人工】= 你在剪映 / AE 里手动做

### ⚠️ 文档提到但代码里不存在的脚本（2026-11-27 核实，照抄会报错）

以下脚本在 SKILL.md / rules / docs 里被引用，但 `scripts/` 目录下**没有对应文件**。看到名字不要直接 import，先 `ls scripts/` 确认。

| 脚本 | 文档声称的作用 | 现状 | 现在该用什么 |
|---|---|---|---|
| `jy_sidecar.py` | 侧车生成 + key_value 登记 | **已补（2026-11-29）** | `from jy_sidecar import write_sidecars`；4K 竖屏传 `resolution=2160`（短边） |
| `jy_material_port.py` | 素材搬运 | **已补（2026-11-29）** | 直接 import 使用（`harvest_style_pool` 等） |
| `jy_proxy.py` | 代理生成 / 引用登记 | **已补（2026-11-29）** | `from jy_proxy import ensure_proxy, register_proxy_refs`；可 CLI 单跑 |
| `asset_search.py` | 素材搜索 | 不存在 | 直接查 `data/*.csv` |
| `auto_exporter.py` | 无头自动导出 | 不存在 | 剪映 11.x 无 UIA 树，只能人工或模拟点击 |
| `api_validator.py` | 接口校验 | 不存在 | 用 `scripts/draft_inspector.py` |
| `beat_detect.py` | 卡点检测 | 不存在 | 未实现 |

**主线缺口**：只剩 `auto_exporter.py`（批量导出的最后一步）——剪映 11.x 无 UIA 树，批量导出暂时只能人工或模拟点击；单条出片不受影响。`jy_sidecar.py` / `jy_proxy.py` 已于 2026-11-29 补入本版 `scripts/`，滤镜不渲染、代理不生效的根因均已可修。

**第一段 · 剪映粗剪（产出给 AE 的中间片）**
1. 【🤖】导入 R7 4K60p 素材，画布设 9:16
2. 【👤】识别歌词（剪映 AI 实时字幕，skill 调不动）
3. 【👤】选出需要的片段（创意判断）
4. 【👤】开美颜美体，选**使用者自己保存的预设**（实时特效，skill 调不动；不同人预设名不同，别照抄）
5. 【👤 或 🤖】导出该片段、**隐藏字幕** ← 给 AE 的中间片；用户通常自己导

**第二段 · AE（skill 完全不介入）**
6. 【👤】AE 里用**变形稳定器（Warp Stabilizer）**渲染导出，得到稳定中间片
   - **交接方式**：AE 稳定片 mp4 与歌词 SRT 放同一个文件夹，只给这一个文件夹路径（详见下方专节）
   - skill 不做稳定器、不控制 AE，也不假装能做

**第三段 · 剪映精修（🤖 主战场）**
7. 【🤖】把 AE 稳定片导入草稿
8. 【👤】防抖「裁切最少」——**已定稿（2026-11-27 用户确认，以此为准）**：稳定主要靠第二段的 AE 变形稳定器（Warp Stabilizer）；剪映这一步只开防抖「**裁切最少**」做轻量收尾。剪映防抖是实时处理，草稿层写不进去，必须人工。原 `stable_level = 3` 作废，不要再写。
9. 【🤖】滤镜：**高清增强 80**
10. 【👤】调节：锐化 **50** 由 skill 写死，其余参数用户自己调
11. 【👤】关键帧微调画面大小与位置（细微调整，用户手动）
12. 字幕（⚠️ 有前置依赖，见下方专节）：
    - 【👤/🤖】**先要有歌词内容**——skill 不会识别歌词，必须在剪映用【歌词识别】拿到文本，导出 SRT 交给 skill `import_srt`
    - 【🤖】套样式：放**左上、留安全边距（不贴边）**；动画「渐显」入场 +「渐隐」出场；**阴影** 黑色 / 不透明度 40 / 模糊度 4 / 距离 2 / 角度 -45
    - 【🤖】**竖排**：**2026-11-29 实测可自动**——`TextStyle(vertical=True)` 落成素材字段 `typesetting: 1`，不需要人工改（此前「底层无竖排参数」的结论作废，那是没翻 `TextStyle.__init__`）
13. 【👤 + 🤖】音频：声音分离（剪映 AI）人工做；音量 人声 **+3.0** / 背景音乐 **-1.0** 由 skill 写
14. 【🤖】复制视频轨，紧贴原轨上方 → 创建复合片段 → 特效【模糊 20】
15. 【🤖】文字蒙版：文字 **HuHu**（⚠️ 作者水印，给别人做必须先换成对方的文字，见下方专节），字体 **ZY INNOCENT**，不加粗 / 无下划线 / 斜体，字号 **27.6**，位置 **x 0 / y -0.66**（归一化坐标，非像素）；蒙版阴影 不透明度 **40** / 模糊度 **3** / 距离 **1** / 角度 **-45**（⚠️ 与第 12 步字幕阴影是两套不同参数，别混）
16. 【👤】导出：**4K60p / VBR 100 Mbps**，用户自己导

### ⚠️ 字幕的前置依赖：歌词识别必须在 skill 之前

skill **不会识别歌词**（全项目无 ASR/歌词识别能力），它只能拿现成字幕文本套样式。所以字幕这一步的正确顺序是：

1. 【👤】在剪映第一段用【歌词识别】拿到歌词 → 导出 SRT 文件
2. 【🤖】skill 用 `project.script.import_srt(path, track_name="Subtitles")` 把 SRT 导进草稿 → 再加渐显/渐隐动画、阴影、位置
   - ⚠️ **2026-11-27 修正**：`import_srt` 只定义在 `pyJianYingDraft.ScriptFile` 上，`JyProject` 和四个 Mixin 都没有转发。写成 `project.import_srt(...)` 会抛 `AttributeError`，必须走 `project.script.import_srt(...)`
3. 【🤖】竖排：`TextStyle(vertical=True)` 自动写（2026-11-29 实测 `typesetting=1` 生效，不用人工改）
   - 动画：`anim_in="渐显"` / `anim_out="渐隐"` 会落到 `materials.material_animations`（sticker_animation），segment 的 `animations` 字段是 null 属正常
   - 阴影：`TextShadow(alpha=0.4, color=(0,0,0), diffuse=4, distance=2, angle=-45)`；底层会把 `diffuse` 除以 600 再写，属剪映映射，不要自己除

⚠️ 时间轴对齐：第一段识别的歌词时间戳基于**原始片段**，AE 稳定后视频时长通常不变，SRT 可直接用；若 AE 改了时长需重新对齐。

**交接目录约定（用户只需给一个路径）**：
- AE 导出的稳定片 `.mp4` 和剪映导出的歌词 `.srt` 放同一个文件夹
- 推荐同名，例如 `huhu_stable.mp4` + `huhu_stable.srt`（靠扩展名区分即可）
- 只需告诉我这个文件夹路径，我自动识别这两个文件，不用分别给路径
- 默认交接目录：`%USERPROFILE%\WorkBuddy\spaces\<会话目录>\handoff`

**一句话总结用法**：你做完粗剪（含歌词识别导出 SRT）和 AE，把「稳定片 mp4 + 歌词 SRT」放进同一个文件夹，只把文件夹路径丢给 skill → skill 生成搭好滤镜/调节/字幕样式/模糊/HuHu 蒙版的草稿 → 你在剪映打开草稿，开防抖「裁切最少」、补竖排字幕、做声音分离和动态调参 → 自己导出。无片头片尾、无额外 BGM、无卡点，原汁原味一段视频。

### ⚠️ SVIP 依赖（用户已开通剪映 SVIP）

歌词识别、字幕导出、美颜美体预设（需自己保存）、声音分离、高清增强滤镜、ZY INNOCENT 字体等在剪映里可能需要会员权限；若会员过期这些人工步骤会失效，skill 无法绕过，遇到权限提示以剪映实际界面为准。

### 固定参数速查（实测 ID，直接用，不要猜）
- 滤镜「高清增强」：`resource_id = 7426668776491453707`，80% → `value = 0.8`
- 调节（锐化等）：挂在 `type="mixed"` 轨，10 参数共用 `resource_id = 7416258989467374091`
- 顺序陷阱：`materials.effects` 是共享键，**先写调节、后写滤镜**，否则滤镜轨空
- 字幕字体「阳煦体」`font_resource_id = 7290457267030200869`：主字幕改竖排 + 阴影，此 ID 仅作备用；蒙版文字用 ZY INNOCENT
- 「模糊」画面特效：`resource_id = 7399495140399746304`，path 走 `Cache/effect/7399495140399746304/abb0b0e8472b73a42e796086c708d216`，
  `category_id = "1111"`、`category_name = "画面特效"`、`sub_type = 0`（数字不是字符串）、参数名 `effects_adjust_blur`
- HuHu 文字蒙版：资源 `7434089085267874314`、字体 ZY Innocent `7256754220588601913`
- 蒙版阴影资源 `7563934338723712295`，参数映射见 CRITICAL 0d
- 代理目录以剪映设置为准（剪映 → 设置里可查），代理短边 720，开关在 `draft_agency_config.json` —— 见下方「剪映代理机制」
- 字幕轨必须在 `tracks` 数组**末尾**（最上层）—— 见下方「轨道层级」

### 🎯 HuHu 文字蒙版已验证安全值（2026-11-29 v5 实测可随意拖动不报错）
```python
font_size = 27.6
scale     = 98.46416998416076        # = font_size × 3.5675
config.width  = 0.167473736626131    # w / font_size = 0.006068
config.height = 0.041020732907667    # h / font_size = 0.001486
config.centerX = 0.0
config.centerY = -0.66
config.aspectRatio = 1
```
**改蒙版大小必须 font_size / scale / config.width / config.height 同倍缩放**，
只改 config 会触发 CRITICAL 0c 的崩溃。默认用户要「大一点」时，先按整组 ×N 处理。

**🚨 蒙版文字内容不是「HuHu」** —— `HuHu` 是**作者本人的水印**，
代码里只作为版式占位。给其他使用者生成草稿时：
- **必须先问一句「水印上写什么字」**，把 `text_config.content` 换成使用者自己的名字/账号/栏目名；
- 使用者说不要水印就整层删掉（同时删 `common_mask` 项、段的 `extra_material_refs` 引用、
  `enable_video_mask` / `enable_mask_shadow`）；
- **绝不**直接把 `HuHu` 交付给别人用。样式参数（字体/字号/位置/阴影）可以照用。
详见仓库 `LICENSE-ADDITIONAL.md`。

用户说「再调整直拍规格」时，只改本节，不要动下面的 CRITICAL 实测规则。

### 📺 轨道层级：字幕必须在最上层（2026-11-29 用户明确要求）

`draft["tracks"]` **数组是从下往上排的**（index 0 = 最底层，末尾 = 最上层）。
字幕轨要压在所有东西上面，就必须放到数组**末尾**：

```python
_texts = [t for t in data["tracks"] if t.get("type") == "text"]
data["tracks"] = [t for t in data["tracks"] if t.get("type") != "text"] + _texts
```

目标顺序（下→上）：`video(主轨) → video(复合片段) → filter → mixed → text`
同理，复合片段轨要压在主轨上面 → 插在主轨**后面**（`index(src_track) + 1`），
插前面会被原视频整条盖住（v3 的 bug）。

### 🎞 剪映代理（Proxy）机制 —— 让 4K 草稿拖动不卡（2026-11-29 逆向完成）

**为什么必须做**：4K 竖屏原片直接进时间线，用户自己拖位置/调蒙版会卡到没法干活。

**① 命名规则（唯一入口）**
```
文件名 = md5(素材绝对路径, 正斜杠, UTF-8) + "_<宽>_<高>.mp4"
短边固定 720（竖屏 720×1280，横屏 1280×720）
同目录同名 .agency 是元数据 JSON
```
代理目录由用户在剪映里设置（剪映 → 设置里可查，默认在用户目录下）。

**② 草稿内容里没有任何代理字段**
`draft_content.json` / `draft_meta_info.json` 全部搜不到 agency/proxy/converter。
唯一开关是 **`draft_agency_config.json`**：
```json
{
  "is_auto_agency_enabled": false,
  "is_auto_agency_popup": false,
  "is_single_agency_mode": false,
  "marterials": [
    {"cancel_in_global_mode": false, "is_manual_disable": false,
     "source_path": "E:/.../素材.mov", "use_converter": true}
  ],
  "use_converter": true,
  "video_resolution": 720
}
```
- `marterials: null` 或 `use_converter: false` → **代理文件放对了也不会用**
- `source_path` 用正斜杠；`video_resolution` = 代理短边
- 现成写法：`write_sidecars(..., proxy_sources=[media], proxy_resolution=720)`
  （`jy_sidecar.py` 已支持，别自己手拼 JSON）

**③ 素材必须引用原始路径，不能 stage 进草稿**
`pyJianYingDraft` 的 `_stage_local_asset` 会把素材复制进草稿 `materials/`，
`path` 变了 → md5 对不上 → 代理必然失效。所以导入要 `stage=False`：
```python
p.add_media_safe(media, start_time="0s", normalize=False, stage=False)
```
代价：原片被移动/删除后草稿失效（用户自己挪素材前要提醒）。

**④ 斜杠方向歧义 —— 两套 hash 各放一份**
草稿里存的是反斜杠原样，剪映内部按正斜杠规范化算 hash，两边都可能是它要的：
```python
md5(src.replace("\\", "/"))  # 本机实测命中这个
md5(src)                     # 兜底副本，复制过去即可，不要重新转码
```

**⑤ `.agency` 元数据**
```json
{"data": {"converter_height": 1280, "converter_width": 720,
          "source_path": "E:/.../素材.mov", "target_path": "<hash>_720_1280.mp4"},
 "source_modifyTime": <epoch秒>, "source_size": <字节>,
 "target_modifyTime": <epoch秒>, "target_size": <字节>,
 "verify": "<32位hex>"}
```
`verify` 的真实算法**未破解**（试过 mp4 全文/首尾分块 md5、字段各种拼接，全不命中），
写一个自洽的 32 位 hex 即可，实测不影响命中。

**⑥ 引用登记（可选但建议）**
`<代理目录>/.agency_index/draft_proxy_refs/draft_proxy_refs_<YYYYMMDD>.json`
格式 `{"k": ["<hash>_720_1280.mp4", "<hash>_720_1280.agency", ...], "v": 2}`，
按天一个文件，是清理代理时的引用计数。不登记也能命中，登记了不会被当孤儿清掉。

**⑦ 依赖**：`ffmpeg` / `ffprobe` 需在系统 PATH 中。
21s / 1080p 素材转 720 短边约 3.3s / 4MB，`-crf 26 -preset veryfast`。

**⑧ 现成实现 —— 直接用，别自己重写**：`scripts/jy_proxy.py`

```python
from jy_proxy import ensure_proxy, register_proxy_refs, detect_proxy_dir

proxy = ensure_proxy(media_path)        # 自动探测代理目录；已存在则跳过转码
register_proxy_refs(media_path)         # 登记引用，避免被当孤儿清理
# 写开关（和上面的代理配套，缺一不可）
write_sidecars(draft_dir, data, proxy_sources=[media_path], proxy_resolution=720)
```

代理目录探测顺序：`JY_PROXY_DIR` 环境变量 → 候选目录里**最新有活动**的那个
（剪映默认位置 `%LOCALAPPDATA%\JianyingPro\User Data\Cache\agencycache` + 各盘 `jianying 代理`）。
⚠️ 不能按"谁先存在"选：剪映默认目录往往还留着很久以前的空壳，真正在用的那个才有新文件。
命令行也可单独跑：`python scripts/jy_proxy.py <素材路径>`。

---

Use this skill when the user wants to automate video editing, generate drafts, or manipulate media assets in JianYing Pro.

Agent execution playbook: [docs/agent-playbook.md](docs/agent-playbook.md)
Minimal command SOP: [docs/minimal-command-sop.md](docs/minimal-command-sop.md)
Natural language usage guide: [usage.md](usage.md)
Draft inspector CLI:
`python <SKILL_ROOT>/scripts/draft_inspector.py list --limit 20`
`python <SKILL_ROOT>/scripts/draft_inspector.py summary --name "DraftName"`
`python <SKILL_ROOT>/scripts/draft_inspector.py show --name "DraftName" --kind content --json`
For generic editing requests, always follow the "Quick Edit Runtime Template" and "Acceptance Checklist" in that playbook.

## 🚨 重要开发原则 (CRITICAL DEVELOPER RULES)

0.  **🚨🚨 先读这条：剪映 11.x 加密草稿，被剪映打开过的草稿不能用脚本读写**
    - `draft_content.json` 是**真加密**（base64 文本，解出后熵 7.998、无 ECB 重复块），
      `draft_meta_info.json` / `draft.extra` / `deepagent/deepagent.db` 同样加密。
      **判别方法：读首字节，只有 `b'{'` 才是明文 JSON**，不要用 `json.load` 盲试。
    - **已实测证实**：把滤镜/调节写进明文 `draft_info.json`（根 + `Timelines/<uuid>/` 双份）后，
      剪映加载该草稿仍显示为空 → **存在加密 `draft_content.json` 时明文文件被忽略**。
    - **结论**：只有「本 skill 新建、剪映尚未打开」的草稿可写；剪映打开过一次后即失去写入能力。
      剪映首次打开会把明文升级进加密文件（**升级一次性、内容保留**，旋转等参数会完整存活）。
    - **不要在 11.x 上做 UI 自动化**：主窗口类名 `HomePage_QMLTYPE_199`（QML），
      `uiautomation` 枚举后代元素全为空，界面没有 UIA 树。
    - 细节与排查顺序见 `rules/draft_storage.md`。

0b. **🚨 新建草稿必须写全「侧车文件」，否则滤镜/字体不渲染**
    - pyJianYingDraft 只产出 `draft_info.json` + 空的 `key_value.json {}`，
      但剪映加载时还要读 `key_value.json` **素材注册表**：
      资源级（键 = `resource_id`）+ 片段级（键 = `segment_id`）两条都要有，
      否则判定「资源未就绪」，**滤镜轨直接显示为空**。
      → **这就是「滤镜是空的」的根因**，不是素材缺字段。
    - 还要写：`draft_settings`（`[General]`，`real_edit_keys` 不能为 0）、
      `attachment_pc_common.json`（`recognize_tasks`，歌词识别入口）、
      `attachment_editing.json`、`draft_agency_config.json`、`timeline_layout.json`。
    - 工具实现：用户项目 `scripts/jy_sidecar.py`。

0c. **素材字段要补 + 必须校验零悬空**
    - pyJianYingDraft 写出的视频素材缺 `stable`（**防抖在这里**）、`matting`、
      `video_mask_shadow`、`video_mask_stroke`、`extra_type_option`。
    - **防抖【推荐】= 视频素材的 `stable.stable_level: 3`**（实测真实草稿值，不是 0/1/2）。
    - **悬空引用**：文字段的 `extra_material_refs` 指向的 animation 素材没进 `materials`，
      100% 悬空 → 补一个 `{"id": <ref>, "type": "sticker_animation", "animations": []}` 空壳。
    - **`materials.effects` 被调节参数和滤镜素材共用** → 后写覆盖先写。
      顺序必须是**先调节、后滤镜**，否则 `material_id` 悬空、滤镜轨空。
    - 工具实现：用户项目 `scripts/jy_material_port.py`。

0d. **🚨🚨 文字蒙版：包围盒 / 字号 / scale 三者必须同倍，否则剪映一拖就崩**
    - **症状**：拖动「蒙版 → 文字」的控制点 → 弹「保存草稿失败」→ 蒙版消失；
      草稿里 `common_mask[].text_config.content` 被**清空成 `""`**，字形轮廓为空、
      四个控制点叠成一个点；一旦触发，该草稿再切任何蒙版都持续报错（状态已污染）。
    - **根因**：`config.width/height`（归一化包围盒）与 `text_config.font_size`、`scale`
      比例不自洽。剪映拖动时按包围盒反算字形几何，算不出来就把 content 清掉。
      **只有「文字」蒙版会中招** —— 矩形/圆形/线性不需要字形轮廓，永远正常。
      这跟权限、磁盘空间、文件系统、字体文件、字体缓存、GPU/D3D11、杀毒软件**全无关**
      （用户 2026-11-20 排查一整天全部排除，2026-11-29 确认是参数比例问题）。
    - **已验证安全值**见上文「HuHu 文字蒙版已验证安全值」。判定式：
      `config.w/font_size ≈ 0.006068`、`config.h/font_size ≈ 0.001486`、`scale/font_size ≈ 3.5675`。
      三者任一偏离就是隐患。
    - **改尺寸的唯一正确姿势**：font_size、scale、config.width、config.height **同时乘 N**。
      只放大 config（"框大一点、字不变"）**必崩** —— 这是 2026-11-29 踩过的坑。
    - `config` 必须带 `aspectRatio: 1`、`expansion`、`feather`、`roundCorner`、`rotation`、`invert`。
    - `text_config` 必须带 `bold_width`、`align_type`、`char_spacing`、`line_gap`、`has_underline`
      （不加粗 → `bold_width: 0`；无下划线 → `has_underline: false`）。
    - 挂蒙版的段必须 `enable_video_mask: true` + `enable_mask_shadow: true`。
    - **救援已污染的草稿**：`draft_content.json`（加密）里 content 已空 → 删掉
      `draft_content.json`、`template-2.tmp`、`template.json`、`Timelines/*/draft_content.json`，
      剪映会回退读明文 `draft_info.json`。会丢掉打开后所有未落盘的修改。

0e. **复合片段（组合片段）结构：内嵌子时间线 + 段引用 draft id**
    - `materials.drafts[]` 每一项 = `{id, type:"combination", combination_type:"none",
      draft_file_path:"subdraft/draft_content.json", draft_config_path:"subdraft/sub_draft_config.json",
      draft_cover_path:"subdraft/draft_cover.jpg", combination_id, draft:{完整子时间线}}`。
      子时间线**完全内嵌**在 `draft` 字段，磁盘上**不需要** `subdraft/` 目录。
    - 子时间线自带 `canvas_config` / `duration` / `fps` / `tracks` / `materials`，结构与主草稿一致。
    - 主时间线引用：`segment.extra_material_refs[0] = drafts[].id`，
      该段 `material_id` 指向 `materials.videos` 里一条 `extra_type_option: 2`、
      `material_name: "复合片段N"`、`width/height` 与子画布一致、`has_audio: false` 的素材。
    - **🚨 层级：剪映 `tracks` 数组是「从下往上」排的**（实证：video → effect → text → filter
      的 `render_index` 递增）。复合片段轨必须插在主轨**之后**（`index(src)+1`），
      `render_index` 主轨 0 / 上层 1。插到主轨前面 = 插到下面 = 被原视频整条盖住，看起来"特效没生效"。
    - 子时间线内视频段 `volume: 0`、素材 `has_audio: false`，避免上层重复出声。
    - 子时间线内的画面特效：`video_effects[]` + `effect` 轨，段 `track_attribute: 2`、
      `render_index: 11000`。资源 ID 见「固定参数速查」。
    - **字幕轨同理**：要压在最上面就放到 `tracks` 数组末尾。目标顺序（下→上）：
      `video(主轨) → video(复合片段) → filter → mixed → text`。

0f. **剪映代理（Proxy）：草稿内容里没字段，开关只在 `draft_agency_config.json`**
    - 文件名 = `md5(素材绝对路径, 正斜杠) + "_<宽>_<高>.mp4"`，短边 720，同名 `.agency` 元数据。
    - `marterials[].use_converter = true` + 顶层 `use_converter = true` 才会用；为 `null`/`false`
      时代理文件放对了也白放（v7 就栽在这）。
    - 素材必须 `add_media_safe(..., stage=False)` 引用原始路径，否则 md5 对不上。
    - 完整细节（含 `.agency` 格式、斜杠歧义、引用登记、`verify` 未破解）见上方
      「🎞 剪映代理（Proxy）机制」小节。现成写法：`write_sidecars(..., proxy_sources=[media])`。

1.  **脚本位置**：**禁止在 Skill 内部目录创建剪辑脚本**。所有的剪辑逻辑实现代码（`.py` 脚本）必须存放在用户当前项目的**根目录**（或子目录，如 `scripts/`），以保持 Skill 库的纯净和可移植性。
2.  **版本与架构**：
    - **双平台适配**：已全面支持 MacOS (路径探测/录屏) 与 Windows。
    - **Auto-healing**：支持 v5.9+ (`draft_info.json`)。若草稿损坏或版本冲突，使用 `overwrite=True` 初始化 `JyProject` 可触发自动修复。
3.  **配乐**：高清直拍固定栏目**无 BGM、无卡点、无片头片尾**，原汁原味一段视频。云端音乐库已从本专用版移除，不要再检索或推荐 BGM。音频只做：复制一份 → 声音分离 → 人声 +3.0 / 背景音乐 -1.0（分离动作在剪映人工做）。
4.  **🚨 数据安全：`overwrite` 默认值为 True，会永久删除同名草稿**
    - `JyProject(project_name, ...)` 的 `overwrite` 参数**默认为 `True`**。
    - 当传入的 `project_name` 与剪映里一个**已存在的正常草稿**同名时，默认行为不是“打开它”，而是 `shutil.rmtree()` 删除整个草稿文件夹后新建一个空草稿。删除不经回收站，**不可恢复**。
    - **规则**：
      - 要**修改/续编**已有草稿 → 必须显式传 `overwrite=False`（此时才会 `load_template` 打开原草稿）。
      - 要**新建**草稿 → 使用一个确认不存在的新名字，或显式 `overwrite=False`。
      - **绝不**在未确认目标名字是否已被占用的情况下依赖默认值。
    - 动手前先列出草稿确认命名：
      `python <SKILL_ROOT>/scripts/draft_inspector.py list --limit 50`
    - 处理用户已有的真实草稿前，先手工备份草稿文件夹（复制一份到别处）再操作。
5.  **素材导入的两个副作用（大文件必读）**
    - **`add_media_safe()` 会把素材复制进草稿目录**（`_stage_local_asset` → `<draft>/materials/`）。
      对一个 4GB 的素材，这意味着额外 4GB 磁盘占用 + 一次完整复制。素材已在稳定位置（非临时目录）时，
      可以直接用底层 API 建片段，让草稿引用原路径，避免复制：
      ```python
      from jy_wrapper import JyProject
      import pyJianYingDraft as draft          # 必须在 import jy_wrapper 之后
      from pyJianYingDraft import trange
      project = JyProject("新名字", width=2160, height=3840, overwrite=False)
      mat = draft.VideoMaterial(路径, crop_settings=draft.CropSettings(...))
      project._ensure_track(draft.TrackType.video, "VideoTrack")
      project.script.add_segment(
          draft.VideoSegment(mat, trange(0, mat.duration), source_timerange=trange(0, mat.duration)),
          "VideoTrack")
      project.save()
      ```
    - **画布会被首个视频素材覆盖**：`_add_video_safe` 中有
      `if not self._explicit_res: self.script.width, self.script.height = mat.width, mat.height`。
      而 `_explicit_res = (width != 1920 or height != 1080)`。
      **想得到竖屏/非 1080p 画布，必须在 `JyProject(...)` 显式传入宽高**，否则 1920x1080 会被素材比例顶掉。
    - **`add_media_safe` 依赖系统 `ffprobe`**（用于 `media_normalizer`），需在 PATH 中（ffmpeg 9.x essentials 自带）。
      代码本身也做了安全跳过：探测失败返回 `{}`
      而不是抛异常，所以就算 PATH 里没有也不会崩。
      注意 `media_normalizer` 的归一化输出是 **1920x1080@30**，对 4K60 素材属破坏性降质，不要误触发。
      **HEVC / 非 yuv420p 素材一定会触发转码**（R7 开 C-Log3 变 H.265 就会中招，竖屏会被压成横屏带黑边）。
      → 高清直拍一律传 `add_media_safe(..., normalize=False)`（2026-11-29 已加此开关，实测生效）。
    - **裁剪与 scale 的关系未经验证**：`crop` 是 0~1 归一化、以素材左上角为原点的四角坐标。
      它是否会让 contain 盒子随裁剪比例变化，**本机无样本可查**（758 个真实片段中 0 个带裁剪）。
      因此**不要假定"裁成 9:16 就会自动满屏，无需设 scale"**——若该假定不成立，
      裁剪区会被当成一张遮罩画在原有 contain 盒子里，画面只剩中间一条细窄区域。
      需要精确满屏时，改用下面第 6 条的旋转方案（已实测确定）。
6.  **🚨 画面适配：`clip.scale` 的基准是 contain，不是素材像素**
    - `segment.clip.scale = 1.0` 表示**素材等比缩放到"能放进画布的最大尺寸"**（contain），
      **不是**按素材原始像素 1:1 渲染。素材 `(sw,sh)` 进画布 `(cw,ch)` 时，
      `scale=1.0` 的渲染尺寸 = `(sw·k, sh·k)`，其中 `k = min(cw/sw, ch/sh)`。
    - 验证依据（本机真实草稿，9 例支持 contain、0 例支持"原始像素"）：
      `画布1080x1920 / 素材720x1280 / scale=1.0`（素材与画布同比例→本来就应满屏）；
      若按"原始像素"解释则应为 1.5，与实际不符。同类还有 `3544x4724 / 3072x4096`、`1080x1920 / 2160x3840`。
    - **横屏素材转竖屏：旋转，不要裁剪。** `rotation` 单位是角度、正值顺时针、可负。
      16:9 素材旋转 −90° 后在 9:16 画布上可做到**零裁剪、零黑边、1:1 像素**：
      ```python
      import math
      def fit_after_rotation(cw, ch, sw, sh, deg):
          rad = math.radians(deg)
          c, s = abs(math.cos(rad)), abs(math.sin(rad))
          k = min(cw / sw, ch / sh)          # contain 基准
          bw = sw * k * c + sh * k * s       # 旋转后包围盒宽
          bh = sw * k * s + sh * k * c       # 旋转后包围盒高
          return max(cw / bw, ch / bh)       # 铺满所需 scale
      ```
      常用结果：`3840x2160` 素材 + `2160x3840` 画布 + `rotation=-90` → `scale = 16/9 ≈ 1.777778`；
      `3840x2160` + `3840x6826` + `-90` → `≈1.7778`（与剪映自身在这些草稿里写出的 `1.78` 一致）。
      写入方式（走底层 API，不触发 `add_media_safe` 的复制与 ffprobe）：
      ```python
      mat.crop_settings = draft.CropSettings()               # 全画幅，不裁剪
      seg = draft.VideoSegment(
          mat, trange(0, dur), source_timerange=trange(0, dur),
          clip_settings=draft.ClipSettings(rotation=-90.0, scale_x=sc, scale_y=sc))
      ```
    - **`segment.uniform_scale` 只是"等比缩放"开关，不是缩放值。**
      真草稿里它恒为 `{"on": true, "value": 1}`，而 `clip.scale` 可以是 2.19 等任意值。
      改缩放改 `clip.scale`，别改 `uniform_scale`。
    - **只调参数就别重建草稿**：`JyProject(name, overwrite=True)` 会 `rmtree` 整个草稿目录。
      仅改 clip 参数时，直接就地改 `<draft>/draft_info.json` 的三处字段更安全。改前务必：
      ① 复制一份 `.bak`；② 确认草稿目录**无 `.locked`**（剪映正打开时会覆盖你的写入）；
      ③ 写回后用 JSON 全量 diff 确认只有预期字段变化。

7.  **🚨 手机竖拍素材（带 rotation 元数据）：归一化，不要再转 -90°**
    - 编码 3840x2160 + `rotation=90` 的手机竖拍 MOV，剪映导入时**自动归一化**（用户亲建
      草稿明文 template.json 实测）：素材 width/height 写**显示尺寸**、片段 `rotation=0/scale=1`。
      脚本做法：`VideoMaterial` 后覆写 `mat.width/height` 为显示尺寸（导出后按 path 兜底再补一遍），
      片段用默认 `ClipSettings(scale_x=1, scale_y=1, rotation=0)`，画布取显示比例即可满屏。
      规则 6 的「rotation=-90 + scale=16/9」只适用于**无元数据的纯横屏文件**。
    - **视频原声跟随视频片段**（`has_audio=1` + 片段 volume），不需要单独的 audio 素材。
    - **草稿根目录可被用户改到任意盘**（以剪映设置为准）：
      读 AppData 根的 `root_meta_info.json` → `all_draft_store`，按 `tm_draft_create` 最新的
      `draft_fold_path` 判定当前根，`JyProject(..., drafts_root=...)` 指定。
    - 悬空引用检查必须遍历 **materials 全部键**（videos/audios/effects/texts/placeholders/
      **speeds**/…）：11 个视频+1 个音频会产生 12 个 speed 素材 ref，漏扫 `speeds` 会误报悬空。
    - 详情：`rules/media.md`（旋转/原声/根目录/BGM/卡点）、`rules/draft_storage.md`（template.json 样本池）。

## 规则指南（高清直拍专用版，已精简）

本专用版只保留高清直拍需要的规则与工具，通用版功能（录屏、影视解说、TTS、云端素材、花字、自动导出）已全部移除，需要时用通用版 jianying-editor。

- rules/setup.md — 初始化路径（指向本专用版）
- rules/core.md — 草稿创建与保存
- rules/media.md — 素材导入 / 旋转适配 9:16
- rules/text.md — 字幕：SRT 导入 + 渐显渐隐 + 阴影
- rules/keyframes.md — 关键帧微调画面大小位置
- rules/effects.md — 滤镜 / 调节 / 模糊特效
- rules/draft_storage.md — 草稿结构与侧车文件
- rules/cli.md — CLI 约定

## 保留的脚本

- scripts/jy_wrapper.py — 核心封装（JyProject）
- scripts/jy_sidecar.py — 侧车生成 + key_value 登记（**滤镜能否渲染靠它**）
- scripts/jy_material_port.py — 素材搬运 / 样式池采集
- scripts/jy_proxy.py — 代理生成 / 引用登记 / 代理目录自动探测（CLI 可单跑）
- scripts/draft_inspector.py — 草稿检查
- scripts/core/、scripts/utils/、scripts/vendor/ — 底层依赖

## 已移除（请用通用版 jianying-editor）

录屏 / 智能变焦 / 网页动效 / 影视解说 / TTS 配音 / 云端音乐素材库 / 花字 / 自动导出 / 全部 examples / prompts。
注意：core/text_ops.py 的 add_narrated_subtitles、core/vfx_ops.py 的网页录制入口仍留有 import，但依赖脚本已删，调用会报 ImportError——本专用版不要用这两个功能。

## 字幕前置依赖（再强调）

本 skill 无歌词识别能力。字幕内容必须先由你在剪映【歌词识别】导出 SRT，再用 import_srt 导入套样式。详见上方专节。
