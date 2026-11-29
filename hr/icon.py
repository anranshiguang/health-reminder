# -*- coding: utf-8 -*-
"""托盘图标：用 Pillow 现画，不依赖外部 ico 文件。"""
import os
import sys

from PIL import Image, ImageDraw

GREEN = (16, 185, 129, 255)
GRAY = (130, 140, 152, 255)


def ico_path():
    """打包后在 _MEIPASS/assets/icon.ico；源码运行时在项目 assets/。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))
    p = os.path.join(base, "assets", "icon.ico")
    return p if os.path.exists(p) else ""


def make_image(size=64, color=GREEN, alert=False):
    ss = 4  # 超采样，边缘才不毛糙
    s = size * ss
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    m = s * 0.04
    d.rounded_rectangle([m, m, s - m, s - m], radius=s * 0.26, fill=color)

    # 一只杯子（呼应"喝口水"）
    top = s * 0.29
    h = s * 0.44
    wtop = s * 0.46
    wbot = s * 0.33
    cx = s / 2.0
    d.polygon([(cx - wtop / 2, top), (cx + wtop / 2, top),
               (cx + wbot / 2, top + h), (cx - wbot / 2, top + h)],
              fill=(255, 255, 255, 255))
    lw = max(ss, int(s * 0.035))
    y = top + h * 0.52
    d.line([(cx - wtop / 2 + lw, y), (cx + wtop / 2 - lw, y)], fill=color, width=int(lw))

    if alert:  # 角标红点：有待处理的提醒
        r = s * 0.16
        d.ellipse([s - m - 2 * r, m, s - m, m + 2 * r], fill=(239, 68, 68, 255))

    return im.resize((size, size), Image.LANCZOS)


def save_ico(path, sizes=(16, 24, 32, 48, 64, 128, 256)):
    base = make_image(256)
    base.save(path, format="ICO", sizes=[(x, x) for x in sizes])
