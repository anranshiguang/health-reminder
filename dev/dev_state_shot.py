# -*- coding: utf-8 -*-
"""交互态截图：1) 数字框编辑中；2) 下拉框展开；3) 文字框聚焦。

这些态平时截图截不到（要点一下才出现），但恰恰是最能暴露「边框/内环/
弹层」问题的地方，改完配色得挨个看一眼。
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageGrab

from hr import config, i18n, settings_ui, winapi

i18n.set_language(sys.argv[1] if len(sys.argv) > 1 else "zh")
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

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")


def grab(name):
    win.update()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    return ImageGrab.grab(bbox=(x, y, x + win.winfo_width(),
                                y + win.winfo_height()))


def step1():
    # 数字框进入编辑态（会出现浅蓝内环 + 白底）
    holder.short_num._begin_edit()
    win.update()
    win.after(400, lambda: shot1())


def shot1():
    im = grab("edit")
    im.crop((300, 130, 500, 182)).resize((800, 208), Image.LANCZOS).save(
        os.path.join(OUT, "state-edit.png"))
    holder.short_num._commit()
    holder._show_page("more")
    win.after(500, step2)


def step2():
    dd = holder.lang_pick
    dd._open()
    win.update()
    win.after(500, shot2)


def shot2():
    # 弹层是独立 Toplevel，按它的位置单独截
    dd = holder.lang_pick
    pop = dd._popup
    pop.update()
    px, py = pop.winfo_rootx(), pop.winfo_rooty()
    pim = ImageGrab.grab(bbox=(px - 8, py - 8, px + pop.winfo_width() + 8,
                               py + pop.winfo_height() + 8))
    pim.resize((pim.width * 2, pim.height * 2), Image.LANCZOS).save(
        os.path.join(OUT, "state-popup.png"))
    dd._close()
    print("saved state-edit.png / state-popup.png")
    win.destroy()
    root.quit()


root.after(1200, step1)
root.after(12000, root.quit)
root.mainloop()
