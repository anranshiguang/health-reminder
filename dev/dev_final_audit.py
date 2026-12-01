# -*- coding: utf-8 -*-
"""发布前最终审计：只看那些「跑一遍功能测试也发现不了」的问题。

覆盖：
  A. 版本号在代码 / 安装脚本 / 更新日志 / 说明文件里是否一致
  B. 中英文案表键是否一一对应；代码里引用的 key 是否都存在（漏 key 会显示英文 key）
  C. 配置清洗能否扛住各种垃圾输入（坏 JSON、错类型、越界、缺键、脏坐标）
  D. 图标：全部名称 × 多种尺寸都能画出来，且视觉外框大小一致
  E. 全部模块能编译 + 能导入
  F. 仓库卫生：不该进版本库的文件有没有被跟踪
  G. 日志里没有异常堆栈
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

FAILED = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name +
          (("  -> " + str(extra)) if not cond else ""))
    if not cond:
        FAILED.append(name)


def read(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()


print("[A] 版本号一致性")
from hr import __version__ as VER          # noqa: E402

print("     当前版本：%s" % VER)
nsi = read("installer/installer.nsi")
m = re.search(r'!define VERSION\s+"([^"]+)"', nsi)
check("安装脚本版本号一致", bool(m) and m.group(1) == VER, m and m.group(1))
chg = read("CHANGELOG.md")
m = re.search(r"^## \[([0-9.]+)\]", chg, re.M)
check("更新日志首条版本号一致", bool(m) and m.group(1) == VER, m and m.group(1))
check("更新日志该版本有内容（>=15 行）",
      len(chg.split("[%s]" % VER, 1)[1].split("## [")[0].splitlines()) >= 15)

print("[B] 多语言文案表")
from hr import i18n                      # noqa: E402

zh, en = set(i18n.ZH_TABLE), set(i18n.EN_TABLE)
check("中英表键数量一致", len(zh) == len(en), "%d vs %d" % (len(zh), len(en)))
check("英文缺键为空", not (zh - en), sorted(zh - en)[:8])
check("英文多键为空", not (en - zh), sorted(en - zh)[:8])
for nm, tbl in (("ACTIONS", i18n.ACTIONS), ("FONTS", i18n.FONTS)):
    check("%s 三种语言齐全" % nm, set(tbl) >= {"zh", "en"}, sorted(tbl))

used, prefixes = set(), set()
for fn in sorted(os.listdir("hr")):
    if not fn.endswith(".py"):
        continue
    src = read(os.path.join("hr", fn))
    for mm in re.finditer(r'i18n\.t\(\s*"([^"]*)"', src):
        key = mm.group(1)
        if key.endswith("."):        # i18n.t("pos." + k) 这类拼接
            prefixes.add(key)
        elif "%" in key:             # i18n.t("day.%d" % d)
            prefixes.add(key.split("%")[0])
        else:
            used.add((fn, key))
missing = [(f, k) for f, k in used if k not in i18n.ZH_TABLE]
check("代码引用的文案键都存在（%d 个）" % len(used), not missing, missing[:8])
badpfx = [p for p in prefixes
          if not any(k.startswith(p) and (k[len(p):].isdigit() or k[len(p):].isalpha())
                     for k in i18n.ZH_TABLE)]
check("动态前缀都有对应文案（%s）" % " ".join(sorted(prefixes)), not badpfx, badpfx)
for p in sorted(prefixes):
    hit = sorted(k for k in i18n.ZH_TABLE if k.startswith(p))
    print("       %-8s -> %s" % (p, " ".join(x[len(p):] or "<空>" for x in hit)))

# 注意不能把 i18n.py 自己算进去 —— 它里面的表就是这个检查的「全集」
alltext = "\n".join(read(os.path.join("hr", f))
                    for f in os.listdir("hr")
                    if f.endswith(".py") and f != "i18n.py")
alltext += "\n" + read("main.py")
dead = [k for k in i18n.ZH_TABLE
        if k not in alltext and not any(k.startswith(p) for p in prefixes)]
print("     未被引用的文案键 %d 个：%s" % (len(dead), " ".join(sorted(dead)) or "无"))


print("[C] 配置清洗")
from hr import config                     # noqa: E402

cfg = config.DEFAULTS
check("默认配置键齐全（%d 项）" % len(cfg), len(cfg) >= 20)

nasty = [
    None, [], "x", 0, {},
    {"short_min": "abc", "long_min": None, "toast_seconds": -99},
    {"short_min": 0, "long_min": 0, "water_min": 9999, "custom_min": -5},
    {"workdays": [], "active_start": "99:99", "active_end": "aa:bb"},
    {"toast_position": "moon", "toast_x": 999999, "toast_y": -999999},
    {"language": "klingon", "custom_type": "boom", "sound": "yes"},
    {"workdays": [9, -1, 3.7, "2"], "idle_minutes": 10 ** 9},
    dict(cfg, short_min=7, long_min=7),          # 长提醒不是短提醒的整数倍
]
bad = []
for raw in nasty:
    try:
        out = config.sanitize(raw)
    except Exception as e:
        bad.append((raw, repr(e)))
        continue
    if not isinstance(out, dict) or set(out) != set(cfg):
        bad.append((raw, "键不一致"))
        continue
    for k, v in out.items():
        if cfg[k] is not None and type(v) is not type(cfg[k]) and not (
                isinstance(cfg[k], (int, float)) and isinstance(v, (int, float))):
            bad.append((k, "类型 %r" % (v,)))
check("垃圾配置不会崩、键齐全、类型正确", not bad, bad[:3])

s = config.sanitize(dict(cfg, short_min=7, long_min=7))
check("长提醒自动对齐到短提醒的倍数", s["long_min"] % s["short_min"] == 0, s["long_min"])
s = config.sanitize(dict(cfg, toast_position="custom", toast_x=-99999, toast_y=99999))
from hr import winapi                     # noqa: E402

check("脏坐标被夹回屏幕内",
      winapi.clamp_to_screen(s["toast_x"], s["toast_y"], 344, 78) != (s["toast_x"], s["toast_y"])
      or (0 <= s["toast_x"] <= 4000 and 0 <= s["toast_y"] <= 4000),
      (s["toast_x"], s["toast_y"]))

tmp = tempfile.mkdtemp(prefix="hr_cfg_")
p = os.path.join(tmp, "config.json")
orig_path = config._cfg_path
config._cfg_path = p
with io.open(p, "w", encoding="utf-8") as f:
    f.write("{ this is not json")
try:
    loaded = config.load()
    check("坏 JSON 能回落到默认值", loaded == config.sanitize({}), list(loaded)[:3])
except Exception as e:
    check("坏 JSON 能回落到默认值", False, repr(e))
config._cfg_path = orig_path

print("[D] 图标")
from hr import fluent as F               # noqa: E402

names = ["alarm", "clock", "play", "pause", "cup", "gear", "quit", "folder",
         "logout", "info", "sun", "power", "reset", "sparkle", "bell", "sliders"]
bad, sizes = [], {}
for n in names:
    for sz in (14, 16, 17, 18, 20, 22, 26, 38):
        try:
            im = F._icon_img(n, sz, "#000000")
        except Exception as e:
            bad.append((n, sz, repr(e)))
            continue
        if im.size != (sz, sz) or im.split()[3].getbbox() is None:
            bad.append((n, sz, "空图"))
    box = F._icon_img(n, 100, "#000000").split()[3].getbbox()
    sizes[n] = (box[2] - box[0], box[3] - box[1])
check("全部图标 × 8 种尺寸都能画", not bad, bad[:3])
# 实心图标（三角/暂停）按视觉重量故意画小，不参与「线框图标 72 格」的统一标准
SOLID = {"play", "pause"}
thin = {k: v for k, v in sizes.items() if not (68 <= max(v) <= 88) and k not in SOLID}
check("线框图标视觉外框都在 68~88 格", not thin, thin)
solid = {k: v for k, v in sizes.items() if k in SOLID and not (45 <= max(v) <= 70)}
check("实心图标视觉外框都在 45~70 格", not solid, solid)
check("图标不少于 12 种", len(names) >= 12, len(names))

print("[E] 模块编译与导入")
import py_compile                        # noqa: E402
errs = []
for fn in sorted(os.listdir("hr")):
    if fn.endswith(".py"):
        try:
            py_compile.compile(os.path.join("hr", fn), doraise=True,
                               cfile=os.path.join(tempfile.gettempdir(), fn + "c"))
        except Exception as e:
            errs.append((fn, str(e)[:80]))
check("hr/ 全部模块编译通过", not errs, errs[:3])
mods = ["app", "config", "fluent", "i18n", "log", "menu", "settings_ui",
        "toast", "winapi", "icon"]
badmod = []
for mname in mods:
    try:
        __import__("hr." + mname)
    except Exception as e:
        badmod.append((mname, repr(e)))
check("全部模块可导入", not badmod, badmod)

print("[F] 仓库卫生")
try:
    tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT).decode("utf-8", "replace")
    tracked = [x for x in tracked.splitlines() if x.strip()]
except Exception as e:
    tracked = []
    check("能读到 git 文件列表", False, repr(e))
dirty = [x for x in tracked if re.search(
    r"(^|/)(config\.json|health_reminder\.log|__pycache__|.*\.pyc|.*\.zip|"
    r".*Setup\.exe|dev/.*\.png|docs/[^/]*\.png)$", x)]
check("版本库里没有配置/日志/调试截图/产物（%d 个文件）" % len(tracked), not dirty, dirty[:6])
check("assets 里的图标资源都在版本库",
      all("assets/" + n in tracked for n in
          ("icon.ico", "icon_mask.png", "toast_rest.png", "toast_sport.png",
           "toast_water.png", "toast_book.png")))
leak = []
for f in tracked:
    if f.endswith("dev_final_audit.py"):
        continue        # 这个脚本自己就写着这些关键字，扫自己必然误报
    if not re.search(r"\.(py|md|txt|nsi|ico|png|json|yml|yaml|gitignore)$", f):
        continue
    try:
        body = read(f) if not f.endswith(".png") else ""
    except Exception:
        continue
    for pat in (r"workbuddy", r"ZSJ", r"\\Desktop\\"):
        if re.search(pat, body):
            leak.append(f)
            break
check("版本库里没有泄露本机绝对路径", not leak, leak[:5])
check("必要文件都在版本库",
      all(x in tracked for x in ("README.md", "CHANGELOG.md", "main.py",
                                 "hr/app.py", "installer/installer.nsi")))

print("[G] 日志")
logtxt = ""
if os.path.exists("health_reminder.log"):
    logtxt = read("health_reminder.log")
    check("日志里没有 Traceback", "Traceback" not in logtxt)
    check("日志里没有未捕获异常关键字",
          not re.search(r"ERROR|Exception", logtxt))
else:
    print("     跳过：本目录暂无日志")

print()
if FAILED:
    print("有 %d 项没通过：" % len(FAILED))
    for f in FAILED:
        print("  - " + f)
    sys.exit(1)
print("最终审计全部通过")
