# -*- coding: utf-8 -*-
"""托盘菜单状态行文案检查：六种状态下那行字有多长、会不会把菜单撑宽。

菜单宽度 = max(状态行, 菜单项)，所以这里除了文案，也把「菜单项最宽那一行」
的实测宽度算出来对比：状态行不能超过它，否则卡片又会被顶宽。
"""
import os
import sys
import time as real_time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from tkinter import font as tkfont

import hr.app as appmod
from hr import config, i18n, menu, winapi

i18n.set_language(sys.argv[1] if len(sys.argv) > 1 else "zh")
winapi.set_dpi_aware()
winapi.is_locked = lambda: False
winapi.idle_seconds = lambda: 0.0

# 周一 23:10：早就过了 22:00 的收工时间，下次是周二 08:00
START = real_time.mktime((2026, 11, 9, 23, 10, 0, 0, 0, -1))


class FakeTime(object):
    cur = START

    def time(self):
        return FakeTime.cur

    def localtime(self, ts=None):
        return real_time.localtime(FakeTime.cur if ts is None else ts)


appmod.time = FakeTime()
config._cfg_path = os.path.join(os.environ.get("TEMP", "."), "hr_menustat.json")


class Rec(object):
    def show(self, *a, **k):
        pass

    def close(self):
        pass


a = appmod.App([])
# App 会按配置里的 language 重置一次语言，这里再设回来
i18n.set_language(sys.argv[1] if len(sys.argv) > 1 else "zh")
a.toast = Rec()
a._beep = lambda: None
a.armed_at = 0

root = tk.Tk()
root.withdraw()
f_item = tkfont.Font(root=root, family=i18n.font(), size=12)
item_w = max(f_item.measure(t) for t in (i18n.t("menu.test"), i18n.t("menu.pause"),
                                         i18n.t("menu.focus"),
                                         i18n.t("menu.settings"),
                                         i18n.t("menu.quit")))
f_stat = tkfont.Font(root=root, family=i18n.font(), size=12)
print("菜单项最宽一行：%d px（%s）" % (item_w, i18n.t("menu.focus")))

cases = []


def add(name, **kw):
    for k, v in kw.items():
        setattr(a, k, v)
    txt = a._menu_status()
    w = f_stat.measure(txt)
    cases.append((name, txt, w))


# 1) 夜里 23:10，下次是明天 08:00
a.counting = False
a.reason = "reason.offhours"
add("夜间（明天）")
# 2) 早上 07:20，还有 40 分钟上班
FakeTime.cur = real_time.mktime((2026, 11, 10, 7, 20, 0, 0, 0, -1))
add("上班前 40 分")
# 3) 周五 23:10，下次是下周一
FakeTime.cur = real_time.mktime((2026, 11, 13, 23, 10, 0, 0, 0, -1))
add("周五夜里")
# 4) 计时中，还剩 12 分
FakeTime.cur = real_time.mktime((2026, 11, 10, 10, 0, 0, 0, 0, -1))
a.counting = True
a.reason = "reason.normal"
a.counter = 0.0
a.k = 0
add("计时中")
# 5) 暂停
a.paused = True
add("已暂停")
a.paused = False
# 6) 专注中
a.focus_until = FakeTime.cur + 42 * 60
add("专注中")

print("")
bad = 0
for name, txt, w in cases:
    flag = "OK  " if w <= item_w else "WIDE"
    if w > item_w:
        bad += 1
    print("  %s %-12s %3d px  %s" % (flag, name, w, txt))
print("")
print("状态行超过菜单项宽度的：%d 条" % bad)
root.destroy()
