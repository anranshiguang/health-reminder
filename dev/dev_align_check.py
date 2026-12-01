# -*- coding: utf-8 -*-
"""测量设置页各控件的水平位置，找出没对齐的行。"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hr import config, i18n, settings_ui, winapi
from hr import fluent as F

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: "状态")
win = holder.win
win.update_idletasks()
win.update()

KINDS = (F.Toggle, F.NumStepper, F.TimeField, F.Dropdown, F.Button,
         F.VolumeSlider, F.TextField)


def walk(w, out):
    for ch in w.winfo_children():
        if isinstance(ch, KINDS):
            out.append(ch)
        walk(ch, out)
    return out


for page in ("reminders", "more"):
    holder._show_page(page)
    win.update_idletasks()
    win.update()
    items = walk(holder.pages[page].inner, [])
    items.sort(key=lambda w: (w.winfo_rooty(), w.winfo_rootx()))
    print("\n=== %s ===" % page)
    rows = {}
    for w in items:
        y = w.winfo_rooty()
        rows.setdefault(y, []).append(w)
    for y in sorted(rows):
        ws = sorted(rows[y], key=lambda w: w.winfo_rootx())
        parts = []
        for w in ws:
            parts.append("%s@%d(w%d,h%d)" % (type(w).__name__,
                                             w.winfo_rootx(),
                                             w.winfo_width(),
                                             w.winfo_height()))
        print("  y=%-5d %s" % (y, "  ".join(parts)))

win.destroy()
