# -*- coding: utf-8 -*-
"""导航图标截图：三页整窗 + 导航区放大。"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageGrab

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

holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                lambda: i18n.t("status.normal"))
win = holder.win
win.update_idletasks()
win.update()


def grab(out, pad=(8, 34, 8, 8)):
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
    return im


def zoom_nav(im, out, box):
    crop = im.crop(box)
    crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS).save(out)
    print("saved", out)


def run():
    im = grab("docs/nav-reminders.png")
    zoom_nav(im, "docs/nav-zoom.png", (0, 60, 210, 300))
    holder._show_page("more")
    win.after(500, step2)


def step2():
    grab("docs/nav-more.png")
    holder._show_page("about")
    win.after(500, step3)


def step3():
    grab("docs/nav-about.png")
    holder.close()
    root.after(200, root.quit)


root.after(1400, run)
root.mainloop()
