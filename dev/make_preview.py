# -*- coding: utf-8 -*-
"""生成 README 用的预览图（用程序自己的配色和文案，保证和实际效果一致）。

用法：
    python dev/make_preview.py          # 中文预览 -> docs/images/preview.png
    python dev/make_preview.py en       # 英文预览 -> docs/images/preview-en.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

from hr import i18n                             # noqa: E402
from hr import toast as T                      # noqa: E402
from hr.icon import make_image                 # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "docs", "images")
S = 3          # 放大倍数，README 里更清晰
FONTS = {
    "zh": ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"),
    "en": ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf"),
}


def font(path, px):
    try:
        return ImageFont.truetype(path, px)
    except Exception:
        return ImageFont.load_default()


def rounded_mask(w, h, r):
    m = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=r * S, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def card(title, sub, accent, f_bold, f_reg, w, h=90):
    im = Image.new("RGB", (w * S, h * S), T.KEY_RGB)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=14 * S, fill=T.BORDER)
    d.rounded_rectangle([S, S, w * S - 1 - S, h * S - 1 - S], radius=13 * S, fill=T.BG)
    d.rounded_rectangle([13 * S, 15 * S, 17 * S, (h - 15) * S], radius=2 * S, fill=accent)

    d.text((26 * S, 14 * S), title, font=f_bold, fill=T.TITLE_FG)
    d.text((26 * S, 40 * S), sub, font=f_reg, fill=T.SUB_FG)

    # 底部进度条（画一半，看起来像正在走）
    d.rectangle([24 * S, (h - 4) * S, (24 + (w - 48) * 0.55) * S, (h - 2) * S],
                fill="#34D399" if accent == T.ACCENT_SHORT else "#FBBF24")

    fb = f_reg
    by = int(h * 0.55 * S)
    right = w * S - 16 * S
    skip = i18n.t("toast.skip")
    d.text((right, by), skip, font=fb, fill=T.SKIP_FG, anchor="rm")
    sw = d.textlength(skip, font=fb)
    d.text((right - sw - 16 * S, by), i18n.t("toast.snooze"), font=fb,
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
    y = 48
    for im, accent, cw in cards:
        ch = 90
        x = W - cw - 48
        card_im = im.resize((cw, ch), Image.LANCZOS)
        mask = rounded_mask(cw, ch, 14)
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle([x + 2, y + 10, x + cw + 2, y + ch + 10],
                             radius=14, fill=(0, 0, 0, 130))
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))
        layer = Image.alpha_composite(layer, shadow)
        layer.paste(card_im, (x, y), mask)
        y += ch + 18
    out = Image.alpha_composite(bg.convert("RGBA"), layer)
    # 左下角放个托盘图标示意
    ic = make_image(48).resize((48, 48), Image.LANCZOS)
    out.paste(ic, (44, H - 48 - 44), ic)
    out.convert("RGB").save(path, "PNG")
    print("saved", path)


def main():
    lang = sys.argv[1] if len(sys.argv) > 1 else "zh"
    i18n.set_language(lang)
    if not os.path.isdir(OUT):
        os.makedirs(OUT)

    bold_path, reg_path = FONTS.get(lang, FONTS["zh"])
    f_bold = font(bold_path, 16 * S)
    f_reg = font(reg_path, 12 * S)
    cw = 396 if lang == "zh" else 560

    name = "preview.png" if lang == "zh" else "preview-en.png"
    compose(os.path.join(OUT, name), [
        (card(i18n.t("app.short_title"), i18n.t("app.short_sub"),
              T.ACCENT_SHORT, f_bold, f_reg, cw), T.ACCENT_SHORT, cw),
        (card(i18n.t("app.long_title"), i18n.t("app.long_sub", i18n.actions()[0]),
              T.ACCENT_LONG, f_bold, f_reg, cw), T.ACCENT_LONG, cw),
    ])


if __name__ == "__main__":
    main()
