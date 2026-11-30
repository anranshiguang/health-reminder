# -*- coding: utf-8 -*-
"""截图：提醒页 / 更多页 / 提示条小卡片。

用法：python dev/dev_v11_shot.py [zh|en]
输出：docs/v11-reminders.png / v11-more.png / v11-toast.png
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab

from hr import config, i18n, settings_ui, winapi
from hr.toast import Toast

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
cfg["custom_enabled"] = True
cfg["custom_title"] = "该做眼保健操了" if lang == "zh" else "Eye exercises"
cfg["custom_body"] = ("把目光移开屏幕，闭眼休息 20 秒" if lang == "zh"
                      else "Look away and rest your eyes for 20s")

holder = settings_ui.open_window(
    root, cfg, lambda c: None,
    lambda: i18n.t("status.normal", i18n.t("reason.normal"), 6, 12),
    on_open_config=lambda: None)
win = holder.win
win.update_idletasks()
win.update()


def grab(win_obj, out, pad=(10, 38, 10, 10)):
    try:
        win_obj.attributes("-topmost", True)
        win_obj.lift()
    except Exception:
        pass
    win_obj.update()
    x, y = win_obj.winfo_rootx(), win_obj.winfo_rooty()
    w, h = win_obj.winfo_width(), win_obj.winfo_height()
    im = ImageGrab.grab(bbox=(x - pad[0], y - pad[1],
                              x + w + pad[2], y + h + pad[3]))
    im.save(out)
    print("saved", out, im.size)


def step1():
    grab(win, "docs/v11-reminders.png")
    holder._show_page("more")
    win.after(500, step2)


def step2():
    grab(win, "docs/v11-more.png")
    holder.close()
    root.after(300, step3)


def step3():
    t = Toast(root, i18n.t("app.long_title"),
              i18n.t("app.long_sub_min", 1) if lang == "zh"
              else i18n.t("app.long_sub_min", 1),
              "long", 8.0, None, position="topright", hover_pause=False)
    root._t = t

    def shoot():
        x, y = t.win.winfo_x(), t.win.winfo_y()
        im = ImageGrab.grab(bbox=(x - 12, y - 12,
                                  x + t.w + 12, y + t.h + 12))
        im.save("docs/v11-toast.png")
        print("saved docs/v11-toast.png", im.size)
        t.destroy()
        root.quit()

    root.after(700, shoot)


root.after(1400, step1)
root.mainloop()
