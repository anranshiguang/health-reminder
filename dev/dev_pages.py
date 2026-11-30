# -*- coding: utf-8 -*-
"""逐页截设置窗口，检查四页布局。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from PIL import ImageGrab
from hr import config, i18n, settings_ui, winapi

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: "状态：正常计时 · 距下次提醒 6 分 12 秒")
win = holder.win

pages = sys.argv[1:] or ["reminders", "more", "about"]


def shoot(idx):
    if idx >= len(pages):
        root.quit()
        return
    key = pages[idx]
    holder._show_page(key)
    win.update_idletasks()
    win.lift()
    win.attributes("-topmost", True)
    win.after(400, lambda: grab(key, idx))


def grab(key, idx):
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    im = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    out = "docs/page-%s.png" % key
    im.save(out)
    print("saved", out, im.size)
    shoot(idx + 1)


win.after(600, lambda: shoot(0))
root.mainloop()
