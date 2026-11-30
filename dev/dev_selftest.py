# -*- coding: utf-8 -*-
"""逻辑自检：把边界情况都跑一遍（不依赖真实时钟、不弹窗）。"""
import os
import sys
import time as real_time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import hr.app as appmod
from hr import config, winapi

START = real_time.mktime((2026, 11, 11, 10, 0, 0, 0, 0, -1))  # 周三 10:00
FAILED = []


class FakeTime(object):
    cur = START

    def time(self):
        return FakeTime.cur

    def localtime(self, ts=None):
        return real_time.localtime(FakeTime.cur if ts is None else ts)


class Recorder(object):
    def __init__(self):
        self.events = []

    def show(self, title, sub, kind="short", seconds=None, on_snooze=None):
        self.events.append((int(FakeTime.cur - START), kind, title))

    def close(self):
        pass


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  -> " + str(extra)) if not cond else ""))
    if not cond:
        FAILED.append(name)


def make_app(cfg=None):
    appmod.time = FakeTime()
    winapi.is_locked = lambda: False
    winapi.idle_seconds = lambda: 0.0
    winapi.system_dnd = lambda: False
    a = appmod.App([])
    a.armed_at = 0
    a.cfg = config.sanitize(cfg or {})
    rec = Recorder()
    a.toast = rec
    a._beep = lambda: None
    a.icon = None
    return a, rec


def advance(a, seconds, step=1.0):
    end = FakeTime.cur + seconds
    while FakeTime.cur < end:
        FakeTime.cur += step
        a._step()


def reset_clock():
    FakeTime.cur = START


# ------------------------------------------------------------------
print("[1] 正常节奏 10/30")
reset_clock()
a, rec = make_app()
advance(a, 3600)
check("一小时 6 次提醒", len(rec.events) == 6, [e[0] for e in rec.events])
check("30/60 分是长提醒", [e[0] for e in rec.events if e[1] == "long"] == [1800, 3600],
      [e[0] for e in rec.events])

# ------------------------------------------------------------------
print("[2] 长提醒后计时归零（不连弹）")
reset_clock()
a, rec = make_app()
advance(a, 1801)
after = [e[0] for e in rec.events]
check("到 1800 只弹 1 次", after.count(1800) == 1, after)
check("1800 之后 10 分钟内不再弹", not any(1800 < t < 2400 for t in after), after)

# ------------------------------------------------------------------
print("[3] 防抖不丢提醒（间隔不够时延后，而不是吞掉）")
reset_clock()
a, rec = make_app()
a.last_fire = a._last_tick = FakeTime.cur
a.counter = 600
a._check_due(FakeTime.cur)          # 间隔不足，应被推迟
check("刚弹过时先不弹", len(rec.events) == 0, rec.events)
check("k 未推进（下次还能触发）", a.k == 0, a.k)
FakeTime.cur += 61
a._check_due(FakeTime.cur)
check("防抖过后补上这次提醒", len(rec.events) == 1, rec.events)

# ------------------------------------------------------------------
print("[4] 专注期间不弹，结束后补一次长提醒")
reset_clock()
a, rec = make_app()
a.focus_until = FakeTime.cur + 3000
advance(a, 2990)
check("专注期间 0 弹窗", len(rec.events) == 0, rec.events)
check("长提醒被挂起", a.pending_long is True, a.pending_long)
a.focus_until = 0
advance(a, 2)
check("专注结束后补弹长提醒", [e[1] for e in rec.events] == ["long"], rec.events)
check("不会连着再弹一次短提醒", len(rec.events) == 1, rec.events)

# ------------------------------------------------------------------
print("[5] 午休不计时")
reset_clock()
a, rec = make_app({"lunch_enabled": True, "lunch_start": "10:00", "lunch_end": "11:00",
                   "active_start": "09:00", "active_end": "18:00"})
advance(a, 1800)
check("午休期间 0 弹窗", len(rec.events) == 0, rec.events)
check("午休状态被识别", a.reason == "reason.lunch", a.reason)

# ------------------------------------------------------------------
print("[6] 夜间跨零点时段")
reset_clock()
a, rec = make_app({"active_start": "22:00", "active_end": "06:00"})
check("10:00 不在跨夜时段", a._in_work_time(real_time.localtime(START)) is False)
check("23:00 在跨夜时段",
      a._in_work_time(real_time.localtime(real_time.mktime((2026, 11, 11, 23, 0, 0, 0, 0, -1)))) is True)
check("02:00 在跨夜时段",
      a._in_work_time(real_time.localtime(real_time.mktime((2026, 11, 11, 2, 0, 0, 0, 0, -1)))) is True)
check("07:00 不在跨夜时段",
      a._in_work_time(real_time.localtime(real_time.mktime((2026, 11, 11, 7, 0, 0, 0, 0, -1)))) is False)

# ------------------------------------------------------------------
print("[7] 非工作日 / 暂停 / 空闲")
reset_clock()
a, rec = make_app({"workdays": [6, 7]})
advance(a, 1800)
check("工作日不对时不弹", len(rec.events) == 0, rec.events)

a, rec = make_app()
a.paused = True
advance(a, 1800)
check("暂停后不弹", len(rec.events) == 0, rec.events)

a, rec = make_app()
winapi.idle_seconds = lambda: 99999
advance(a, 1800)
check("空闲超时不累计", len(rec.events) == 0, rec.events)
winapi.idle_seconds = lambda: 0.0

# ------------------------------------------------------------------
print("[8] 休眠回来不连弹")
reset_clock()
a, rec = make_app()
advance(a, 600)
before = len(rec.events)
FakeTime.cur += 7200          # 假装睡了两小时
a._step()
check("唤醒后只算一次 tick", len(rec.events) - before <= 1, len(rec.events) - before)
check("唤醒后计时清零重来", a.counter < 5, a.counter)

# ------------------------------------------------------------------
print("[9] 配置容错")
bad = {"short_min": 0, "long_min": 7, "toast_seconds": 999,
       "workdays": ["x", 9], "active_start": "25:99", "sound": "false"}
c = config.sanitize(bad)
check("short_min 拉回范围内", c["short_min"] == 1, c["short_min"])
check("long_min 变成 short 的整数倍", c["long_min"] % c["short_min"] == 0, c["long_min"])
check("toast_seconds 被夹住", c["toast_seconds"] == 60, c["toast_seconds"])
check("非法 workdays 回落默认", c["workdays"] == [1, 2, 3, 4, 5], c["workdays"])
check("非法时间回落默认", c["active_start"] == config.DEFAULTS["active_start"], c["active_start"])
check("字符串 false 解析成 False", c["sound"] is False, c["sound"])
check("老配置缺新字段也能补上", c["respect_dnd"] is False, c.get("respect_dnd"))

# ------------------------------------------------------------------
print("[10] 打包形态识别")
check("源码运行不算单文件", config._is_onefile() is False)
real = config._is_onefile


class FakeSys(object):
    frozen = True
    _MEIPASS = r"C:\Users\x\AppData\Local\Temp\_MEI123456"
    executable = r"D:\HealthReminder\健康提醒.exe"


config.sys = FakeSys
check("单文件模式识别正确", config._is_onefile() is True)
config.sys = sys
check("恢复正常", config._is_onefile() is False)

print("")
if FAILED:
    print("失败 %d 项：%s" % (len(FAILED), FAILED))
    sys.exit(1)
print("全部通过")

print("[11] 中英文文案完整性")
from hr import i18n as i18n_mod
zh_keys = set(i18n_mod.ZH_TABLE)
en_keys = set(i18n_mod.EN_TABLE)
check("中英文 key 数量一致", zh_keys == en_keys, sorted(zh_keys ^ en_keys))
check("动作库都是 8 条", len(i18n_mod.ACTIONS["zh"]) == len(i18n_mod.ACTIONS["en"]) == 8)
i18n_mod.set_language("en")
check("英文取到英文", i18n_mod.t("menu.quit") == "Quit", i18n_mod.t("menu.quit"))
check("英文格式化正常", i18n_mod.t("tip.next", 9, 30) == "Next reminder in 9 min 30 s", i18n_mod.t("tip.next", 9, 30))
i18n_mod.set_language("zh")
check("切回中文正常", i18n_mod.t("menu.quit") == "退出", i18n_mod.t("menu.quit"))
check("非法语言回落系统", i18n_mod.set_language("xx") in (True, False))

print("[12] 非生效时段还要等多久")
i18n_mod.set_language("zh")
import hr.app as _app
from hr import config as _cfgmod


class _Shell(object):
    """只借两个纯函数用，不启动界面。"""
    cfg = _cfgmod.sanitize({})
    _in_range = staticmethod(_app.App._in_range)
    _next_active = _app.App._next_active
    _when_label = _app.App._when_label


def _epoch(y, mo, d, h, mi):
    return real_time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))


def _na_min(y, mo, d, h, mi):
    return sh._next_active(_epoch(y, mo, d, h, mi))[0]


sh = _Shell()
check("周一 10:00 在时段内 -> 0", _na_min(2026, 11, 30, 10, 0) == 0,
      sh._next_active(_epoch(2026, 11, 30, 10, 0)))
check("周一 07:30 -> 还有 30 分", _na_min(2026, 11, 30, 7, 30) == 30,
      sh._next_active(_epoch(2026, 11, 30, 7, 30)))
check("周日 16:43 -> 明天 08:00 共 917 分", _na_min(2026, 11, 29, 16, 43) == 917,
      sh._next_active(_epoch(2026, 11, 29, 16, 43)))
check("周五 23:00 -> 周一 08:00 共 3420 分", _na_min(2026, 12, 4, 23, 0) == 3420,
      sh._next_active(_epoch(2026, 12, 4, 23, 0)))
check("周日算出的时间点标签 = 明天 08:00",
      sh._when_label(_epoch(2026, 11, 30, 8, 0), _epoch(2026, 11, 29, 16, 43)) == "明天 08:00",
      sh._when_label(_epoch(2026, 11, 30, 8, 0), _epoch(2026, 11, 29, 16, 43)))
check("周五算出的时间点标签 = 周一 08:00",
      sh._when_label(_epoch(2026, 12, 7, 8, 0), _epoch(2026, 12, 4, 23, 0)) == "周一 08:00",
      sh._when_label(_epoch(2026, 12, 7, 8, 0), _epoch(2026, 12, 4, 23, 0)))
check("当天算出的时间点标签 = 今天 08:00",
      sh._when_label(_epoch(2026, 11, 30, 8, 0), _epoch(2026, 11, 30, 7, 30)) == "今天 08:00",
      sh._when_label(_epoch(2026, 11, 30, 8, 0), _epoch(2026, 11, 30, 7, 30)))

print("[13] 喝水提醒")
class _WaterShell(object):
    cfg = _cfgmod.sanitize({})
    water_counter = 0.0
    last_fire = 0.0
    fired = 0
    _check_water = _app.App._check_water

    def _fire_water(self):
        self.fired += 1


w = _WaterShell()
check("喝水默认开启且间隔 60 分",
      _cfgmod.DEFAULTS["water_enabled"] and _cfgmod.DEFAULTS["water_min"] == 60)
check("给水间隔填 999 会被纠正到 240",
      _cfgmod.sanitize({"water_min": 999})["water_min"] == 240)
w.cfg["water_enabled"] = True
w.cfg["water_min"] = 60
w.water_counter = 59 * 60 + 59
w._check_water(START)
check("59 分 59 秒不弹喝水", w.fired == 0, w.fired)
w.water_counter = 60 * 60
w._check_water(START)
check("满 60 分弹一次喝水", w.fired == 1, w.fired)
check("弹完计数器归零", w.water_counter == 0.0, w.water_counter)
w.cfg["water_enabled"] = False
w.water_counter = 120 * 60
w._check_water(START)
check("关掉喝水提醒后不弹", w.fired == 1, w.fired)

print("[14] 自定义提醒")
class _CustomShell(object):
    cfg = _cfgmod.sanitize({})
    custom_counter = 0.0
    last_fire = 0.0
    fired = []
    _check_custom = _app.App._check_custom

    def _fire_custom(self):
        self.fired.append(1)


cu = _CustomShell()
cu.cfg["custom_enabled"] = False
cu.custom_counter = 99999
cu._check_custom(START)
check("关掉自定义提醒后不弹", len(cu.fired) == 0, len(cu.fired))
cu.cfg["custom_enabled"] = True
cu.cfg["custom_min"] = 45
cu.custom_counter = 45 * 60 - 1
cu._check_custom(START)
check("44 分 59 秒不弹", len(cu.fired) == 0, len(cu.fired))
cu.custom_counter = 45 * 60
cu._check_custom(START)
check("满 45 分弹一次", len(cu.fired) == 1, len(cu.fired))
check("弹完计数器归零", cu.custom_counter == 0.0, cu.custom_counter)
check("默认是普通提醒", _cfgmod.DEFAULTS["custom_type"] == "normal")
check("非法类型回落 normal",
      _cfgmod.sanitize({"custom_type": "x"})["custom_type"] == "normal")
check("标题超长会被截断",
      len(_cfgmod.sanitize({"custom_title": "长" * 80})["custom_title"]) == 40)
check("间隔越界会被纠正",
      _cfgmod.sanitize({"custom_min": 9999})["custom_min"] == 720,
      _cfgmod.sanitize({"custom_min": 9999})["custom_min"])

print("")
if FAILED:
    print("失败 %d 项：%s" % (len(FAILED), FAILED))
    sys.exit(1)
print("全部通过")
