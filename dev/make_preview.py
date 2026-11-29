# -*- coding: utf-8 -*-
"""生成 README 用的预览图（用程序自己的绘制代码，保证和实际效果一致）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

from hr import toast as T                      # noqa: E402
from hr.icon import make_image                 # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "images")
S = 3          # 放大倍数，README 里更清晰
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_REG = "C:/Windows/Fonts/msyh.ttc"


def font(path, px):
    try:
        return ImageFont.truetype(path, px)
    except Exception:
        return ImageFont.load_default()


def rounded_mask(w, h, r):
    m = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=r * S, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def card(title, sub, accent, w=396, h=90):
    im = Image.new("RGB", (w * S, h * S), T.KEY_RGB)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=14 * S, fill=T.BORDER)
    d.rounded_rectangle([S, S, w * S - 1 - S, h * S - 1 - S], radius=13 * S, fill=T.BG)
    d.rounded_rectangle([13 * S, 15 * S, 17 * S, (h - 15) * S], radius=2 * S, fill=accent)

    d.text((26 * S, 14 * S), title, font=font(FONT_BOLD, 16 * S), fill=T.TITLE_FG)
    d.text((26 * S, 40 * S), sub, font=font(FONT_REG, 12 * S), fill=T.SUB_FG)

    # 底部进度条（画一半，看起来像正在走）
    d.rectangle([24 * S, (h - 4) * S, (24 + (w - 48) * 0.55) * S, (h - 2) * S],
                fill="#34D399" if accent == T.ACCENT_SHORT else "#FBBF24")

    fb = font(FONT_REG, 12 * S)
    by = int(h * 0.55 * S)
    skip = "跳过"
    right = w * S - 16 * S
    d.text((right, by), skip, font=fb, fill=T.SKIP_FG, anchor="rm")
    sw = d.textlength(skip, font=fb)
    d.text((right - sw - 16 * S, by), "稍后 5 分钟", font=fb,
           fill=T.SNOOZE_FG, anchor="rm")
    return im


def backdrop(w, h):
    """深色渐变背景，模拟桌面壁纸。"""
    im = Image.new("RGB", (w, h), (18, 22, 29))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / float(h)
        d.line([(0, y), (w, y)],
               fill=(int(20 + 26 * t), int(26 + 30 * t), int(36 + 40 * t)))
    glow = Image.new("RGB", (w, h), (18, 22, 29))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-w * 0.15, -h * 0.7, w * 0.75, h * 0.7], fill=(24, 60, 52))
    gd.ellipse([w * 0.45, h * 0.4, w * 1.2, h * 1.4], fill=(26, 40, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    return Image.blend(im, glow, 0.55)


def compose(path, cards, size=(1100, 460)):
    W, H = size
    bg = backdrop(W, H)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x = W - 396 - 48
    y = 48
    for im, accent in cards:
        card_im = im.resize((396, 90), Image.LANCZOS)
        mask = rounded_mask(396, 90, 14)
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle([x + 2, y + 10, x + 396 + 2, y + 90 + 10],
                             radius=14, fill=(0, 0, 0, 130))
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))
        layer = Image.alpha_composite(layer, shadow)
        layer.paste(card_im, (x, y), mask)
        y += 90 + 18
    out = Image.alpha_composite(bg.convert("RGBA"), layer)
    # 左下角放个托盘图标示意
    ic = make_image(48).resize((48, 48), Image.LANCZOS)
    out.paste(ic, (44, H - 48 - 44), ic)
    out.convert("RGB").save(path, "PNG")
    print("saved", path)


def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    compose(os.path.join(OUT, "preview.png"),
            [(card("动一下～", "换换姿势 · 喝口水 · 看看远处", T.ACCENT_SHORT), T.ACCENT_SHORT),
             (card("该起来运动一下了", "肩颈拉伸 30 秒 · 起来活动 1 分钟", T.ACCENT_LONG), T.ACCENT_LONG)])


if __name__ == "__main__":
    main()
