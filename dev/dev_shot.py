# -*- coding: utf-8 -*-
"""开发期截图脚本：打开某个窗口，延时截它自己，然后退出。

用法：
    python dev/dev_shot.py settings zh docs/shot.png
    python dev/dev_shot.py about en docs/about.png
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageGrab                        # noqa: E402

from hr import config, i18n, menu, settings_ui, winapi  # noqa: E402

mode = sys.argv[1] if len(sys.argv) > 1 else "settings"
lang = sys.argv[2] if len(sys.argv) > 2 else "zh"
out = sys.argv[3] if len(sys.argv) > 3 else "docs/shot.png"

i18n.set_language(lang)
winapi.set_dpi_aware()

root = tk.Tk()
root.withdraw()
try:
    root.tk.call("tk", "scaling", max(1.0, winapi.dpi_scale() * 96.0 / 72.0))
except Exception:
    pass

if mode == "toast":
    from hr.toast import ToastManager
    kind = sys.argv[4] if len(sys.argv) > 4 else "long"
    tm = ToastManager(root, lambda: config.load())
    noop = lambda k=None: None      # 传个回调，才能看到完整的「稍后/跳过」按钮
    if kind == "short":
        tm.show(i18n.t("app.short_title"), i18n.t("app.short_sub"), "short", 30, noop)
    elif kind == "water":
        tm.show(i18n.t("app.water_title"), i18n.t("app.water_sub"), "water", 30, noop)
    elif kind == "custom":
        tm.show(i18n.t("app.custom_title"), i18n.t("app.custom_sub"), "custom", 10, noop)
    elif kind == "strong":
        # 增强提醒：不自动消失，只能点「知道了」
        tm.show("该做眼保健操了", "把目光移开屏幕，闭眼休息 20 秒", "custom",
                10, None, sticky=True)
    else:
        tm.show(i18n.t("app.long_title"), i18n.t("app.long_sub"), "long", 30, noop)
    win = tm.current.win
elif mode == "menu":
    items = [
        ("status", i18n.t("tip.next", 4, 17)),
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
elif mode == "about":
    holder = settings_ui.open_about(root, None, lambda: None, lambda: None)
    win = holder.win
else:
    holder = settings_ui.open_window(
        root, config.load(), lambda c: None,
        lambda: i18n.t("status.normal", i18n.t("reason.normal"), 6, 12))
    win = holder.win


def grab():
    # 先置顶再截图：否则容易被别的程序的浮层盖住，截出来是别人的界面
    try:
        win.attributes("-topmost", True)
    except Exception:
        pass
    win.lift()
    win.update()
    win.after(700, _shoot)


def _shoot():
    win.update_idletasks()
    x, y = win.winfo_rootx(), win.winfo_rooty()
    w, h = win.winfo_width(), win.winfo_height()
    pad = 10
    box = (max(0, x - pad), max(0, y - pad - 28),
           x + w + pad, y + h + pad)
    im = ImageGrab.grab(bbox=box)
    d = os.path.dirname(out)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    im.save(out)
    print("saved %s  %dx%d  window=%dx%d" % (out, im.size[0], im.size[1], w, h))
    root.quit()


root.after(1400, grab)
root.mainloop()
