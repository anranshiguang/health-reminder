# -*- coding: utf-8 -*-
"""配置读写。

路径策略（对应「不污染其他文件夹」）：
  * 绿色文件夹版     -> 配置写在 exe 同级目录（整个文件夹搬走配置跟着走）
  * 安装版 / 单文件版 -> 配置写到 %APPDATA%\\HealthReminder（用户目录，卸载时一起删）
"""
import json
import os
import sys

DEFAULTS = {
    "short_min": 10,        # 休息提醒间隔（分钟）
    "long_min": 30,         # 运动提醒间隔（分钟），必须是 short_min 的整数倍
    "short_enabled": True,  # 休息提醒开关
    "long_enabled": True,   # 运动提醒开关
    "activity_min": 1,      # 运动提醒里的「活动时长」（分钟）
    "toast_seconds": 8,     # 弹窗停留（秒），鼠标移上去会暂停倒计时
    "sound": True,          # 提示音
    "sound_choice": "chime",  # 内置音色：chime / bell / soft / tick
    "volume_level": 2,      # 音量档位 0~3
    "hover_pause": True,    # 鼠标悬停时暂停倒计时
    "toast_position": "topright",  # topright / bottomright / custom
    "toast_x": -1,          # 自定义位置（-1 = 还没拖过，先用右上角）
    "toast_y": -1,
    "workdays": [1, 2, 3, 4, 5],   # 1=周一 … 7=周日
    "active_start": "08:00",
    "active_end": "22:00",
    "lunch_enabled": True,
    "lunch_start": "12:00",
    "lunch_end": "13:30",
    "night_enabled": False, # 夜间免打扰
    "night_start": "22:00",
    "night_end": "08:00",
    "idle_minutes": 5,      # 空闲超过这么久就不累计久坐时间
    "respect_dnd": False,   # 尊重系统「专注助手 / 勿扰」（Win10 1803+ / Win11）
    "water_enabled": True,  # 喝水提醒（和久坐计时独立）
    "water_min": 60,        # 每隔多少分钟提醒喝水
    # 自定义提醒：自己写标题/内容，按自己的间隔提醒
    "custom_enabled": False,
    "custom_min": 45,       # 每隔多少分钟提醒一次
    "custom_title": "",     # 空 = 用内置文案
    "custom_body": "",
    "custom_type": "normal",  # normal=普通（到点自动消失）/ strong=增强（点了才知道）
    "language": "auto",     # auto=跟随系统 / zh / en
    "first_run_done": False,
}

_cfg_path = None


def _is_onefile():
    """PyInstaller 单文件模式会把内容解到临时目录 _MEIxxxxx，据此判断。"""
    if not getattr(sys, "frozen", False):
        return False
    meipass = getattr(sys, "_MEIPASS", "")
    if not meipass:
        return False
    base = os.path.basename(os.path.normpath(meipass))
    return base.upper().startswith("_MEI")


def _writable_dir(d):
    """能建目录、能写文件才算数（放进 Program Files 时会失败）。"""
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write_test")
        with open(probe, "w"):
            pass
        os.remove(probe)
        return True
    except Exception:
        return False


def _appdata_dir():
    root = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(root, "HealthReminder")


def _installed_mode():
    """安装版（而不是绿色版）返回 True。

    判断依据：安装程序会在 HKCU\\Software\\HealthReminder 写下 InstallDir，
    且当前 exe 就在那个目录里。绿色版没有这个键，所以照旧把配置写在
    程序旁边，整个文件夹搬走配置跟着走。
    """
    if not getattr(sys, "frozen", False):
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\HealthReminder") as k:
            d = winreg.QueryValueEx(k, "InstallDir")[0]
    except Exception:
        return False
    try:
        return os.path.normcase(os.path.abspath(d)) == os.path.normcase(
            os.path.dirname(os.path.abspath(sys.executable)))
    except Exception:
        return False


def _candidate_dirs():
    if not getattr(sys, "frozen", False):
        # 开发运行：项目根目录
        return [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    if _is_onefile() or _installed_mode():
        # 安装版 / 单文件版：不往程序目录扔文件，统一写用户目录
        return [_appdata_dir(), exe_dir]
    # 绿色版：优先 exe 同级（便携）；写不了再退用户目录
    return [exe_dir, _appdata_dir()]


def data_dir():
    return os.path.dirname(config_path())


def config_path():
    global _cfg_path
    if _cfg_path:
        return _cfg_path
    for d in _candidate_dirs():
        if _writable_dir(d):
            _cfg_path = os.path.join(d, "config.json")
            return _cfg_path
    d = _appdata_dir()
    os.makedirs(d, exist_ok=True)
    _cfg_path = os.path.join(d, "config.json")
    return _cfg_path


def _clamp(v, lo, hi, default):
    try:
        v = int(v)
    except Exception:
        return default
    return max(lo, min(hi, v))


def _as_bool(v, default=False):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes", "on")
    return default


def sanitize(raw):
    """把读到的/用户填的配置纠正到合法范围，避免一个错值把程序搞崩。"""
    cfg = dict(DEFAULTS)
    if isinstance(raw, dict):
        cfg.update({k: raw[k] for k in DEFAULTS if k in raw})
    cfg["short_min"] = _clamp(cfg["short_min"], 1, 180, DEFAULTS["short_min"])
    cfg["long_min"] = _clamp(cfg["long_min"], 2, 360, DEFAULTS["long_min"])
    if cfg["long_min"] % cfg["short_min"] != 0:      # 保证长提醒落在短提醒的时间网格上
        cfg["long_min"] = min(360, max(2, cfg["short_min"] * 2))
    cfg["toast_seconds"] = _clamp(cfg["toast_seconds"], 3, 60, DEFAULTS["toast_seconds"])
    cfg["idle_minutes"] = _clamp(cfg["idle_minutes"], 1, 120, DEFAULTS["idle_minutes"])
    cfg["water_min"] = _clamp(cfg["water_min"], 15, 240, DEFAULTS["water_min"])
    cfg["custom_min"] = _clamp(cfg["custom_min"], 1, 720, DEFAULTS["custom_min"])
    cfg["custom_enabled"] = _as_bool(cfg["custom_enabled"], False)
    if cfg.get("custom_type") not in ("normal", "strong"):
        cfg["custom_type"] = DEFAULTS["custom_type"]
    # 用户自己填的文字：去掉首尾空白并限长，避免一条超长提醒把提示条撑爆
    cfg["custom_title"] = str(cfg.get("custom_title") or "").strip()[:40]
    cfg["custom_body"] = str(cfg.get("custom_body") or "").strip()[:120]
    cfg["water_enabled"] = _as_bool(cfg["water_enabled"], True)
    cfg["short_enabled"] = _as_bool(cfg["short_enabled"], True)
    cfg["long_enabled"] = _as_bool(cfg["long_enabled"], True)
    cfg["activity_min"] = _clamp(cfg["activity_min"], 1, 30, DEFAULTS["activity_min"])
    cfg["sound"] = _as_bool(cfg["sound"], True)
    if cfg.get("sound_choice") not in ("chime", "bell", "soft", "tick"):
        cfg["sound_choice"] = DEFAULTS["sound_choice"]
    cfg["volume_level"] = _clamp(cfg["volume_level"], 0, 3, DEFAULTS["volume_level"])
    cfg["hover_pause"] = _as_bool(cfg["hover_pause"], True)
    if cfg.get("toast_position") not in ("topright", "bottomright", "custom"):
        cfg["toast_position"] = DEFAULTS["toast_position"]
    for k in ("toast_x", "toast_y"):
        try:
            cfg[k] = int(cfg.get(k, -1))
        except Exception:
            cfg[k] = -1
    cfg["lunch_enabled"] = _as_bool(cfg["lunch_enabled"], True)
    cfg["night_enabled"] = _as_bool(cfg["night_enabled"], False)
    cfg["respect_dnd"] = _as_bool(cfg["respect_dnd"], False)
    if cfg.get("language") not in ("auto", "zh", "en"):
        cfg["language"] = "auto"
    cfg["first_run_done"] = _as_bool(cfg["first_run_done"], False)
    days = cfg.get("workdays")
    if not isinstance(days, list):
        days = DEFAULTS["workdays"]
    cfg["workdays"] = sorted({int(d) for d in days if str(d).isdigit() and 1 <= int(d) <= 7}) or [1, 2, 3, 4, 5]
    for k in ("active_start", "active_end", "lunch_start", "lunch_end",
              "night_start", "night_end"):
        if not is_hhmm(cfg.get(k)):
            cfg[k] = DEFAULTS[k]
    return cfg


def is_hhmm(s):
    try:
        hh, mm = str(s).split(":")
        h, m = int(hh), int(mm)
        return 0 <= h <= 23 and 0 <= m <= 59
    except Exception:
        return False


def to_minutes(s):
    h, m = str(s).split(":")
    return int(h) * 60 + int(m)


def load():
    p = config_path()
    try:
        with open(p, "r", encoding="utf-8") as f:
            return sanitize(json.load(f))
    except Exception:
        return dict(DEFAULTS)


def save(cfg):
    p = config_path()
    tmp = p + ".tmp"
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
        return True
    except Exception:
        try:
            os.remove(tmp)
        except Exception:
            pass
        return False
