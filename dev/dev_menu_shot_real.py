# -*- coding: utf-8 -*-
"""实机菜单截图：直接把 App 的右键菜单打开，截真实卡片。

和 dev_menu_status.py 的区别：这里走的是 App._menu_items()，也就是说
状态行文字、菜单项、宽度都是从真实状态算出来的，改完文案用它验收。

用法：python dev/dev_menu_shot_real.py [zh|en] [night|counting|paused]
"""
import os
import sys
import time as real_time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from PIL import ImageGrab

import hr.app as appmod
from hr import config, i18n, winapi

lang = sys.argv[1] if len(sys.argv) > 1 else "zh"
mode = sys.argv[2] if len(sys.argv) > 2 else "night"

i18n.set_language(lang)
winapi.set_dpi_aware()
winapi.is_locked = lambda: False
winapi.idle_seconds = lambda: 0.0

TONIGHT = real_time.mktime((2026, 11, 9, 22, 40, 0, 0, 0, -1))


class FakeTime(object):
    cur = TONIGHT

    def time(self):
        return FakeTime.cur

    def localtime(self, ts=None):
        return real_time.localtime(FakeTime.cur if ts is None else ts)

    def strftime(self, fmt, ts=None):
        return real_time.strftime(fmt, FakeTime.cur if ts is None else ts)


appmod.time = FakeTime()
config._cfg_path = os.path.join(os.environ.get("TEMP", "."), "hr_menushot.json")


class Rec(object):
    def show(self, *a, **k):
        pass

    def close(self):
        pass


a = appmod.App([])
i18n.set_language(lang)
a.toast = Rec()
a._beep = lambda: None
a.armed_at = 0

if mode == "counting":
    FakeTime.cur = real_time.mktime((2026, 11, 10, 10, 0, 0, 0, 0, -1))
    a.counting, a.reason = True, "reason.normal"
elif mode == "paused":
    a.paused = True
else:
    a.counting, a.reason = False, "reason.offhours"

a.open_menu()
m = a._tray_menu
m.win.attributes("-topmost", True)
m.win.lift()


def shoot():
    m.win.update()
    x, y = m.win.winfo_rootx(), m.win.winfo_rooty()
    im = ImageGrab.grab(bbox=(x - 10, y - 10, x + m.w + 10, y + m.h + 10))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs",
                       "menu-real-%s.png" % mode)
    im.save(out)
    print("saved", out, im.size, "status=", a._menu_status())
    a._close_menu()
    a.root.quit()


a.root.after(700, shoot)
a.root.mainloop()
