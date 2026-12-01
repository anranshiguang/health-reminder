# -*- coding: utf-8 -*-
"""24 小时假时钟浸泡：从周一 00:00 跑到 24:00，验证「该弹的弹、不该弹的一句不弹」。

检查项：
  1. 全程 86400 步不抛异常
  2. 生效时段（08:00-22:00）之外一次都不弹
  3. 午休（12:00-13:30）开启时，这段时间一次都不弹
  4. 相邻两次提醒间隔不小于短提醒间隔（不会连发）
  5. 长提醒、喝水提醒都按预期出现
  6. 弹窗数量在合理范围（不是多到骚扰，也不是一次都没有）
"""
import os
import sys
import time as real_time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import hr.app as appmod
from hr import config, winapi

START = real_time.mktime((2026, 11, 9, 0, 0, 0, 0, 0, -1))   # 周一 00:00
SHORT, LONG = 10, 30
ACT_S, ACT_E = 8 * 60, 22 * 60
LUNCH_S, LUNCH_E = 12 * 60, 13 * 60 + 30
FAILED = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name +
          (("  -> " + str(extra)) if not cond else ""))
    if not cond:
        FAILED.append(name)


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
        self.events.append((FakeTime.cur, kind))

    def close(self):
        pass


appmod.time = FakeTime()
winapi.is_locked = lambda: False
winapi.idle_seconds = lambda: 0.0
config._cfg_path = os.path.join(os.environ.get("TEMP", "."), "hr_soak_ignore.json")

a = appmod.App([])
a.cfg = config.sanitize(dict(
    config.DEFAULTS, short_min=SHORT, long_min=LONG,
    active_start="08:00", active_end="22:00",
    lunch_enabled=True, lunch_start="12:00", lunch_end="13:30",
    water_enabled=True, water_min=60,
    workdays=[1, 2, 3, 4, 5, 6, 7],
))
a.armed_at = 0
rec = Recorder()
a.toast = rec
a._beep = lambda: None

err = None
try:
    for sec in range(1, 86401):
        FakeTime.cur = START + sec
        a._last_tick = FakeTime.cur - 1
        a._step()
except Exception as e:
    import traceback
    traceback.print_exc()
    err = repr(e)

check("86400 步无异常", err is None, err)

def mins(ts):
    lt = real_time.localtime(ts)
    return lt.tm_hour * 60 + lt.tm_min


events = [(mins(t), k) for t, k in rec.events]
short = [m for m, k in events if k == "short"]
long_ = [m for m, k in events if k == "long"]
water = [m for m, k in events if k == "water"]
print("     共 %d 条：短 %d / 长 %d / 喝水 %d"
      % (len(events), len(short), len(long_), len(water)))

outside = [m for m, k in events if m < ACT_S or m >= ACT_E]
check("生效时段外 0 条（含凌晨 0-8 点、22 点后）", not outside, outside[:5])
in_lunch = [m for m, k in events if LUNCH_S <= m < LUNCH_E]
check("午休时段 0 条（12:00-13:30）", not in_lunch, in_lunch[:5])
check("开工前不弹（08:00 之前）", not [m for m in short if m < ACT_S])
check("开启时段内确实有提醒（>=60 条）", len(events) >= 60, len(events))
check("没有多到骚扰（<=200 条）", len(events) <= 200, len(events))

gaps = [b - a2 for a2, b in zip(short[:-1], short[1:]) if b - a2 < 60]
check("短提醒最小间隔 >= 短间隔设定", all(g >= SHORT for g in gaps),
      [g for g in gaps if g < SHORT][:5])
check("长提醒出现了（>=20 次）", len(long_) >= 20, len(long_))
check("喝水提醒每小时一次（约 %d 次）" % 14,
      len(water) in range(11, 18), len(water))
first = events[0] if events else None
print("     第一条：%02d:%02d [%s]" % (first[0] // 60, first[0] % 60, first[1]) if first else "     无事件")
check("第一条落在开工后第一小时内", bool(first) and ACT_S <= first[0] <= ACT_S + 60, first)

print()
if FAILED:
    print("有 %d 项没通过" % len(FAILED))
    sys.exit(1)
print("24 小时浸泡通过")
