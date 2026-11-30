# -*- coding: utf-8 -*-
"""用假时钟跑 1 小时，验证 10/30 分钟的触发节奏。"""
import os
import sys
import time as real_time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import hr.app as appmod
from hr import winapi

START = real_time.mktime((2026, 11, 11, 10, 0, 0, 0, 0, -1))  # 周三 10:00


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
        self.events.append((int(FakeTime.cur - START), kind, title, sub))

    def close(self):
        pass


appmod.time = FakeTime()
winapi.is_locked = lambda: False
winapi.idle_seconds = lambda: 0.0

a = appmod.App([])
a.armed_at = 0
rec = Recorder()
a.toast = rec
a._beep = lambda: None

for sec in range(1, 3601):
    FakeTime.cur = START + sec
    a._last_tick = FakeTime.cur - 1
    a._step()

print("事件时间（秒 -> 类型/文案）:")
for t, kind, title, sub in rec.events:
    print("  %5d s  [%s]  %s | %s" % (t, kind, title, sub))
print("总计 %d 次；长提醒 %d 次" % (len(rec.events), sum(1 for e in rec.events if e[1] == "long")))
