# -*- coding: utf-8 -*-
"""截图：高级设置分隔线留白 + 「先打开开关」提示态。

用法：python dev/dev_v12_shot.py [zh|en]
输出：docs/v12-reminders.png / docs/v12-hint.png / docs/v12-more.png
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab

from hr import config, i18n, settings_ui, winapi

lang = sys.argv[1] if len(sys.argv) > 1 else "zh"

i18n.set_language(lang)
winapi.set_dpi_aware()

root = tk.Tk()
root.withdraw()
try:
    root.tk.call("tk", "scaling", max(1.0, winapi.dpi_scale() * 96.0 / 72.0))
except Exception:
    pass

cfg = config.load()
cfg["custom_enabled"] = False        # 想看「没打开时点输入框」的提示
cfg["short_enabled"] = False

holder = settings_ui.open_window(
    root, cfg, lambda c: None,
    lambda: i18n.t("status.normal", i18n.t("reason.normal"), 6, 12),
    on_open_config=lambda: None)
win = holder.win
win.update_idletasks()
win.update()


def grab(out, pad=(10, 38, 10, 10)):
    try:
        win.attributes("-topmost", True)
        win.lift()
    except Exception:
        pass
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    im = ImageGrab.grab(bbox=(x - pad[0], y - pad[1],
                              x + w + pad[2], y + h + pad[3]))
    im.save(out)
    print("saved", out, im.size)


def step1():
    grab("docs/v12-reminders.png")
    # 触发提示：模拟「提醒没开就去点标题框」
    holder._hint_enable("custom")
    win.after(260, step2)


def step2():
    grab("docs/v12-hint.png")
    holder._show_page("more")
    win.after(600, step3)


def step3():
    grab("docs/v12-more.png")
    holder.close()
    root.after(200, root.quit)


root.after(1500, step1)
root.mainloop()
