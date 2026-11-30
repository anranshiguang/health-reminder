# -*- coding: utf-8 -*-
"""自绘控件的交互自检：直接调处理函数，验证逻辑（不依赖窗口映射）。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from hr import i18n
from hr import fluent as F

root = tk.Tk()
root.withdraw()
i18n.set_language("zh")

bad = []


def ok(name, cond, got=""):
    print(("  OK   " if cond else "  FAIL ") + name +
          (("  -> " + str(got)) if not cond else ""))
    if not cond:
        bad.append(name)


class Evt(object):
    def __init__(self, x, y, delta=0, state=0, button=1):
        self.x, self.y, self.delta, self.state, self.button = x, y, delta, state, button


# ---------- 数字选择器 ----------
v = tk.IntVar(value=10)
n = F.NumStepper(root, v, 1, 180)
n._step(1)
ok("数字框 +1", v.get() == 11, v.get())
n._step(-1)
ok("数字框 -1", v.get() == 10, v.get())
n._wheel(Evt(0, 0, delta=120))
ok("数字框滚轮 +1", v.get() == 11, v.get())
v.set(180)
n._wheel(Evt(0, 0, delta=120))
ok("数字框到上限不超", v.get() == 180, v.get())
v.set(1)
n._wheel(Evt(0, 0, delta=-120))
ok("数字框到下限不低", v.get() == 1, v.get())

# ---------- 时间框 ----------
tv = tk.StringVar(value="09:00")
t = F.TimeField(root, tv)
t._click(Evt(15, 10))                # 点左半 = 时
ok("点时半选中时", t.part == "h", t.part)
t._wheel(Evt(15, 10, delta=120))
ok("时滚轮 +1 小时", tv.get() == "10:00", tv.get())
t._wheel(Evt(15, 10, delta=-120))
ok("时滚轮 -1 小时", tv.get() == "09:00", tv.get())
t._click(Evt(70, 10))                # 点右半 = 分
ok("点分半选中分", t.part == "m", t.part)
t._wheel(Evt(70, 10, delta=120))
ok("分滚轮 +5 分钟", tv.get() == "09:05", tv.get())
t._wheel(Evt(70, 10, delta=-120))
ok("分滚轮 -5 分钟", tv.get() == "09:00", tv.get())

# ---------- 开关 ----------
bv = tk.BooleanVar(value=False)
tg = F.Toggle(root, bv)
tg._toggle(None)
ok("开关点一下打开", bv.get() is True, bv.get())
tg._toggle(None)
ok("开关再点关闭", bv.get() is False, bv.get())

# ---------- 音量 ----------
vv = tk.IntVar(value=2)
sl = F.VolumeSlider(root, vv)
sl._set_from_x(8)                     # 拖到最左 = 0
ok("音量拖最左为 0", vv.get() == 0, vv.get())
sl._set_from_x(132)                   # 拖到最右 = 3
ok("音量拖最右为 3", vv.get() == 3, vv.get())

# ---------- 数字框键盘输入 ----------
ev = tk.IntVar(value=10)
ne = F.NumStepper(root, ev, 1, 180, suffix="分钟")
ne._begin_edit()
ent = ne._entry
ok("数字框能进入输入态", ent is not None)
if ent is not None:
    ent.delete(0, "end")
    ent.insert(0, "12a3")
    # Tk 绑定 <KeyRelease> 时传进来的是 Event：这里传个假对象，签名写错就炸
    ne._filter(Evt(0, 0))
    ok("输入里非数字被过滤", ent.get() == "123", ent.get())
    ne._commit()
    ok("输入 123 生效", ev.get() == 123, ev.get())
    ok("确认后输入框销毁", ne._entry is None)

ne._begin_edit()
if ne._entry is not None:
    ne._entry.delete(0, "end")
    ne._entry.insert(0, "999")
    ne._filter(Evt(0, 0))
    ne._commit()
    ok("超上限被压到 180", ev.get() == 180, ev.get())

# ---------- 星期 ----------
dvs = {d: tk.BooleanVar(value=d in (1, 2, 3)) for d in range(1, 8)}
wp = F.WeekPicker(root, dvs)
sel = [d for d, x in dvs.items() if x.get()]
ok("星期默认选中一二三", sel == [1, 2, 3], sel)
wp._click(Evt(260, 10))               # 点最后一个（周日）：280/7=40，第七格 240~280
ok("点周日加上去", dvs[7].get() is True, dvs[7].get())

print("\n%s" % ("全部通过" if not bad else "失败: " + ", ".join(bad)))
root.destroy()
sys.exit(1 if bad else 0)
