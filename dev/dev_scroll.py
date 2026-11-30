# -*- coding: utf-8 -*-
"""验证「更多设置」页滚动到底能看到系统集成卡片。"""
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
                                 lambda: "状态：正常计时")
win = holder.win
holder._show_page("more")
win.update_idletasks()
win.lift()
holder.content_canvas.yview_moveto(1.0)


def shoot():
    win.update()
    im = ImageGrab.grab(bbox=(win.winfo_rootx(), win.winfo_rooty(),
                              win.winfo_rootx() + 760, win.winfo_rooty() + 600))
    im.save("docs/more-scrolled.png")
    print("saved", im.size)
    root.quit()


win.after(500, shoot)
root.mainloop()
