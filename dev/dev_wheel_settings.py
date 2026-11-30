# -*- coding: utf-8 -*-
"""在真实设置窗口里用真实鼠标滚轮试每一个数字框。"""
import ctypes
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk

from hr import config, i18n, settings_ui, winapi
from hr import fluent as F

winapi.set_dpi_aware()
i18n.set_language("zh")

tmp = tempfile.mkdtemp()
config._cfg_path = os.path.join(tmp, "config.json")

user32 = ctypes.windll.user32
MOUSEEVENTF_WHEEL = 0x0800

root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None, lambda: "状态")
win = holder.win
win.attributes("-topmost", True)
win.lift()
win.focus_force()
time.sleep(0.6)


def pump(s=0.2):
    end = time.time() + s
    while time.time() < end:
        root.update()
        time.sleep(0.005)


pump(0.5)


def wheel_at(w, ticks=1):
    x = w.winfo_rootx() + min(w.winfo_width() - 8, max(10, w.winfo_width() // 3))
    y = w.winfo_rooty() + w.winfo_height() // 2
    user32.SetCursorPos(int(x), int(y))
    pump(0.12)
    user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, 120 * ticks, 0)
    pump(0.15)


def collect(w, cls, out):
    for ch in w.winfo_children():
        if isinstance(ch, cls):
            out.append(ch)
        collect(ch, cls, out)


ok = True
for page_key in ("reminders", "more"):
    holder._show_page(page_key)
    pump(0.35)
    steppers, fields = [], []
    collect(holder.pages[page_key], F.NumStepper, steppers)
    collect(holder.pages[page_key], F.TimeField, fields)
    print("== 页面 %s：数字框 %d 个，时间框 %d 个" % (page_key, len(steppers), len(fields)))
    for s in steppers:
        if not s.winfo_ismapped() or not s._enabled:
            continue
        before = s._value()
        wheel_at(s)
        print("   数字框 %-6s -> %-6s  (mapped=%s enabled=%s)"
              % (before, s._value(), s.winfo_ismapped(), s._enabled))
        if s._value() == before:
            ok = False
    for t in fields[:2]:
        if not t.winfo_ismapped():
            continue
        before = str(t.var.get())
        wheel_at(t)
        print("   时间框 %-6s -> %-6s" % (before, t.var.get()))
        if str(t.var.get()) == before:
            ok = False

print("\n" + ("全部通过" if ok else "有失败项"))
holder.close()
pump(0.2)
root.destroy()
