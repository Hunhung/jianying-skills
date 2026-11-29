# Changelog
 
## 2026-11-29 · 高清直拍专用版本地修订

- **文字蒙版「一拖就崩」根因定位并修复**：
  - 根因是 `config.width/height`（归一化包围盒）与 `text_config.font_size`、`scale` 三者比例不自洽。
    拖动时剪映按包围盒反算字形几何，算不出来就清空 `text_config.content` → 轮廓为空、
    四个控制点叠成一个点 → 弹「保存草稿失败」+ 蒙版消失。
  - 只有「文字」蒙版需要字形轮廓，矩形/圆形/线性不受影响，所以只有它崩。
  - 锁定安全值：`font_size 27.6` / `scale 98.46416998416076` / `config 0.167473736626131 × 0.041020732907667`，
    比例 `w/fs = 0.006068`、`h/fs = 0.001486`、`scale/fs = 3.5675`。
  - 实测：可随意拖动蒙版、改复合片段内视频大小位置，全程不再报错。
  - 与草稿路径权限、磁盘空间、文件系统、字体文件、字体缓存、GPU/D3D11、杀毒软件**均无关**。
- **复合片段（组合片段）层级修正**：剪映 `tracks` 数组是从下往上排的，
  复合片段轨必须插在主轨**之后**（`index(src)+1`），插前面会被原视频整条盖住，表现为「特效没生效」。
- **画面特效「模糊」资源 ID 修正**：`7399495140399746304`，并补齐 `category_id = "1111"`、
  `sub_type = 0`（数字非字符串）、参数名 `effects_adjust_blur`。旧 ID 本机无缓存且不渲染。
- **蒙版阴影写入位置**：在 `materials.videos[].video_mask_shadow`（不在 segment，也不在 mask material）。
  映射：`alpha = 不透明度/100`、`blur = 模糊度/100`、`distance = 距离/100`、`angle` 直接用、`color = #RRGGBB`。
- **字幕轨置顶**：字幕轨移到 `tracks` 数组末尾（最上层），避免被滤镜/蒙版盖住。
- **剪映代理（Proxy）机制打通**：
  - 代理文件名 = `md5(素材绝对路径, 正斜杠) + "_<宽>_<高>.mp4"`，短边固定 720，同名 `.agency` 元数据。
  - 草稿内容里**没有**代理字段，唯一开关是 `draft_agency_config.json` 的
    `marterials[].use_converter` + 顶层 `use_converter`；为 `null`/`false` 时代理放对了也不会用。
  - 素材必须 `add_media_safe(..., stage=False)` 引用原始路径，复制进草稿会让 hash 对不上。
  - `write_sidecars(..., proxy_sources=[...], proxy_resolution=720)` 自动写开关。
  - 自动登记 `.agency_index/draft_proxy_refs/draft_proxy_refs_<YYYYMMDD>.json`。
- **侧车与字段补齐**：`jy_sidecar.py` / `jy_material_port.py` 补入 `scripts/`；
  剪映保存时会补的字段（`enable_video_mask`、`uniform_scale`、`aspectRatio`、`hdr_settings`、
  `enable_color_*` 系列等）全部显式写死，减少「补字段」这个出错环节。
- **新增 `scripts/jy_proxy.py`**：代理生成与引用登记的现成实现
  （`ensure_proxy` / `register_proxy_refs` / `detect_proxy_dir`）。
  代理目录按「目录新鲜度」探测，不写死盘符；可用 `JY_PROXY_DIR` 覆盖。
- **可移植性修复（换电脑 / 他人使用）**：
  - `core/mocking_ops.py` 里调节资源路径写死 `JianyingPro/5.9.0.11632/...`，
    实测本机是 11.8，该路径从来不存在 → 改为扫各盘 `Program Files/JianyingPro/*/Resources/...`
    自动探测，支持 `JY_JIANYING_RES_ROOT` 覆盖，找不到时 `path` 留空（剪映回落到内置资源）。
  - `utils/formatters.py` Windows 兜底从 `C:\Users\Administrator\...` 改为 `os.path.expanduser("~")`；
    并修掉 `fallback` 只在 Windows 分支定义、macOS 候选为空时会抛 `NameError` 的隐患。
  - `cloud_manager.py` / `examples/robust_auto_export.py` 删掉本机专属路径，改用环境变量拼接。
  - 文档里所有 `C:\Users\<用户名>`、`E:\Program Files\...` 等示例改为 `%LOCALAPPDATA%` / PATH 表述。
- **草稿根目录判定修复**：原来「按候选顺序取第一个存在的」，换过盘的机器会永远命中
  AppData 旧根（本机旧根还剩 105 个历史草稿），且候选列表里根本没有自定义盘。
  改为读剪映全局索引 `root_meta_info.json` 的 `all_draft_store[].draft_root_path` +
  `tm_draft_modified`，按「该根下最新草稿时间」判定当前根，并能发现索引里的自定义根。
  ⚠️ 顶层 `root_path` 字段不可信，它只是索引文件所在位置，不是当前根。
- **隐私清理**：删除个人美颜预设名、本机盘符路径、本机代理目录等痕迹。
- **许可**：原创部分改为 CC BY 4.0（要求署名），并明确禁止直接沿用作者的「HuHu」水印文字，
  详见根目录 `LICENSE-ADDITIONAL.md`。

## v1.7.0 - 2026-09-11
- **Draft Self-containment & Media Missing Fix** (Contributed by @shaozheliu, #23):
  - Fixed JianYing Pro 5.9+ "media missing" error caused by empty `local_material_id` and external transient file cleanup.
  - Generates stable, non-empty `local_material_id` based on filename stem for `VideoMaterial` and `AudioMaterial`.
  - Automatically stages imported assets into the draft's internal directory to ensure self-contained project bundles.
  - Removed dummy cloud music fallbacks (`cloud_music_xxx.mp3`); aborts cleanly on download failure to prevent corrupted drafts.
- **macOS Compatibility & Resilient Media Probing** (Contributed by @twodogegg, #20):
  - Added primary detection for modern macOS JianYing draft root and `.agents` skill installations.
  - Added `ffprobe` fallback probing when `pymediainfo` or `libmediainfo` is unavailable.
  - Added video geometry and codec normalization for odd dimensions or incompatible streams.
  - Added safe platform detection for auto exporter with clear unsupported notices on non-Windows environments.
  - Expanded unit test coverage with 19 test cases.

## v1.6.0 - 2026-04-19
- **Core Enhancements**:
  - **Intelligent TTS (Narrated Subtitles)**: Unified `add_narrated_subtitles` API for one-click script-to-video workflow.
  - **Auto-healing System**: Modernized draft generator to support `draft_info.json` (v5.9+) and automatic repair of corrupted projects.
- **MacOS Compatibility**:
  - Full path resolution for Apple Silicon and Intel Macs.
  - Integrated `avfoundation` for high-performance screen recording on macOS.
- **Ecosystem Tools**:
  - `build_cloud_music_library.py`: Automated scanning of local drafts to index used cloud assets.
  - `web_recorder.py`: Pro-grade recording engine for web-based VFX assets.
- **Bug Fixes & API Polish**:
  - Fixed `pyJianYingDraft` export issues for `Transition`, `Filter`, and `Mask`.
  - Refactored `VfxOpsMixin` to use correct segment-level API calls.
  - Improved error handling for cloud music fallbacks.

## v1.5.0 - 2026-03-04
- Security hardening:
  - sanitized draft project names and blocked path traversal/out-of-root delete.
  - restored TLS verification for SAMI TTS by default.
  - added cloud download URL/header/size guards.
- API/CLI standardization:
  - unified machine-readable `--json` output for key scripts.
  - added strict mode for validator (`--strict`).
  - centralized runtime config (`scripts/utils/config.py`).
- Quality engineering:
  - expanded unit tests for security guards.
  - added repo hygiene and data schema checks.
  - added CI lint/format/test/schema pipeline.
- Repo organization:
  - removed tracked runtime artifacts and cache binaries.
  - added compatibility wrappers and common logger utility.
