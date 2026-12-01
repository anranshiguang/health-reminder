# -*- coding: utf-8 -*-
"""矮屏自适应 + 页面滚动测试：把窗口压到 600 高，看滚动条和滚轮。"""
import os
import sys
import tkinter as tk
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab

from hr import config, i18n, settings_ui, winapi

i18n.set_language("zh")
winapi.set_dpi_aware()
settings_ui.WIN_H = 600        # 模拟 1366×768 笔记本

root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                lambda: "x")
win = holder.win
win.update_idletasks()
win.update()


def grab(out):
    win.attributes("-topmost", True)
    win.lift()
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    im = ImageGrab.grab(bbox=(x - 6, y - 34, x + win.winfo_width() + 6,
                              y + win.winfo_height() + 6))
    im.save(out)
    print("saved", out, im.size)


def report(tag):
    host = holder.pages[holder._cur_page]
    print("%-10s win=%sx%s  first=%.3f last=%.3f  bar_h=%s"
          % (tag, win.winfo_width(), win.winfo_height(),
             host._first, host._last, host._bar.winfo_height()))


def step1():
    report("初始")
    grab("docs/scroll-1.png")
    win.after(300, step2)


def step2():
    for _ in range(6):
        holder._on_wheel(SimpleNamespace(delta=-120))
    win.update()
    report("滚 6 格")
    grab("docs/scroll-2.png")
    win.after(300, step3)


def step3():
    holder._show_page("more")
    win.update()
    report("切到更多")
    holder._show_page("reminders")
    win.update()
    report("切回提醒")
    holder.close()
    root.after(150, root.quit)


root.after(1200, step1)
root.mainloop()
