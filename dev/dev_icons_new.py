# -*- coding: utf-8 -*-
"""新图标全家福：真实 18px 像素（最近邻放大）+ 平滑放大，三种背景。"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hr import fluent as F   # noqa: E402

NAMES = ["alarm", "sliders", "info", "bell", "sun", "gear", "folder",
         "logout", "power", "reset", "sparkle"]
BGS = [(255, 255, 255), (234, 241, 254), (243, 246, 251)]
FGS = [F.MUTED, F.ACCENT, F.MUTED]


def tint(im, color):
    if isinstance(color, str):
        h = color.lstrip("#")
        color = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    a = im.split()[3]
    out = Image.new("RGBA", im.size, color + (0,))
    out.putalpha(a)
    return out


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "icons_new.png")
    cell, zoom = 18, 6
    label_w = 76
    col_w = cell + 10 + cell * zoom + 14
    row_h = cell * zoom + 14
    W = label_w + col_w * len(BGS) + 8
    H = 10 + row_h * len(NAMES)
    sheet = Image.new("RGB", (W, H), (252, 253, 255))
    d = ImageDraw.Draw(sheet)
    y = 10
    for name in NAMES:
        d.text((6, y + 6), name, fill=(50, 60, 80))
        x = label_w
        for bg, fg in zip(BGS, FGS):
            icon = tint(F._icon_img(name, 18, fg), fg)
            real = Image.new("RGBA", (cell, cell), bg + (255,))
            real.alpha_composite(icon)
            sheet.paste(real.convert("RGB").resize(
                (cell * zoom, cell * zoom), Image.NEAREST), (x, y))
            smooth = Image.new("RGBA", (cell * zoom, cell * zoom), bg + (255,))
            smooth.alpha_composite(icon.resize((cell * zoom, cell * zoom),
                                              Image.LANCZOS))
            sheet.paste(smooth.convert("RGB"), (x + cell + 10, y))
            x += col_w
        y += row_h
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
