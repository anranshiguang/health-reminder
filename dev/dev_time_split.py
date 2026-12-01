# -*- coding: utf-8 -*-
"""时间框「时/分两块」交互测试 + 截图。

检查：
  1. 点左边 → 只选中小时，Entry 只覆盖小时那块
  2. 输入 21 回车 → 21:30（分钟不动）
  3. 点右边 → 只选中分钟，输入 45 回车 → 21:45
  4. 滚轮在小时块上 → ±1 小时；在分钟块上 → ±5 分钟
  5. Tab 从小时跳到分钟
"""
import os
import sys
import tkinter as tk
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab

from hr import config, i18n, settings_ui, winapi
from hr import fluent as F

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: "状态")
holder._show_page("more")
win = holder.win
FAIL = []


def check(cond, msg):
    print(("  OK  " if cond else " FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def find(cls, w, out=None):
    out = [] if out is None else out
    for ch in w.winfo_children():
        if isinstance(ch, cls):
            out.append(ch)
        find(cls, ch, out)
    return out


def wait(ms):
    win.after(ms, root.quit)
    root.mainloop()


def shoot(path, box=None):
    win.lift()
    win.update_idletasks()
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    im = ImageGrab.grab(bbox=(x + (box[0] if box else 0),
                              y + (box[1] if box else 0),
                              x + (box[2] if box else w),
                              y + (box[3] if box else h)))
    im.save(path)
    print("saved", path, im.size)


wait(600)
fields = find(F.TimeField, holder.pages["more"])
check(len(fields) >= 2, "找到时间框 %d 个" % len(fields))
tf = fields[0]
tf.var.set("13:30")
wait(60)
check(tf.winfo_width() < 90, "时间框变窄了：%dpx（原来 104）" % tf.winfo_width())

xs = tf._seg_x()
print("段位置：h=%d m=%d 宽=%d" % (xs["h"], xs["m"], tf.SEG_W))

# 1) 点小时那块
tf.event_generate("<Button-1>", x=xs["h"] + 8, y=tf.h // 2)
wait(120)
check(tf.part == "h", "点左边 → 选中小时（part=%s）" % tf.part)
check(tf._entry is not None, "就地出现输入框")
if tf._entry is not None:
    check(tf._entry.place_info().get("x") == str(xs["h"]),
          "输入框只盖住小时那块（x=%s）" % tf._entry.place_info().get("x"))
    check(tf._entry.get() == "13", "输入框里只有小时：%s" % tf._entry.get())
    shoot("docs/time-split-h.png")
    tf._entry.delete(0, "end")
    tf._entry.insert(0, "21")
    tf._commit()
    wait(100)
check(tf.var.get() == "21:30", "改成 21 后 = %s（分钟没被动）" % tf.var.get())

# 2) 点分钟那块
tf.event_generate("<Button-1>", x=xs["m"] + 8, y=tf.h // 2)
wait(120)
check(tf.part == "m", "点右边 → 选中分钟（part=%s）" % tf.part)
if tf._entry is not None:
    check(tf._entry.get() == "30", "输入框里只有分钟：%s" % tf._entry.get())
    tf._entry.delete(0, "end")
    tf._entry.insert(0, "45")
    tf._commit()
    wait(100)
check(tf.var.get() == "21:45", "改成 45 后 = %s" % tf.var.get())

# 3) 滚轮：选中小时时 ±1 小时
tf.part = "h"
tf.event_generate("<Button-1>", x=xs["h"] + 8, y=tf.h // 2)
wait(80)
tf._commit()
tf.part = "h"
tf._wheel(SimpleNamespace(delta=120, state=0))
wait(80)
check(tf.var.get() == "22:45", "小时滚轮 +1 → %s" % tf.var.get())
tf._wheel(SimpleNamespace(delta=-120, state=0))
wait(60)
check(tf.var.get() == "21:45", "小时滚轮 -1 → %s" % tf.var.get())

# 4) 滚轮：选中分钟时 ±5
tf.part = "m"
tf._wheel(SimpleNamespace(delta=120, state=0))
wait(80)
check(tf.var.get() == "21:50", "分钟滚轮 +5 → %s" % tf.var.get())
shoot("docs/time-split-m.png")

# 5) Tab 从小时跳分钟
tf.part = None
tf._begin_edit("h")
wait(120)
tab_part = None
if tf._entry is not None:
    tf._entry.event_generate("<Tab>")
    wait(200)
    tab_part = tf._editing
check(tab_part == "m", "Tab 跳到分钟（现在是 %s）" % tab_part)
if tf._entry is not None:
    tf._commit()
wait(80)

win.destroy()
print("\n%s" % ("全部通过" if not FAIL else "有 %d 项失败" % len(FAIL)))
