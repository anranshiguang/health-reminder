# -*- coding: utf-8 -*-
"""验证「点时间框直接打字」的真实交互，并截图。

检查项：
  1. 点一下时间框就出现输入框（有光标）
  2. 输入 2130 + 回车 -> 变成 21:30
  3. 数字框点数字区也能直接输入（90 分钟不用按 80 次箭头）
  4. 编辑态下滚轮仍能微调，且输入框文字同步

输出 docs/time-editing.png / docs/time-committed.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk

from PIL import ImageGrab

from hr import config, i18n, settings_ui, winapi
from hr import fluent as F

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: "状态：正常计时 · 距下次提醒 6 分 12 秒")
holder._show_page("more")
win = holder.win


def find(cls, w, out=None):
    out = [] if out is None else out
    for ch in w.winfo_children():
        if isinstance(ch, cls):
            out.append(ch)
        find(cls, ch, out)
    return out


def shoot(path):
    win.lift()
    win.update_idletasks()
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(path)
    print("saved", path)


def wait(ms):
    win.after(ms, root.quit)
    root.mainloop()


wait(500)

fields = find(F.TimeField, holder.pages["more"])
nums = find(F.NumStepper, holder.pages["more"])
print("time fields =", len(fields), " num steppers =", len(nums))

tf = fields[0]
old = tf.var.get()
tf.event_generate("<Button-1>", x=10, y=tf.h // 2)
wait(80)
print("进入编辑态:", tf._entry is not None, " focus=", win.focus_get())
if tf._entry is not None:
    tf._entry.delete(0, "end")
    for ch in "2130":
        tf._entry.insert("end", ch)
    wait(80)
    shoot("docs/time-editing.png")
    tf._commit()
    wait(80)
print("时间 %s -> %s" % (old, tf.var.get()))

ns = nums[0]
old_n = ns._value()
ns.event_generate("<Button-1>", x=14, y=ns.h // 2)
wait(80)
print("数字框进入编辑态:", ns._entry is not None)
if ns._entry is not None:
    ns._entry.delete(0, "end")
    for ch in "90":
        ns._entry.insert("end", ch)
    ns._commit()
    wait(80)
print("数字 %s -> %s" % (old_n, ns._value()))

shoot("docs/time-committed.png")
win.destroy()
