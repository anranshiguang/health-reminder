# -*- coding: utf-8 -*-
"""诊断：点击数字框 / 时间框后，焦点落在谁身上、卡片边框用的什么颜色。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from hr import config, i18n, settings_ui, winapi

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: "状态")
win = holder.win
win.update_idletasks()


def dump(tag):
    print("\n=== %s ===" % tag)
    f = win.focus_get()
    print("focus_get:", f)
    print("focus_displayof:", win.focus_displayof())
    for w in win.winfo_children():
        for c in w.winfo_children():
            try:
                if str(c.cget("highlightthickness")) not in ("0",):
                    print("  frame hl:", c.winfo_class(),
                          "hlbg=", c.cget("highlightbackground"),
                          "hlcolor=", c.cget("highlightcolor"),
                          "takefocus=", c.cget("takefocus"))
            except Exception:
                pass


dump("打开后")

# 找停止卡片里的数字框 Entry（toast_var），模拟点击
holder.toast_var.set(8)
ent = None
for w in win.winfo_children():
    for c in w.winfo_children():
        for cc in c.winfo_children():
            pass

# 直接遍历所有 Entry
entries = []


def walk(w):
    for c in w.winfo_children():
        if c.winfo_class() == "Entry":
            entries.append(c)
        walk(c)


walk(win)
print("\n发现 Entry 个数:", len(entries))
if entries:
    entries[0].focus_set()
    win.update_idletasks()
    dump("点第一个数字框后")

# 模拟点时间框：找第一个 _TimeBox（Canvas 且 width=64）
from hr.settings_ui import _TimeBox
tbs = []


def walk2(w):
    if isinstance(w, _TimeBox):
        tbs.append(w)
    for c in w.winfo_children():
        walk2(c)


walk2(win)
print("\n发现 TimeBox 个数:", len(tbs))
if tbs:
    tbs[0]._click(type("E", (), {"x": 15, "y": 10})())
    win.update_idletasks()
    dump("点时间框后")

root.destroy()
