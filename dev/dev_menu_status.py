# -*- coding: utf-8 -*-
"""托盘菜单状态行对比：长状态（旧） vs 只报时间点（新）。

用法：python dev/dev_menu_status.py [zh|en]
输出：docs/menu-status.png（左旧右新，宽度标注在图上）
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageGrab

from hr import i18n, menu, winapi

i18n.set_language(sys.argv[1] if len(sys.argv) > 1 else "zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()

OLD = ("健康提醒 · 距下次提醒 9 小时（明天 08:00）"
       if i18n.current() == "zh" else
       "Health Reminder — Next reminder in 9 h (tomorrow 08:00)")
NEW = i18n.t("mstat.paused")

shots = []


def build(status_text):
    items = [
        ("status", status_text),
        ("sep",),
        ("item", i18n.t("menu.test"), lambda: None, False, True, "play"),
        ("item", i18n.t("menu.pause"), lambda: None, False, True, "pause"),
        ("item", i18n.t("menu.focus"), lambda: None, False, True, "cup"),
        ("sep",),
        ("item", i18n.t("menu.settings"), lambda: None, False, True, "gear"),
        ("sep",),
        ("item", i18n.t("menu.quit"), lambda: None, False, True, "quit"),
    ]
    return menu.TrayMenu(root, items)


def grab(m, tag):
    m.win.update()
    x, y = m.win.winfo_rootx(), m.win.winfo_rooty()
    im = ImageGrab.grab(bbox=(x - 6, y - 6, x + m.w + 6, y + m.h + 6))
    shots.append((im, m.w, m.h, tag))
    m.close()


def build_new():
    m = build(NEW)
    m.win.attributes("-topmost", True)
    m.win.lift()
    root.after(500, lambda: finish(m))


def finish(m):
    grab(m, "NEW")
    root.after(200, compose)


def compose():
    pad = 26
    w = sum(s[0].width for s in shots) + pad * (len(shots) + 1)
    h = max(s[0].height for s in shots) + pad * 2 + 18
    canvas = Image.new("RGB", (w, h), "#EEF1F6")
    d = ImageDraw.Draw(canvas)
    x = pad
    for im, mw, mh, tag in shots:
        canvas.paste(im, (x, pad))
        d.text((x, pad + im.height + 2), "%s %dx%d" % (tag, mw, mh),
               fill=(70, 82, 100))
        x += im.width + pad
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "docs", "menu-status.png")
    canvas.save(out)
    print("saved", out, canvas.size)
    root.quit()


m1 = build(OLD)
m1.win.attributes("-topmost", True)
m1.win.lift()
root.after(500, lambda: (grab(m1, "OLD"), root.after(400, build_new)))
root.after(6000, root.quit)
root.mainloop()
root.destroy()
