# -*- coding: utf-8 -*-
"""截托盘右键菜单（新的精简版）。"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab

from hr import i18n, menu, winapi

i18n.set_language(sys.argv[1] if len(sys.argv) > 1 else "zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()

items = [
    ("status", "距下次提醒 6 分 12 秒"),
    ("sep",),
    ("item", i18n.t("menu.test"), lambda: None, False, True, "play"),
    ("item", i18n.t("menu.pause"), lambda: None, False, True, "pause"),
    ("item", i18n.t("menu.focus"), lambda: None, False, True, "cup"),
    ("sep",),
    ("item", i18n.t("menu.settings"), lambda: None, False, True, "gear"),
    ("sep",),
    ("item", i18n.t("menu.quit"), lambda: None, False, True, "quit"),
]

m = menu.TrayMenu(root, items)
m.win.attributes("-topmost", True)
m.win.lift()
m._set_hover(2)     # 让第 3 行处于悬停态，顺便检查 hover 底有没有盖住图标


def shoot():
    m.win.update()
    x, y = m.win.winfo_rootx(), m.win.winfo_rooty()
    im = ImageGrab.grab(bbox=(x - 14, y - 14, x + m.w + 14, y + m.h + 14))
    im.save("docs/v11-menu.png")
    print("saved docs/v11-menu.png", im.size)
    m.close()
    root.quit()


root.after(800, shoot)
root.mainloop()
