# -*- coding: utf-8 -*-
"""剪映代理（Proxy）生成与登记。

## 剪映代理机制（2026-11-29 逆向结论）

1. **文件名** = `md5(素材绝对路径, 正斜杠, UTF-8) + "_<宽>_<高>.mp4"`，短边固定 720。
   竖屏 720×1280，横屏 1280×720。
2. 同目录同名 `.agency` 是元数据 JSON（`source_path` / `target_path` / 尺寸 / 时间戳 / verify）。
3. **草稿内容里没有代理字段**。唯一开关是 `draft_agency_config.json` 的
   `marterials[].use_converter` + 顶层 `use_converter`。为 `null` / `false` 时，
   代理文件放得再对也不会用。
   写开关请用 `jy_sidecar.write_sidecars(..., proxy_sources=[素材路径])`，别手拼。
4. **素材必须引用原始绝对路径**（`add_media_safe(..., stage=False)`）。
   一旦把素材复制进草稿目录，`path` 变了 → md5 对不上 → 代理失效。
5. 查找纯靠路径 hash，所以**原片不能移动或改名**。

## 用法

```python
from jy_proxy import ensure_proxy, register_proxy_refs

proxy = ensure_proxy(media_path)          # 自动探测代理目录，已存在则跳过转码
proxy = ensure_proxy(media_path, proxy_dir=r"<代理目录>")   # 显式指定
register_proxy_refs(media_path)           # 登记到 .agency_index，避免被当孤儿清理
```

代理目录探测顺序：环境变量 `JY_PROXY_DIR` → 剪映默认位置
`%LOCALAPPDATA%\\JianyingPro\\User Data\\Cache\\agencycache` → 各盘 `jianying 代理`。
**判定依据是「目录新鲜度」**（目录内 `.mp4` / `.agency` / `draft_proxy_refs/*.json` 的最新 mtime），
不是「有没有 `.agency_index`」——后者在新装剪映的机器上会命中一个旧空壳。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys

DEFAULT_SHORT_SIDE = 720
DEFAULT_CRF = "26"
DEFAULT_PRESET = "veryfast"

_PROXY_DIR_CACHE: dict = {}


def _dir_freshness(path: str) -> float:
    """目录"新鲜度"= 里面代理文件 / 引用清单的最新修改时间。

    用来区分「剪映默认目录」和「用户后来改到别处的目录」：
    默认目录往往还留着很久以前的东西，真正在用的那个才有新文件。
    """
    newest = 0.0
    try:
        with os.scandir(path) as it:
            for entry in it:
                try:
                    if entry.is_file() and entry.name.endswith((".mp4", ".agency")):
                        newest = max(newest, entry.stat().st_mtime)
                except OSError:
                    continue
    except OSError:
        return 0.0

    refs = os.path.join(path, ".agency_index", "draft_proxy_refs")
    try:
        with os.scandir(refs) as it:
            for entry in it:
                try:
                    if entry.is_file() and entry.name.endswith(".json"):
                        newest = max(newest, entry.stat().st_mtime)
                except OSError:
                    continue
    except OSError:
        pass
    return newest


def detect_proxy_dir() -> str:
    """探测剪映的代理目录。找不到返回空字符串。

    优先级：环境变量 `JY_PROXY_DIR` → 候选目录里"最新有活动"的那个
    （剪映默认位置 + 各盘 `jianying 代理`）。判断依据是目录新鲜度，
    不是"谁先存在"——默认目录常常留着几年前的空壳。
    """
    if _PROXY_DIR_CACHE.get("v"):
        return _PROXY_DIR_CACHE["v"]

    env = os.getenv("JY_PROXY_DIR", "").strip()
    if env and os.path.isdir(env):
        _PROXY_DIR_CACHE["v"] = env
        return env

    candidates = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        candidates.append(os.path.join(local, "JianyingPro", "User Data", "Cache", "agencycache"))
    for drive in ("C:", "D:", "E:", "F:", "G:"):
        candidates.append(os.path.join(drive + os.sep, "jianying 代理"))
        candidates.append(os.path.join(drive + os.sep, "JianyingPro 代理"))

    existing = [c for c in candidates if os.path.isdir(c)]
    if not existing:
        return ""

    scored = [(_dir_freshness(c), c) for c in existing]
    scored.sort(key=lambda x: (-x[0], x[1]))
    best = scored[0][1] if scored[0][0] > 0 else existing[0]
    _PROXY_DIR_CACHE["v"] = best
    return best


def _find_tool(name: str) -> str:
    """找 ffmpeg / ffprobe：优先 PATH，其次常见安装位置。"""
    hit = shutil.which(name)
    if hit:
        return hit
    exe = name + (".exe" if sys.platform == "win32" else "")
    for base in (
        r"E:\Program Files\ffmpeg\bin",
        r"D:\Program Files\ffmpeg\bin",
        r"C:\Program Files\ffmpeg\bin",
        "/usr/local/bin",
        "/opt/homebrew/bin",
        "/usr/bin",
    ):
        cand = os.path.join(base, exe)
        if os.path.isfile(cand):
            return cand
    return ""


def probe_wh(path: str):
    """取视频宽高，失败返回 None（不抛异常）。"""
    exe = _find_tool("ffprobe")
    if not exe:
        return None
    try:
        out = subprocess.run(
            [exe, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", path],
            capture_output=True, text=True, timeout=60,
        ).stdout.strip()
        w, h = out.split("x")[:2]
        return int(w), int(h)
    except Exception:
        return None


def _even(n: float) -> int:
    """取最近的偶数（H.264 yuv420p 要求宽高为偶数）。"""
    return max(2, int(round(n / 2)) * 2)


def proxy_basename(src: str, short_side: int = DEFAULT_SHORT_SIDE):
    """算出代理文件的主名（不含扩展名）。返回 (base, w, h) 或 None。"""
    wh = probe_wh(src)
    if not wh:
        return None
    sw, sh = wh
    if sw >= sh:
        th = short_side
        tw = _even(short_side * sw / sh)
    else:
        tw = short_side
        th = _even(short_side * sh / sw)
    norm = src.replace("\\", "/")
    digest = hashlib.md5(norm.encode("utf-8")).hexdigest()
    return "%s_%d_%d" % (digest, tw, th), tw, th


def ensure_proxy(src: str, proxy_dir: str = "", short_side: int = DEFAULT_SHORT_SIDE,
                 crf: str = DEFAULT_CRF, preset: str = DEFAULT_PRESET,
                 verbose: bool = True) -> str:
    """生成/复用剪映代理，返回代理 mp4 路径；失败返回空字符串。

    已存在同名代理时直接跳过转码（只补元数据）。
    """
    def log(msg):
        if verbose:
            print(msg)

    proxy_dir = proxy_dir or detect_proxy_dir()
    if not proxy_dir:
        log("[proxy] 找不到代理目录，跳过。可用环境变量 JY_PROXY_DIR 指定")
        return ""
    if not os.path.isdir(proxy_dir):
        log("[proxy] 代理目录不存在: %s" % proxy_dir)
        return ""
    if not os.path.isfile(src):
        log("[proxy] 素材不存在: %s" % src)
        return ""

    info = proxy_basename(src, short_side)
    if not info:
        log("[proxy] 取不到视频尺寸（ffprobe 不可用或文件损坏），跳过")
        return ""
    base, tw, th = info
    dst = os.path.join(proxy_dir, base + ".mp4")

    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        log("[proxy] 已存在，跳过转码: %s" % (base + ".mp4"))
    else:
        exe = _find_tool("ffmpeg")
        if not exe:
            log("[proxy] 找不到 ffmpeg，跳过。请把 ffmpeg 加入 PATH")
            return ""
        log("[proxy] 转码 %dx%d ..." % (tw, th))
        r = subprocess.run(
            [exe, "-y", "-i", src, "-vf", "scale=%d:%d" % (tw, th),
             "-c:v", "libx264", "-preset", preset, "-crf", crf,
             "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", dst],
            capture_output=True, text=True,
        )
        if r.returncode != 0 or not os.path.exists(dst):
            log("[proxy] 转码失败: %s" % (r.stderr or "")[-300:])
            return ""
        log("[proxy] 完成 %.1f MB" % (os.path.getsize(dst) / 1048576))

    _write_agency(src, dst, base, tw, th)
    return dst


def _write_agency(src: str, dst: str, base: str, tw: int, th: int) -> None:
    """写 .agency 元数据。verify 的真实算法未破解，写自洽值即可（实测不影响命中）。"""
    norm = src.replace("\\", "/")
    meta = {
        "data": {
            "converter_height": th,
            "converter_width": tw,
            "source_path": norm,
            "target_path": base + ".mp4",
        },
        "source_modifyTime": int(os.path.getmtime(src)),
        "source_size": os.path.getsize(src),
        "target_modifyTime": int(os.path.getmtime(dst)),
        "target_size": os.path.getsize(dst),
        "verify": hashlib.md5(
            ("%s|%d" % (norm, os.path.getsize(src))).encode("utf-8")
        ).hexdigest(),
    }
    with open(os.path.join(os.path.dirname(dst), base + ".agency"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)


def register_proxy_refs(src: str, proxy_dir: str = "") -> str:
    """把代理登记进 `.agency_index/draft_proxy_refs_<YYYYMMDD>.json`。

    该文件是剪映的代理引用清单（按天一个，`{"k": [文件名...], "v": 2}`），
    用于清理代理时的引用计数。不登记也能命中（查找靠路径 hash），
    但登记后不会被当成孤儿清掉。
    """
    import datetime

    proxy_dir = proxy_dir or detect_proxy_dir()
    if not proxy_dir:
        return ""
    idx_dir = os.path.join(proxy_dir, ".agency_index", "draft_proxy_refs")
    if not os.path.isdir(idx_dir):
        return ""

    idx_path = os.path.join(idx_dir, "draft_proxy_refs_%s.json"
                            % datetime.datetime.now().strftime("%Y%m%d"))
    try:
        with open(idx_path, "r", encoding="utf-8") as f:
            idx = json.load(f)
        if not isinstance(idx, dict) or "k" not in idx:
            idx = {"k": [], "v": 2}
    except Exception:
        idx = {"k": [], "v": 2}

    norm = src.replace("\\", "/")
    hashes = {
        hashlib.md5(norm.encode("utf-8")).hexdigest(),
        hashlib.md5(src.encode("utf-8")).hexdigest(),
    }
    for name in os.listdir(proxy_dir):
        stem = name[:-4] if name.endswith(".mp4") else ""
        if stem and any(stem.startswith(h + "_") for h in hashes):
            for entry in (name, stem + ".agency"):
                if entry not in idx["k"]:
                    idx["k"].append(entry)
    idx["k"].sort()
    with open(idx_path, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False)
    return idx_path


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="生成剪映代理（720 短边）")
    ap.add_argument("media", help="素材绝对路径")
    ap.add_argument("--proxy-dir", default="", help="代理目录（默认自动探测）")
    ap.add_argument("--short-side", type=int, default=DEFAULT_SHORT_SIDE)
    args = ap.parse_args()

    print("代理目录:", detect_proxy_dir() or "(未找到)")
    p = ensure_proxy(args.media, args.proxy_dir, args.short_side)
    print("代理文件:", p or "(失败)")
    if p:
        print("引用登记:", register_proxy_refs(args.media, args.proxy_dir) or "(跳过)")
