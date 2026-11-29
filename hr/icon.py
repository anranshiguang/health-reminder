# -*- coding: utf-8 -*-
"""托盘图标 / 窗口图标。

图形来源：assets/icon_mask.png —— 一张 1024×1024 的灰度蒙版，
白色 = 小人（拉伸的人 + 时钟 + 闪光），黑色 = 背景。
运行时用「渐变圆角底 + 白色蒙版」现合成，所以：
  * 不需要多套图片，一个蒙版能出任意尺寸；
  * 暂停 / 专注时把底色换成灰色即可，形状不变；
  * 打包后从 _MEIPASS/assets 读，源码运行时从项目 assets 读。
"""
import os
import sys

from PIL import Image, ImageDraw

GREEN = (16, 185, 129, 255)      # 兼容旧调用：正常状态
GRAY = (130, 140, 152, 255)      # 兼容旧调用：暂停 / 专注状态

# 品牌蓝（正常）与灰（暂停）两套渐变：左上 -> 右下
PALETTES = {
    "normal": ((86, 172, 255), (24, 84, 250)),
    "muted": ((172, 180, 192), (104, 113, 128)),
}
CORNER = 0.222                   # 圆角半径 / 边长
_mask = None
_cache = {}


def _assets_dir():
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "assets")


def ico_path():
    """打包后在 _MEIPASS/assets/icon.ico；源码运行时在项目 assets/。"""
    p = os.path.join(_assets_dir(), "icon.ico")
    return p if os.path.exists(p) else ""


def _load_mask():
    global _mask
    if _mask is not None:
        return _mask
    p = os.path.join(_assets_dir(), "icon_mask.png")
    try:
        _mask = Image.open(p).convert("L")
    except Exception:
        _mask = Image.new("L", (1024, 1024), 0)   # 读不到就退化成纯色块
    return _mask


def _gradient(n, palette):
    (r0, g0, b0), (r1, g1, b1) = palette
    g = Image.new("RGB", (n, n), (r1, g1, b1))
    d = ImageDraw.Draw(g)
    for i in range(n * 2):
        t = i / float(n * 2)
        d.line([(i, 0), (0, i)],
               fill=(int(r0 + (r1 - r0) * t),
                     int(g0 + (g1 - g0) * t),
                     int(b0 + (b1 - b0) * t)))
    return g


def make_image(size=64, color=GREEN, alert=False):
    """生成图标。color 传 GRAY（或任意偏灰值）得到灰色版本。"""
    muted = color is not None and tuple(color) == GRAY
    key = (size, muted, alert)
    if key in _cache:
        return _cache[key]

    mask = _load_mask()
    n = mask.size[0]
    bg = _gradient(n, PALETTES["muted" if muted else "normal"]).convert("RGBA")

    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rm = Image.new("L", (n, n), 0)
    ImageDraw.Draw(rm).rounded_rectangle([0, 0, n - 1, n - 1],
                                         radius=int(n * CORNER), fill=255)
    im.paste(bg, (0, 0), rm)
    im.paste(Image.new("RGBA", (n, n), (255, 255, 255, 255)), (0, 0), mask)

    if alert:   # 右上角红点：有待处理的提醒
        d = ImageDraw.Draw(im)
        r = n * 0.10
        cx, cy = n - n * 0.14, n * 0.14
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(239, 68, 68, 255),
                  outline=(255, 255, 255, 255), width=int(n * 0.02))

    out = im.resize((size, size), Image.LANCZOS)
    _cache[key] = out
    return out


def save_ico(path, sizes=(16, 24, 32, 48, 64, 128, 256)):
    make_image(256).save(path, format="ICO", sizes=[(x, x) for x in sizes])
