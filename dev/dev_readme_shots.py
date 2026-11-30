# -*- coding: utf-8 -*-
"""生成 README 用的预览图：深色背景 + 两条新的提示条。

用法：python dev/dev_readme_shots.py [zh|en]
输出：docs/images/preview.png、docs/images/settings.png
"""
import os
import sys
import time
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageGrab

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


def backdrop(w=1100, h=460):
    """深色斜向渐变底，和之前那张保持一致，换卡片不用换背景。"""
    im = Image.new("RGB", (w, h))
    px = im.load()
    c0, c1 = (13, 43, 38), (8, 26, 34)
    for y in range(h):
        for x in range(w):
            t = (x / float(w) * 0.55 + y / float(h) * 0.45)
            px[x, y] = (int(c0[0] + (c1[0] - c0[0]) * t),
                        int(c0[1] + (c1[1] - c0[1]) * t),
                        int(c0[2] + (c1[2] - c0[2]) * t))
    return im


def shoot_toast(kind, title, sub, pos="topright"):
    """抓一张提示条，返回 (图, 圆角半径)。

    提示窗是抠色透明的，直接按矩形贴上去会把四个角的桌面一起贴进来，
    所以自己按同样的圆角做一张遮罩。
    """
    t = Toast(root, title, sub, kind, 30.0, None, position=pos,
              hover_pause=False)
    # 窗口刚建出来那几帧还没合成完，立刻抓会抓到背后的桌面
    end = time.time() + 0.9
    while time.time() < end:
        root.update()
        time.sleep(0.02)
    x, y = t.win.winfo_x(), t.win.winfo_y()
    im = ImageGrab.grab(bbox=(x, y, x + t.w + 1, y + t.h + 1)).convert("RGB")
    radius = t.radius
    t.destroy()
    return im, radius


def build(lang):
    bg = backdrop()
    jobs = []
    if lang == "zh":
        jobs = [("short", "动一下～", "换个姿势，喝口水，看看远处"),
                ("long", "该起来活动一下了", "站起来走两步，肩颈拉伸 1 分钟")]
    else:
        jobs = [("short", "Quick stretch", "Change position, sip water, look away"),
                ("long", "Time to move", "Stand up and stretch your neck for a minute")]
    y = 78
    for kind, title, sub in jobs:
        card, radius = shoot_toast(kind, title, sub)
        mask = Image.new("L", card.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, card.width - 1, card.height - 1], radius=radius, fill=255)
        bg.paste(card, (1100 - card.width - 40, y), mask)
        y += card.height + 26
    # 左下角放一枚图标，和旧图构图一致
    try:
        icon = Image.open("assets/icon.ico").convert("RGBA")
        icon = icon.resize((64, 64), Image.LANCZOS)
        bg.paste(icon, (34, 366), icon)
    except Exception as exc:
        print("icon skipped:", exc)
    out = "docs/images/preview.png" if lang == "zh" else "docs/images/preview-en.png"
    bg.save(out)
    print("saved", out, bg.size)


def shot_settings():
    cfg = config.load()
    cfg["custom_enabled"] = True
    cfg["custom_title"] = "该做眼保健操了"
    cfg["custom_body"] = "把目光移开屏幕，闭眼休息 20 秒"
    holder = settings_ui.open_window(
        root, cfg, lambda c: None,
        lambda: i18n.t("status.normal", i18n.t("reason.normal"), 6, 12),
        on_open_config=lambda: None)
    win = holder.win
    win.update_idletasks()
    win.update()
    try:
        win.attributes("-topmost", True)
        win.lift()
        root.update()
    except Exception:
        pass
    x, y = win.winfo_rootx(), win.winfo_rooty()
    im = ImageGrab.grab(bbox=(x, y, x + win.winfo_width(), y + win.winfo_height()))
    im.save("docs/images/settings.png")
    print("saved docs/images/settings.png", im.size)
    holder.close()


def run():
    build(lang)
    root.after(300, done)


def done():
    if lang == "zh":
        shot_settings()
    root.after(200, root.quit)


root.after(900, run)
root.mainloop()
