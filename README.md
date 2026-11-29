# jianying-skills

剪映自动化 Skill，基于 `luoluoluo22/jianying-editor-skill` v1.7.0（MIT）的本地修改版。

> ## ⚠️ 使用条款（作者要求，请务必遵守）
>
> **1. 严禁直接使用作者的水印。** 高清直拍版默认生成的「HuHu」文字蒙版是作者本人的个人标识，
> 任何人都**不得**直接沿用该文字。请改成你自己的名字 / 账号 / 栏目名，或删掉这一层蒙版。
> 样式参数（字体、字号、位置、阴影）可以照用，**只有文字内容必须换成你自己的**。
>
> **2. 使用了这套工具，请在发布视频时注明。** 例如在视频简介、置顶评论或片尾写一句
> 「剪辑流程参考 jianying-editor-hd-fancam（github.com/Hunhung/jianying-skills）」。
>
> 本仓库原创部分采用 **CC BY 4.0** 许可（要求署名），完整条款见
> [LICENSE-ADDITIONAL.md](LICENSE-ADDITIONAL.md)；上游代码仍为 MIT，见 [NOTICE.md](NOTICE.md)。

当前仓库内容：

| 目录 | 状态 | 说明 |
|---|---|---|
| `jianying-editor` | 已上传 | 通用版：旅游素材混剪、一次性剪辑、多素材整合 |
| `jianying-editor-hd-fancam` | 已上传 | 高清直拍专用版：固定规格、4K 竖屏流程 |

版本 `1.7.0-local.20261129` · 变更记录 [CHANGELOG](jianying-editor-hd-fancam/CHANGELOG.md) ·
许可 [LICENSE-ADDITIONAL](LICENSE-ADDITIONAL.md)（原创部分 CC BY 4.0）+ [NOTICE](NOTICE.md)（上游 MIT）

## 高清直拍专用版（jianying-editor-hd-fancam）

演唱会 / 饭拍固定栏目用，输出 4K 竖屏成片：

- **成片规格**：2160×3840（9:16）、H.264 / 4K60p / VBR 100 Mbps
- **防抖**：AE 变形稳定器为主，剪映只开「裁切最少」
- **固定样式**：滤镜高清增强 80、锐化 50、竖排字幕（左上留安全边距、渐显入 / 渐隐出、阴影 黑40/模糊4/距离2/-45）、复制视频轨复合片段模糊 20、HuHu 文字蒙版（ZY INNOCENT / 字号 27.6 / x0 y-0.66）
- **代理**：自动生成 720 短边代理，开关写进 `draft_agency_config.json`，4K 时间线拖动不卡
- **轨道层级**（下→上）：主轨 → 复合片段 → 滤镜 → 调节 → 字幕
- **定位**：剪映草稿生成器，不操作剪映界面；歌词识别、美颜预设、声音分离、AE、导出仍需人工
- **交接**：AE 稳定片 `.mp4` + 剪映歌词 `.srt` 放同一文件夹（推荐同名），给一个路径即可
- **依赖**：剪映 SVIP（歌词识别 / 字幕导出 / 美颜 / 声音分离 / 高清增强等）
- 无片头片尾、无额外 BGM、无卡点
- 详见 [jianying-editor-hd-fancam/README.md](jianying-editor-hd-fancam/README.md)

## 通用版包含什么

上游 v1.7.0 的全部能力，加上 2026-09-30 的本地实测修复：

- 剪映 11.x 加密草稿的读写边界（被剪映打开过的草稿脚本改不动）
- `key_value.json` 素材注册（滤镜轨显示为空的根因）
- 新建草稿必须补齐的侧车文件
- 视频素材字段补齐（防抖档位、matting 等）
- 画布宽高显式传入、旋转/scale 适配规则
- 无 ffprobe 时的安全跳过

## 侧车脚本（两个版本都有）

`scripts/jy_sidecar.py`、`scripts/jy_material_port.py` 之前只存在用户项目目录里，
`SKILL.md` 却直接引用了它们——clone 下来是找不到的。现在通用版和专用版都已随仓库提供
（专用版 2026-11-29 补入，4K 竖屏调 `write_sidecars(..., resolution=2160)`）：

| 脚本 | 解决什么 |
|---|---|
| `scripts/jy_sidecar.py` | 补齐侧车文件 + `key_value.json` 资源登记，**「滤镜轨为空」就是这里没登记**；4K 竖屏调 `write_sidecars(..., resolution=2160)`；传 `proxy_sources=[素材]` 自动打开剪映代理开关 |
| `scripts/jy_proxy.py` | 生成/复用剪映代理（720 短边）+ 引用登记，代理目录自动探测（`ensure_proxy` / `register_proxy_refs`） |
| `scripts/jy_material_port.py` | 素材字段补齐（防抖 `stable`、`matting`、`extra_type_option`），并校验零悬空 |

CSV 素材库来自原版，不含本机私人路径。上游 LICENSE 与致谢保留。

