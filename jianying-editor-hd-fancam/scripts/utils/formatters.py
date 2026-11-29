import difflib
import functools
import json
import os
import re
import subprocess
from typing import Dict, List, Optional, Union

DRAFT_CONTENT_FILENAMES = ("draft_info.json", "draft_content.json")


def _norm_root_key(path: str) -> str:
    """把路径归一化成可比较的 key（大小写、斜杠方向、结尾斜杠都不敏感）。"""
    return os.path.normpath(str(path)).replace("\\", "/").rstrip("/").lower()


def _discover_roots(candidates: List[str]) -> Dict[str, tuple]:
    """从剪映的全局草稿索引 `root_meta_info.json` 里发现所有草稿根目录。

    为什么需要它：用户可以在剪映设置里把草稿根改到任意盘（比如 E 盘），
    光靠平台常见路径（AppData）是找不到的，会误判成"草稿目录就是 AppData"。
    索引里的 `all_draft_store[].draft_root_path` 记录了每个草稿属于哪个根，
    配合 `tm_draft_modified`（微秒时间戳）就能判断哪个根是"正在用"的。

    返回 {归一化key: (原始路径, 该根下最新草稿时间戳)}
    """
    found: Dict[str, tuple] = {}
    for cand in candidates:
        index_path = os.path.join(cand, "root_meta_info.json")
        if not os.path.exists(index_path):
            continue
        try:
            with open(index_path, "r", encoding="utf-8") as f:
                index = json.load(f)
        except Exception:
            continue

        for item in index.get("all_draft_store") or []:
            if not isinstance(item, dict):
                continue
            root = (item.get("draft_root_path") or "").strip()
            if not root:
                folder = (item.get("draft_fold_path") or "").strip()
                root = os.path.dirname(folder) if folder else ""
            if not root:
                continue

            key = _norm_root_key(root)
            ts = item.get("tm_draft_modified") or item.get("tm_draft_create") or 0
            if not isinstance(ts, (int, float)):
                ts = 0
            prev = found.get(key)
            if prev is None:
                found[key] = (root.replace("\\", "/"), ts)
            elif ts > prev[1]:
                found[key] = (prev[0], ts)
    return found


def _pick_active_root(candidates: List[str], fallback: str) -> str:
    """在多个可能存在的草稿根里，挑出"当前正在用"的那个。

    判定依据：该根下最新一个草稿的修改时间。旧根即使还留着一堆历史草稿，
    只要没有新草稿，就会输给正在用的根。
    拿不到任何时间戳时，退回原来的"按候选顺序取第一个存在的"。
    """
    existing = [p for p in candidates if os.path.isdir(p)]
    discovered = _discover_roots(candidates)

    # 候选路径 + 索引里发现的根，合并去重（索引里发现的根可能不在候选列表里）
    pool: Dict[str, str] = {}
    for p in existing:
        pool[_norm_root_key(p)] = p.replace("\\", "/")
    for key, (root, _ts) in discovered.items():
        if os.path.isdir(root):
            pool.setdefault(key, root)

    if not pool:
        return candidates[0] if candidates else fallback

    scored = [(discovered.get(key, ("", 0))[1], root) for key, root in pool.items()]
    best_ts = max(ts for ts, _ in scored)
    if best_ts <= 0:
        # 索引里没有可用时间戳（全新机器 / 索引缺失），按原顺序
        return existing[0] if existing else scored[0][1]

    scored.sort(key=lambda x: (-x[0], x[1]))
    return scored[0][1]


def find_draft_content_path(draft_path: str) -> Optional[str]:
    """Return the current draft content JSON path, supporting v5.9+ and legacy drafts."""
    for filename in DRAFT_CONTENT_FILENAMES:
        content_path = os.path.join(draft_path, filename)
        if os.path.exists(content_path):
            return content_path
    return None


# ----------------- 路径自动探测 -----------------
def get_default_drafts_root() -> str:
    """自动探测剪映草稿目录 (Windows / macOS 跨平台)"""
    import sys as _sys
    from utils.config import CONFIG

    if CONFIG.projects_root_override:
        return os.path.abspath(os.path.expanduser(CONFIG.projects_root_override))

    candidates = []
    fallback = ""  # 所有候选都不存在时的兜底；macOS 分支不设置它，这里先给默认值防 NameError

    if _sys.platform == "darwin":
        # ---- macOS ----
        home = os.path.expanduser("~")
        candidates.extend(
            [
                os.path.join(
                    home, "Movies", "JianyingPro", "User Data", "Projects", "com.lveditor.draft"
                ),
                os.path.join(home, "Movies", "JianyingPro Drafts"),
                os.path.join(
                    home,
                    "Library",
                    "Containers",
                    "com.lemon.lvpro",
                    "Data",
                    "Library",
                    "Application Support",
                    "JianyingPro",
                    "User Data",
                    "Projects",
                    "com.lveditor.draft",
                ),
                os.path.join(
                    home,
                    "Library",
                    "Containers",
                    "com.bytedance.JianyingPro",
                    "Data",
                    "Library",
                    "Application Support",
                    "JianyingPro",
                    "User Data",
                    "Projects",
                    "com.lveditor.draft",
                ),
                os.path.join(
                    home,
                    "Library",
                    "Application Support",
                    "JianyingPro",
                    "User Data",
                    "Projects",
                    "com.lveditor.draft",
                ),
            ]
        )
        fallback = os.path.join(
            home, "Movies", "JianyingPro", "User Data", "Projects", "com.lveditor.draft"
        )
    else:
        # ---- Windows ----
        local_app_data = os.environ.get("LOCALAPPDATA")
        user_profile = os.environ.get("USERPROFILE")

        if local_app_data:
            candidates.extend(
                [
                    os.path.join(
                        local_app_data, "JianyingPro", "User Data", "Projects", "com.lveditor.draft"
                    ),
                    os.path.join(
                        local_app_data, "CapCut", "User Data", "Projects", "com.lveditor.draft"
                    ),
                ]
            )

        if user_profile:
            candidates.append(
                os.path.join(
                    user_profile,
                    "AppData",
                    "Local",
                    "JianyingPro",
                    "User Data",
                    "Projects",
                    "com.lveditor.draft",
                )
            )

        # 兜底用当前用户目录拼，不写死 Administrator（换电脑/换账户仍然有效）
        fallback = os.path.join(
            os.path.expanduser("~"),
            "AppData",
            "Local",
            "JianyingPro",
            "User Data",
            "Projects",
            "com.lveditor.draft",
        )

    return _pick_active_root(candidates, fallback)


def get_all_drafts(root_path: str = None) -> List[Dict]:
    """获取所有草稿并按修改时间排序"""
    root = root_path or get_default_drafts_root()
    drafts = []
    if not os.path.exists(root):
        return []

    for item in os.listdir(root):
        path = os.path.join(root, item)
        if os.path.isdir(path):
            if find_draft_content_path(path) or os.path.exists(
                os.path.join(path, "draft_meta_info.json")
            ):
                drafts.append({"name": item, "mtime": os.path.getmtime(path), "path": path})
    return sorted(drafts, key=lambda x: x["mtime"], reverse=True)


try:
    from pyJianYingDraft import tim
except ImportError:

    def tim(v):
        if isinstance(v, (int, float)):
            return int(v * 1000000)
        return 0


# ----------------- 时间与格式转换 -----------------
def safe_tim(inp: Union[str, int, float]) -> int:
    """
    增强版时间解析器，支持:
    1. 1h2m3s (底层库自带)
    2. 00:00:10 (冒号分隔格式)
    3. 10 (纯数字秒)
    """
    # 约定：
    # - int 统一视为“微秒”，避免 200000us 被误判为 200000s
    # - float 视为“秒”
    if isinstance(inp, int):
        return int(inp)
    if isinstance(inp, float):
        return int(inp * 1000000)

    if isinstance(inp, str) and ":" in inp:
        try:
            parts = inp.split(":")
            if len(parts) == 3:  # HH:MM:SS
                h, m, s = map(float, parts)
                return int((h * 3600 + m * 60 + s) * 1000000)
            elif len(parts) == 2:  # MM:SS
                m, s = map(float, parts)
                return int((m * 60 + s) * 1000000)
        except Exception:
            pass
    if isinstance(inp, str):
        s = inp.strip()
        # 支持显式单位组合: 1h2m3s500ms / 500ms / 200000us / 1m2.5s
        unit_pattern = re.compile(r"\s*(\d+(?:\.\d+)?)(ms|us|h|m|s)\s*", re.IGNORECASE)
        pos = 0
        total_us = 0.0
        unit_scale = {
            "h": 3600 * 1000000,
            "m": 60 * 1000000,
            "s": 1000000,
            "ms": 1000,
            "us": 1,
        }
        matches = list(unit_pattern.finditer(s))
        if matches:
            for match in matches:
                if match.start() != pos:
                    break
                value = float(match.group(1))
                unit = match.group(2).lower()
                total_us += value * unit_scale[unit]
                pos = match.end()
            if pos == len(s):
                return int(total_us)
        # 纯数字字符串按秒处理
        if s.replace(".", "", 1).isdigit():
            return int(float(s) * 1000000)
    return tim(inp)


def format_srt_time(us: int) -> str:
    """将微秒转换为 SRT 时间戳格式 (HH:MM:SS,mmm)"""
    ms = (us // 1000) % 1000
    s = (us // 1000000) % 60
    m = (us // 60000000) % 60
    h = us // 3600000000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ----------------- FFprobe 工具 -----------------


@functools.lru_cache(maxsize=128)
def get_duration_ffprobe_cached(file_path: str) -> float:
    """
    带缓存的 ffprobe 时长检测，防止重复开销。
    """
    file_path = os.path.abspath(file_path)
    if not os.path.exists(file_path):
        return 0.0
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                file_path,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=5,
        )
        return float(result.stdout.strip())
    except Exception as e:
        print(f"⚠️ ffprobe failed for {os.path.basename(file_path)}: {e}")
        return 0.0


# ----------------- Enum 模糊匹配 -----------------
def resolve_enum_with_synonyms(enum_cls, name: str, synonyms_dict: dict):
    """
    尝试从 Enum 类中找到匹配的属性。
    """
    if not name:
        return None

    if hasattr(enum_cls, name):
        return getattr(enum_cls, name)

    name_lower = name.lower()
    mapping = {k.lower(): k for k in enum_cls.__members__.keys()}

    if name_lower in mapping:
        real_key = mapping[name_lower]
        return getattr(enum_cls, real_key)

    for key, synonyms in synonyms_dict.items():
        if name_lower == key.lower():
            for candidate in synonyms:
                if candidate in mapping:
                    real_key = mapping[candidate]
                    print(f"ℹ️ Map EN->CN: '{name}' -> '{real_key}'")
                    return getattr(enum_cls, real_key)

        if key.lower() in mapping:
            for syn in synonyms:
                if syn in name_lower or name_lower in syn:
                    real_key = mapping[key.lower()]
                    print(f"ℹ️ Synonym Match: '{name}' -> '{real_key}'")
                    return getattr(enum_cls, real_key)

    matches = difflib.get_close_matches(name, enum_cls.__members__.keys(), n=1, cutoff=0.6)
    if matches:
        print(f"ℹ️ Fuzzy Match: '{name}' -> '{matches[0]}'")
        return getattr(enum_cls, matches[0])
    return None
