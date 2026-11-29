# 附加使用条款 · Additional Terms

本文件是对本仓库**原创部分**的许可声明。上游衍生代码的 MIT 许可不受影响（见 `NOTICE.md`）。

## 一、适用范围

本条款适用于 `jianying-editor-hd-fancam/` 目录中由本仓库作者原创的以下内容：

- 高清直拍成片规格与三段式工作流（4K 竖屏 / 100 Mbps / AE 防抖 / SVIP 依赖边界）
- 剪映代理（Proxy）机制的逆向结论与实现（命名规则、`draft_agency_config.json` 开关、
  `.agency` 元数据、引用登记）
- HuHu 文字蒙版的可编辑安全值（`font_size` / `scale` / `config` 三者自洽比例）与崩溃根因分析
- 复合片段（组合片段）内嵌结构与轨道层级规则（`tracks` 数组从下往上）
- 侧车脚本修订（`jy_sidecar.py` 的代理开关、`jy_material_port.py` 字段补齐）
- 全部中文文档（`README.md` / `SKILL.md` / `usage.md` / 本文件）

上游 [luoluoluo22/jianying-editor-skill](https://github.com/luoluoluo22/jianying-editor-skill)
的代码仍按其 MIT 许可使用，本文件不改变、也不削减该许可下的任何权利。

## 二、许可：CC BY 4.0

上述原创部分采用
[Creative Commons Attribution 4.0 International（CC BY 4.0）](https://creativecommons.org/licenses/by/4.0/deed.zh-hans)
许可。

你可以自由地共享（复制、发行）和演绎（修改、转换、再创作），包括商业用途，
但**必须**遵守下列署名条件：

1. **署名**：注明来源为 `Hunhung/jianying-skills`（https://github.com/Hunhung/jianying-skills），
   并附上 CC BY 4.0 的链接。
2. **标注修改**：如果你修改了内容，需说明你做过修改。
3. **不得暗示背书**：不得以任何方式暗示原作者为你或你的作品背书。

## 三、两条硬性要求（作者明确要求，非建议）

### 1. 严禁直接使用作者的水印文字

工具默认生成的「**HuHu**」文字蒙版是作者本人的个人标识。

**任何人都不得直接沿用该文字内容。** 使用时必须：

- 把它改成你自己的名字 / 账号 / 栏目名，**或**
- 直接删掉这一层蒙版

字体、字号、位置、阴影、蒙版形状等**样式参数可以照用**，
**只有文字内容必须换成你自己的**。

### 2. 发布视频时必须注明

只要你使用了本工具（或本仓库的高清直拍流程），在**发布视频时**必须注明来源，例如：

- 视频简介 / 置顶评论写一句：
  「剪辑流程参考 jianying-editor-hd-fancam（github.com/Hunhung/jianying-skills）」
- 或片尾字幕 / 视频内文字标注同等信息

## 四、免责

本仓库按「现状」提供，不附带任何明示或暗示的担保。使用本工具产生的任何后果
（包括但不限于草稿损坏、素材丢失、平台判定、版权纠纷）由使用者自行承担。
操作剪映草稿前请自行备份。

---

# English Summary

Original contributions in `jianying-editor-hd-fancam/` are licensed under
**CC BY 4.0**. You must give appropriate credit to
`Hunhung/jianying-skills`, provide a link to the license, and indicate if changes were made.

Two additional requirements from the author:

1. **Do not reuse the author's watermark text.** The default `HuHu` text mask is the
   author's personal mark — replace it with your own text or delete that mask layer.
   Style parameters (font, size, position, shadow) may be reused as-is.
2. **Credit the project when you publish a video** made with this tool.

Upstream code derived from `luoluoluo22/jianying-editor-skill` remains under the MIT
License; these terms do not alter or reduce any rights granted there.
