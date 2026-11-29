# -*- coding: utf-8 -*-
"""自绘控件的交互自检：直接调处理函数，验证逻辑（不依赖窗口映射）。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from hr import i18n
from hr.settings_ui import _NumBox, _TimeBox, _Check, _prep_font

root = tk.Tk()
root.withdraw()
_prep_font()
i18n.set_language("zh")

bad = []


def ok(name, cond, got=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  -> " + str(got)) if not cond else ""))
    if not cond:
        bad.append(name)


class Evt(object):
    """假的鼠标事件，字段和 Tk 给的一样。"""
    def __init__(self, x, y, delta=0, state=0):
        self.x, self.y, self.delta, self.state = x, y, delta, state


# ---------- 数字框 ----------
v = tk.IntVar(value=10)
n = _NumBox(root, v, 1, 180)
n._click(Evt(x=45, y=5))            # 上半 = +1
ok("数字框点上半 +1", v.get() == 11, v.get())
n._click(Evt(x=45, y=17))           # 下半 = -1
ok("数字框点下半 -1", v.get() == 10, v.get())
n._wheel(Evt(x=45, y=10, delta=120))
ok("数字框滚轮 +1", v.get() == 11, v.get())
v.set(180)
n._wheel(Evt(x=45, y=10, delta=120))
ok("数字框到上限不超", v.get() == 180, v.get())
v.set(1)
n._wheel(Evt(x=45, y=10, delta=-120))
ok("数字框到下限不低", v.get() == 1, v.get())

# ---------- 时间框 ----------
tv = tk.StringVar(value="09:00")
t = _TimeBox(root, tv)
t._click(Evt(x=15, y=10))           # 点左半 = 时
ok("点时半选中时", t.part == "h", t.part)
t._wheel(Evt(x=15, y=10, delta=120))
ok("时滚轮 +1 小时", tv.get() == "10:00", tv.get())
t._wheel(Evt(x=15, y=10, delta=-120))
ok("时滚轮 -1 小时", tv.get() == "09:00", tv.get())

t._click(Evt(x=48, y=10))           # 点右半 = 分
ok("点分半选中分", t.part == "m", t.part)
t._wheel(Evt(x=48, y=10, delta=120))
ok("分滚轮 +5 分钟", tv.get() == "09:05", tv.get())
t._wheel(Evt(x=48, y=10, delta=-120))
ok("分滚轮 -5 分钟", tv.get() == "09:00", tv.get())

tv.set("23:55")
t._wheel(Evt(x=48, y=10, delta=120))
ok("分钟进位到 00", tv.get() == "23:00", tv.get())
tv.set("23:00")
t._click(Evt(x=15, y=10))
t._wheel(Evt(x=15, y=10, delta=120))
ok("小时进位到 00", tv.get() == "00:00", tv.get())

t.part = "h"
t._touch()
ok("操作后处于选中态", t.part == "h", t.part)


def check_idle():
    ok("3 秒无操作自动取消选中", t.part is None, t.part)

    # ---------- 复选框 ----------
    bv = tk.BooleanVar(value=False)
    c = _Check(root, "测试", bv)
    c._toggle(None)
    ok("点文字切换勾选", bv.get() is True, bv.get())
    c._toggle(None)
    ok("再点取消勾选", bv.get() is False, bv.get())

    print("\n%s" % ("全部通过" if not bad else "失败: " + ", ".join(bad)))
    root.destroy()
    sys.exit(1 if bad else 0)


root.after(3300, check_idle)
root.mainloop()
