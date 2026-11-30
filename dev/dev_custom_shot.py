# -*- coding: utf-8 -*-
"""截图：打开自定义提醒开关并填上文字，检查输入框样式。

用法：python dev/dev_custom_shot.py [zh|en] [输出路径]
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab

from hr import config, i18n, settings_ui, winapi

lang = sys.argv[1] if len(sys.argv) > 1 else "zh"
out = sys.argv[2] if len(sys.argv) > 2 else "docs/v8-custom.png"

i18n.set_language(lang)
winapi.set_dpi_aware()

root = tk.Tk()
root.withdraw()
try:
    root.tk.call("tk", "scaling", max(1.0, winapi.dpi_scale() * 96.0 / 72.0))
except Exception:
    pass

holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: i18n.t("status.normal",
                                                i18n.t("reason.normal"), 6, 12))
win = holder.win
holder.custom_en.set(True)
holder.custom_title.set("该做眼保健操了" if lang == "zh" else "Time for eye exercises")
holder.custom_body.set("把目光移开屏幕，闭眼休息 20 秒" if lang == "zh"
                       else "Look away from the screen and rest your eyes for 20s")
win.update_idletasks()
win.update()


def grab():
    try:
        win.attributes("-topmost", True)
    except Exception:
        pass
    win.lift()
    win.update()
    win.after(600, shoot)


def shoot():
    win.update_idletasks()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    im = ImageGrab.grab(bbox=(x - 10, y - 38, x + w + 10, y + h + 10))
    im.save(out)
    print("saved", out, im.size)
    root.quit()


root.after(1200, grab)
root.mainloop()
