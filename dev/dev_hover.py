# -*- coding: utf-8 -*-
"""验证 hover 时菜单图标是否被背景盖住。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from PIL import ImageGrab
from hr import i18n, menu, winapi

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
root.geometry("+100+100")
root.update_idletasks()

items = [
    ("status", i18n.t("tip.next", 9, 38)),
    ("sep",),
    ("item", i18n.t("menu.test"), None, False, True, "play"),
    ("item", i18n.t("menu.pause"), None, False, True, "pause"),
    ("item", i18n.t("menu.focus"), None, False, True, "cup"),
    ("sep",),
    ("item", i18n.t("menu.autostart"), None, True, True, "power"),
    ("item", i18n.t("menu.settings"), None, False, True, "gear"),
    ("item", i18n.t("menu.config_folder"), None, False, True, "folder"),
    ("sep",),
    ("item", i18n.t("menu.about"), None, False, True, "info"),
    ("item", i18n.t("menu.quit"), None, False, True, "quit"),
]
holder = menu.TrayMenu(root, items)
win = holder.win
win.update_idletasks()
win.lift()
# 强制 hover 到"设置"那一行（索引 4）；先解绑 Motion，
# 否则鼠标实际位置会立刻把 hover 改成别的行，截图看不出问题。
holder.canvas.unbind("<Motion>")
holder._set_hover(4)


def shoot():
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    im = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    im.save("docs/hover-probe.png")
    print("saved", im.size)
    root.quit()


win.after(300, shoot)
root.mainloop()
