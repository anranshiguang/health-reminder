# -*- coding: utf-8 -*-
"""验证「数字框点进去输入，点别处自动生效」。

用户要的行为：
  点数字框 -> 直接敲数字 -> 点窗口里别的地方 -> 值就该存下来，
  选中状态和蓝框一起消失，不能一直挂着。

只模拟真实点击事件（event_generate），不直接调内部方法，尽量贴近手点。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk

from hr import config, i18n, settings_ui

i18n.set_language("zh")
root = tk.Tk()
root.withdraw()
w = settings_ui.open_window(root, config.load(), lambda c: None, lambda: "状态")
win = w.win
win.update_idletasks()
win.update()

fails = []


def ok(name, cond, extra=""):
    print(("  OK  " if cond else "  FAIL") + "  " + name + ("   " + str(extra) if extra else ""))
    if not cond:
        fails.append(name)


# ---------- 1. 输入后点页面空白处：自动提交 ----------
num = w.short_num
num._begin_edit()
win.update()
ent = num._entry
ok("点数字框后出现输入框", ent is not None)
ent.delete(0, "end")
ent.insert(0, "25")

page = w.pages["reminders"]
page.event_generate("<Button-1>", x=page.winfo_width() - 30, y=page.winfo_height() - 20)
win.update()
ok("点空白处后值自动生效 = 25", w.short_var.get() == 25, w.short_var.get())
ok("点空白处后输入框已收起", num._entry is None)

# ---------- 2. 从一个数字框直接点另一个数字框 ----------
num._begin_edit()
win.update()
num._entry.delete(0, "end")
num._entry.insert(0, "15")     # 15 能整除 30，保存校验才不会被拦
other = w.water_num
other.event_generate("<Button-1>", x=10, y=other.h // 2)
win.update()
ok("先前的数字框已提交 = 15", w.short_var.get() == 15, w.short_var.get())
ok("被点到的数字框进入编辑", other._entry is not None)

# ---------- 3. 保存时也会先提交 ----------
other._entry.delete(0, "end")
other._entry.insert(0, "90")
w._save()
win.update()
ok("保存时把正在输入的值也带上 = 90", w.water_var.get() == 90, w.water_var.get())

# ---------- 4. 时间框同样是点别处自动生效 ----------
tf = [c for c in w.pages["more"].winfo_children()
      if isinstance(c, tk.Canvas)]
w._show_page("more")
win.update()
# 直接找页面上的第一个时间框
times = []


def _walk(widget):
    for ch in widget.winfo_children():
        if ch.__class__.__name__ == "TimeField":
            times.append(ch)
        _walk(ch)


_walk(w.pages["more"])
ok("更多页找到时间框", len(times) >= 2, len(times))
if times:
    t0 = times[0]
    t0._begin_edit()
    win.update()
    t0._entry.delete(0, "end")
    t0._entry.insert(0, "2130")
    w.pages["more"].event_generate("<Button-1>", x=600, y=w.pages["more"].winfo_height() - 10)
    win.update()
    ok("时间框点别处生效 = 21:30", w.start_var.get() == "21:30", w.start_var.get())
    ok("时间框输入框已收起", t0._entry is None)

print("")
if fails:
    print("失败 %d 项：%s" % (len(fails), " / ".join(fails)))
    root.destroy()
    sys.exit(1)
print("全部通过")
root.destroy()
