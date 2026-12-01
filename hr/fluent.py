# -*- coding: utf-8 -*-
"""Win11 Fluent 风格的自绘控件。

只用 tkinter + Pillow（系统自带/已有依赖），不引第三方 UI 库。
每个控件都是「画在 Canvas 上 + 自己处理鼠标」，外观统一、可控，
不依赖系统主题在 Win10/Win11 上的差异。

统一规格（对齐参考图）：
  * 卡片圆角 14，输入框类控件圆角 9，高度 32
  * 蓝色主色 #2563EB，浅蓝底 #EAF1FE
  * 所有圆角都用 3 倍超采样再缩回，避免 1:1 画圆出锯齿
"""
import math
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

from . import i18n

# ---- 配色：Win11 Fluent 浅色 ----
BG = "#F5F7FB"          # 窗口底色
SURFACE = "#FFFFFF"     # 卡片
BORDER = "#E5EAF2"      # 描边
TEXT = "#1E293B"        # 主文字
MUTED = "#64748B"       # 次要文字
ACCENT = "#2563EB"      # 主色蓝
ACCENT_D = "#1D4ED8"
ACCENT_L = "#EAF1FE"    # 浅蓝底
HOVER = "#F1F5F9"
SWITCH_OFF = "#CBD5E1"
SWITCH_OFF_HOVER = "#BFCADD"
SWITCH_ON = "#2563EB"
SWITCH_ON_HOVER = "#3B82F6"
FLASH_TINT = (147, 197, 253)   # 闪烁提示用的亮蓝（浅一档，暗底上也能一眼看到）

FIELD_H = 32            # 输入框统一高度
FIELD_R = 9             # 输入框圆角
# 输入框四级配色：静息 → 悬停 → 编辑中 → 禁用。
# 以前四态都画「白底 + #E5EAF2 细描边」，在同样白的卡片上几乎看不出这是个
# 能填的框，整页显得很淡。现在底比卡片白低一档、描边深两档，一眼就有
# 「凹进去的输入区」的手感；编辑时再加一圈浅蓝内环，提示当前在改这里。
FIELD_BG = "#F6F8FC"
FIELD_BG_ON = "#FFFFFF"
FIELD_BG_OFF = "#F9FAFC"
FIELD_BD = "#D3DEEE"
FIELD_BD_HOT = "#A6C0EB"
FIELD_BD_OFF = "#E7ECF4"
FIELD_RING = "#DBE7FD"      # 聚焦时贴着主色描边内侧的一圈浅蓝
SEG_SEL = "#DCE8FD"         # 时间框里被选中的那一格

_ICON_CACHE = {}
_IMG_CACHE = {}
_OPEN_FIELDS = []       # 正在编辑（打开了输入框）的控件，点空白处统一收起来


def _track(field):
    if field not in _OPEN_FIELDS:
        _OPEN_FIELDS.append(field)


def _untrack(field):
    try:
        _OPEN_FIELDS.remove(field)
    except ValueError:
        pass


def _in_widget(w, x_root, y_root):
    """点是否落在某个控件（输入框本体 / 正在编辑的字段）范围里。"""
    try:
        x0, y0 = w.winfo_rootx(), w.winfo_rooty()
        return (x0 <= x_root < x0 + w.winfo_width() and
                y0 <= y_root < y0 + w.winfo_height())
    except Exception:
        return False


def dismiss_editors(root, x_root=None, y_root=None):
    """点别处时：把还开着的输入框自动提交（数字生效、文字取消选中）。

    为什么要这么做：Tk 里点 Canvas 不会让 Entry 失焦，数字框会一直停在
    「选中全部文字」的状态，看着像是没保存；用户希望点一下就自动保存。

    判断用坐标而不是 winfo_containing：刚弹出来的 Entry 还没映射，
    winfo_containing 会返回 None，会把用户正要点进去的那个框误关掉。
    """
    under = None
    if x_root is not None:
        try:
            under = root.winfo_containing(x_root, y_root)
        except Exception:
            under = None
    for f in list(_OPEN_FIELDS):
        ent = getattr(f, "_entry", None)
        if ent is None:
            _untrack(f)
            continue
        if under is ent or under is f:
            continue
        if x_root is not None and (_in_widget(f, x_root, y_root)
                                   or _in_widget(ent, x_root, y_root)):
            continue
        try:
            f._commit()
        except Exception:
            _untrack(f)


def commit_all_editors():
    """保存前调用：还开着的输入框先提交，别把刚敲的数字丢掉。"""
    for f in list(_OPEN_FIELDS):
        ent = getattr(f, "_entry", None)
        if ent is None:
            _untrack(f)
            continue
        try:
            f._commit()
        except Exception:
            _untrack(f)


def _font(size=9, bold=False):
    if bold:
        return (i18n.font(), size, "bold")
    return (i18n.font(), size)


def _rounded(w, h, radius, fill=None, outline=None, width=1):
    """圆角矩形：3 倍超采样后缩回，边缘平滑（用于控件底，不是抠色窗口）。"""
    K = 3
    im = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, (w - 1) * K, (h - 1) * K], radius=radius * K,
                        fill=fill, outline=outline, width=width * K)
    return im.resize((w, h), Image.LANCZOS)


def _round_card_img(w, h):
    """圆角白卡片底：3 倍超采样，带一层很淡的下阴影。"""
    K = 3
    im = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # 阴影只露底部 3px，不能糊成一片，否则窗口底色上会脏
    d.rounded_rectangle([1 * K, 4 * K, (w - 2) * K, (h - 1) * K],
                        radius=14 * K, fill=(198, 209, 226, 78))
    d.rounded_rectangle([0, 0, (w - 1) * K, (h - 1) * K],
                        radius=14 * K, fill=SURFACE,
                        outline="#E9EEF7", width=1 * K)
    return im.resize((w, h), Image.LANCZOS)


_POPUP_KEY = "#FF00FE"      # 下拉弹层的抠色（弹层是独立窗口，要抠圆角）


def _popup_card(w, h, r=10):
    """下拉弹层底：硬边圆角 + 1px 边框，四角外涂成抠色。

    不能抗锯齿 —— 半透明边会被抠色残留成粉边。
    """
    im = Image.new("RGB", (w, h), (255, 0, 254))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill="#D8E0EC")
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=max(1, r - 1), fill=SURFACE)
    return im


def _pol(cx, cy, r, deg):
    """极坐标 → 直角坐标（0° 在 3 点方向，角度顺时针，和 PIL 一致）。"""
    a = math.radians(deg)
    return (cx + r * math.cos(a), cy + r * math.sin(a))


def _icon_img(name, size, color, lw=None):
    """线性图标（返回 PIL 图）。

    统一在 100×100 的设计网格里画，所有坐标乘 u 换算到实际画布，
    换尺寸时只缩放不重画 —— 这样 16px 和 38px 的图标形状完全一致。

    8 倍超采样再 LANCZOS 缩回：3 倍在 16~18px 上还是能看出阶梯，
    8 倍基本和矢量一样干净。
    线宽取「尺寸的 8%」（18px → 约 1.45px）：再细就发虚，再粗就糊成团。
    lw 可以覆盖：白色小卡片上的菜单图标要略粗一点才看得清。
    """
    K = 8
    s = size * K
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = color
    u = s / 100.0
    px = lw if lw else min(3.0, max(1.15, size * 0.080))
    w = max(1, int(round(px * K)))
    cx = cy = s / 2.0

    if name == "alarm":
        # 闹钟：表盘 + 指针 + 两只铃耳 + 底座两只脚（「提醒」用它最直白）
        r = 34.0 * u
        cy = 50.0 * u
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
        d.line([cx, cy, cx, cy - r * 0.56], fill=c, width=w)
        d.line([cx, cy, cx + r * 0.40, cy], fill=c, width=w)
        for sx in (-1, 1):
            ang = 202 if sx < 0 else 338
            d.line([_pol(cx, cy, r * 0.99, ang), _pol(cx, cy, r * 1.14, ang)],
                   fill=c, width=w + int(round(0.25 * K)))
        for sx in (-1, 1):
            a1, a2 = (60, 52) if sx < 0 else (120, 128)
            d.line([_pol(cx, cy, r * 0.98, a1), _pol(cx, cy, r * 1.13, a2)],
                   fill=c, width=w)

    elif name == "gear":
        # 齿轮：梯形齿的外轮廓 + 中心孔（描边式，不依赖底色才能挖洞）
        # 外径统一到 72 格 —— 之前画到 94，在菜单里比别的图标大一圈
        n, ro, ri, hub = 8, 36.0 * u, 27.0 * u, 13.0 * u
        step = 360.0 / n
        pts = []
        for i in range(n):
            a = i * step - 90
            pts.append(_pol(cx, cy, ri, a - step * 0.50))
            pts.append(_pol(cx, cy, ro, a - step * 0.25))
            pts.append(_pol(cx, cy, ro, a + step * 0.25))
            pts.append(_pol(cx, cy, ri, a + step * 0.50))
        d.polygon(pts, outline=c, width=w)
        d.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], outline=c, width=w)

    elif name == "bell":
        # 铃铛：半圆顶 + 两条直边 + 底沿 + 铃舌（线性，不再是实心块）
        bw, top, bot = 32.0 * u, 16.0 * u, 70.0 * u
        d.arc([cx - bw, top, cx + bw, top + 2 * bw], 180, 360, fill=c, width=w)
        d.line([cx - bw, top + bw, cx - bw, bot], fill=c, width=w)
        d.line([cx + bw, top + bw, cx + bw, bot], fill=c, width=w)
        d.line([cx - bw - 4 * u, bot, cx + bw + 4 * u, bot], fill=c, width=w)
        r = 5.6 * u
        d.ellipse([cx - r, bot + 9 * u - r, cx + r, bot + 9 * u + r], fill=c)

    elif name == "sliders":
        # 推子：三条横轨，滑钮各自停在不同位置 —— 一眼就是「可调」
        x0, x1, k = 13.0 * u, 87.0 * u, 8.4 * u
        for fy, fk in ((24.0, 64.0), (50.0, 37.0), (76.0, 70.0)):
            y, kx = fy * u, fk * u
            d.line([x0, y, kx - k - w * 0.5, y], fill=c, width=w)
            d.line([kx + k + w * 0.5, y, x1, y], fill=c, width=w)
            d.ellipse([kx - k, y - k, kx + k, y + k], outline=c, width=w)

    elif name == "info":
        m = 14.0 * u
        d.ellipse([m, m, s - m, s - m], outline=c, width=w)
        r, cy_dot = 5.8 * u, 31.0 * u
        d.ellipse([cx - r, cy_dot - r, cx + r, cy_dot + r], fill=c)
        d.line([cx, 44.0 * u, cx, 72.0 * u], fill=c, width=w)

    elif name == "sparkle":
        d.line([cx, 14 * u, cx, 32 * u], fill=c, width=w)
        d.line([cx, 68 * u, cx, 86 * u], fill=c, width=w)
        d.line([14 * u, cy, 32 * u, cy], fill=c, width=w)
        d.line([68 * u, cy, 86 * u, cy], fill=c, width=w)
        r = 6 * u
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)

    elif name == "sun":
        r = 17.0 * u
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
        for i in range(8):
            a = i * 45
            d.line([_pol(cx, cy, 26 * u, a), _pol(cx, cy, 36 * u, a)],
                   fill=c, width=w)

    elif name == "power":
        r = 35.0 * u
        d.arc([cx - r, cy - r, cx + r, cy + r], -60, 240, fill=c, width=w)
        d.line([cx, cy - r, cx, cy - 4 * u], fill=c, width=w)

    elif name == "reset":
        # 逆时针回环箭头：恢复默认
        r, ang = 34.0 * u, 35.0
        d.arc([cx - r, cy - r, cx + r, cy + r], ang, 330, fill=c, width=w)
        px, py = _pol(cx, cy, r, ang)
        ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        tx, ty = -uy, ux          # 切向：角度增大的方向
        d.polygon([(px + 7 * u * ux, py + 7 * u * uy),
                   (px - 6 * u * ux - 7 * u * tx, py - 6 * u * uy - 7 * u * ty),
                   (px - 6 * u * ux + 7 * u * tx, py - 6 * u * uy + 7 * u * ty)],
                  fill=c)

    elif name == "clock":
        r = 35.0 * u
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
        d.line([cx, cy, cx, cy - r * 0.52], fill=c, width=w)
        d.line([cx, cy, cx + r * 0.42, cy], fill=c, width=w)

    elif name == "play":
        d.polygon([(31 * u, 20 * u), (31 * u, 80 * u), (79 * u, 50 * u)],
                  fill=c)

    elif name == "pause":
        d.rounded_rectangle([27 * u, 21 * u, 43 * u, 79 * u], radius=4 * u,
                            fill=c)
        d.rounded_rectangle([57 * u, 21 * u, 73 * u, 79 * u], radius=4 * u,
                            fill=c)

    elif name == "cup":
        # 咖啡杯：梯形杯身 + 杯口 + 右手柄 + 底碟（「专注」用它最好懂）
        d.line([19 * u, 24 * u, 26 * u, 68 * u], fill=c, width=w)
        d.line([26 * u, 68 * u, 60 * u, 68 * u], fill=c, width=w)
        d.line([60 * u, 68 * u, 67 * u, 24 * u], fill=c, width=w)
        d.line([19 * u, 24 * u, 67 * u, 24 * u], fill=c, width=w)
        d.arc([58 * u, 30 * u, 86 * u, 56 * u], 270, 90, fill=c, width=w)
        d.line([13 * u, 78 * u, 73 * u, 78 * u], fill=c, width=w)

    elif name == "quit":
        # 退出：门框三边（右侧开着）+ 箭头从门里穿出去
        d.line([14 * u, 14 * u, 14 * u, 86 * u], fill=c, width=w)
        d.line([14 * u, 14 * u, 38 * u, 14 * u], fill=c, width=w)
        d.line([14 * u, 86 * u, 38 * u, 86 * u], fill=c, width=w)
        d.line([28 * u, 50 * u, 86 * u, 50 * u], fill=c, width=w)
        d.line([72 * u, 37 * u, 86 * u, 50 * u], fill=c, width=w)
        d.line([72 * u, 63 * u, 86 * u, 50 * u], fill=c, width=w)

    elif name == "focus":
        # 月亮：专注 / 免打扰（旧键名，留着兼容）
        d.pieslice([14 * u, 14 * u, 86 * u, 86 * u], 55, 305, fill=c)
        d.ellipse([44 * u, 6 * u, 100 * u, 62 * u], fill=(0, 0, 0, 0))

    elif name == "folder":
        # 文件夹：左上角要有一段「抬起」的舌片，否则 18px 下只是个方框
        d.polygon([(14 * u, 82 * u), (14 * u, 18 * u), (42 * u, 18 * u),
                   (50 * u, 31 * u), (86 * u, 31 * u), (86 * u, 82 * u)],
                  outline=c, width=w)

    elif name == "logout":
        d.line([14 * u, 14 * u, 14 * u, 86 * u], fill=c, width=w)
        d.line([14 * u, 14 * u, 42 * u, 14 * u], fill=c, width=w)
        d.line([14 * u, 86 * u, 42 * u, 86 * u], fill=c, width=w)
        d.line([48 * u, cy, 86 * u, cy], fill=c, width=w)
        d.line([73 * u, cy - 9 * u, 86 * u, cy], fill=c, width=w)
        d.line([73 * u, cy + 9 * u, 86 * u, cy], fill=c, width=w)

    else:
        # 未知名字给个占位圆，至少不会画成空白
        d.ellipse([22 * u, 22 * u, 78 * u, 78 * u], outline=c, width=w)

    return im.resize((size, size), Image.LANCZOS)


def _line_icon(name, size, color):
    """带缓存的线性图标（ImageTk 版）。"""
    key = (name, color, size)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    _ICON_CACHE[key] = ImageTk.PhotoImage(_icon_img(name, size, color))
    return _ICON_CACHE[key]


class Button(tk.Canvas):
    """圆角按钮：比 tk.Button 干净，Win11 风格主/次按钮。"""

    _IMG = {}

    def __init__(self, parent, text, command, primary=False, width=None,
                 height=38, pad=20, icon=None):
        f = tkfont.Font(root=parent, font=_font(9, primary))
        self._icon = icon
        self._label = text
        w_icon = 20 if icon else 0
        if width is None:
            width = int(f.measure(text) + pad * 2 + w_icon)
        self.w, self.h = width, height
        self.command = command
        self.primary = primary
        tk.Canvas.__init__(self, parent, width=width, height=height,
                           bg=SURFACE, highlightthickness=0, bd=0, cursor="hand2")
        key = (primary, width, height)
        if key not in Button._IMG:
            Button._IMG[key] = (
                ImageTk.PhotoImage(self._img(False)),
                ImageTk.PhotoImage(self._img(True)))
        self._normal, self._hover = Button._IMG[key]
        self._img_id = self.create_image(0, 0, anchor="nw", image=self._normal)
        self._draw_text(primary)
        self.bind("<Enter>", lambda e: self.itemconfigure(self._img_id,
                                                          image=self._hover))
        self.bind("<Leave>", lambda e: self.itemconfigure(self._img_id,
                                                          image=self._normal))
        self.bind("<Button-1>", lambda e: self._invoke())

    def _draw_text(self, primary):
        fg = "#FFFFFF" if primary else TEXT
        if self._icon:
            im = self._icon_photo(fg)
            total = 18 + 6 + tkfont.Font(root=self, font=_font(9, primary)).measure(
                self._label)
            x = (self.w - total) // 2
            self.create_image(x, self.h // 2, anchor="w", image=im)
            self.create_text(x + 24, self.h // 2, anchor="w", text=self._label,
                             fill=fg, font=_font(9, primary))
        else:
            self.create_text(self.w // 2, self.h // 2, text=self._label,
                             fill=fg, font=_font(9, primary))

    def _icon_photo(self, color):
        key = ("btn", self._icon, color)
        if key not in _ICON_CACHE:
            _ICON_CACHE[key] = _line_icon(self._icon, 17, color)
        return _ICON_CACHE[key]

    def _img(self, hover):
        if self.primary:
            bg = ACCENT_D if hover else ACCENT
            outline = None
        else:
            bg = HOVER if hover else "#FFFFFF"
            outline = "#CBD5E1" if hover else "#DCE3EE"
        return _rounded(self.w, self.h, 10, fill=bg, outline=outline, width=1)

    def _invoke(self):
        if self.command:
            self.command()


def _mix(c1, c2, t):
    """两色线性插值，t=0 取 c1、t=1 取 c2。颜色可传 (r,g,b) 或 '#RRGGBB'。"""
    def rgb(c):
        if isinstance(c, str):
            c = c.lstrip("#")
            return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
        return c
    a, b = rgb(c1), rgb(c2)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _toggle_img(on, w, h, hover=False, tint=0.0):
    """开关图：6 倍超采样后缩小，边缘平滑无锯齿。

    白色滑块要「干净地压在蓝底上」：
      * 滑块只留 1.5px 内边距 —— 之前留 2px，缩到 24px 高时滑块顶上
        露出一条蓝边，看着像没盖住；
      * 滑块外沿补一道 0.5px 的浅灰描边，缩放后的过渡像素落在灰白之间，
        不再和蓝色混出一圈脏边。

    tint 是「闪烁提示」用的：把轨道往亮蓝方向提，tint=1 最亮。
    轨道变亮比整块闪白温和，也不会有硬切帧的突兀感。
    """
    K = 6
    im = Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if on:
        color = SWITCH_ON_HOVER if hover else SWITCH_ON
    else:
        color = SWITCH_OFF_HOVER if hover else SWITCH_OFF
    if tint > 0:
        color = _mix(color, FLASH_TINT, tint)
    r = h / 2.0
    d.rounded_rectangle([0, 0, (w - 1) * K, (h - 1) * K], radius=r * K,
                        fill=color)
    cx = (w - r) if on else r
    cy = h / 2.0
    kr = r - 1.5
    d.ellipse([(cx - kr) * K, (cy - kr) * K,
               (cx + kr) * K, (cy + kr) * K],
              fill=(255, 255, 255, 255), outline=(236, 241, 249, 255),
              width=max(1, K // 2))
    return im.resize((w, h), Image.LANCZOS)


class Toggle(tk.Canvas):
    """现代化开关：圆角轨道 + 圆形滑块，点一下切换。"""

    _imgs = {}

    def __init__(self, parent, variable, on_change=None, width=44, height=24):
        tk.Canvas.__init__(self, parent, width=width, height=height, bg=SURFACE,
                           highlightthickness=0, bd=0, cursor="hand2")
        self.var = variable
        self.on_change = on_change
        self.w, self.h = width, height
        key = (width, height)
        if key not in Toggle._imgs:
            Toggle._imgs[key] = tuple(
                ImageTk.PhotoImage(_toggle_img(on, width, height, hv))
                for on in (False, True) for hv in (False, True))
        self._off, self._off_h, self._on, self._on_h = Toggle._imgs[key]
        self._hover = False
        self._img_id = self.create_image(0, 0, anchor="nw", image=self._off)
        self._sync()
        self.bind("<Button-1>", self._toggle)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        variable.trace("w", lambda *a: self._sync())

    def _set_hover(self, on):
        self._hover = on
        self._sync()

    def _sync(self):
        on = bool(self.var.get())
        if on:
            img = self._on_h if self._hover else self._on
        else:
            img = self._off_h if self._hover else self._off
        self.itemconfigure(self._img_id, image=img)

    def _toggle(self, e):
        new = not bool(self.var.get())
        self.var.set(new)
        if self.on_change:
            self.on_change(new)

    def flash(self, rounds=3):
        """闪两下提醒用户「先点这里」。

        做法是逐帧把轨道往亮蓝里提一点再落回来，不缩放、不移动，
        所以不会带动旁边的布局，也没有硬切的跳帧感。
        正在闪的时候再点一次不会叠加，直接忽略。
        """
        if getattr(self, "_flashing", False):
            return
        self._flashing = True
        on = bool(self.var.get())
        # 一轮 5 帧、每帧 70ms：闪三下大约 1 秒，够抓眼睛又不至于烦人
        steps = [0.0, 0.55, 1.0, 0.6, 0.2]
        frames = []
        for _ in range(max(1, rounds)):
            frames.extend(steps)
        frames.append(0.0)
        try:
            # 帧图必须挂在实例上，否则 PhotoImage 会被回收成空白
            self._flash_imgs = [ImageTk.PhotoImage(
                _toggle_img(on, self.w, self.h, False, t)) for t in frames]
        except Exception as exc:
            # 闪烁只是提示，画不出来就算了，但要留一条日志，别再静默失败
            self._flashing = False
            try:
                from . import log
                log.write("toggle flash failed: %r" % (exc,))
            except Exception:
                pass
            return

        def step(i=0):
            if not self.winfo_exists():
                self._flashing = False
                return
            if i >= len(self._flash_imgs):
                self._flashing = False
                self._flash_imgs = None
                self._sync()
                return
            self.itemconfigure(self._img_id, image=self._flash_imgs[i])
            self.after(70, step, i + 1)

        step()


class _Field(tk.Canvas):
    """输入框类控件的公共底：圆角白底 + 悬停描边变蓝。"""

    def __init__(self, parent, width, height=FIELD_H):
        tk.Canvas.__init__(self, parent, width=width, height=height, bg=SURFACE,
                           highlightthickness=0, bd=0)
        self.w, self.h = width, height
        self._hot = False
        self._focus = False       # 正在编辑时边框固定蓝色，给个明确的输入态
        self._enabled = True
        # 被禁用时点上来要干点什么（比如闪烁上面那个开关），由页面自己挂
        self.on_disabled_click = None
        self._bg_id = None
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)

    def _click_guard(self):
        """返回 True 表示这次点击已被拦下（控件处于禁用态）。

        禁用控件被点，什么反馈都没有的话，用户只会觉得「点了没反应」；
        这里统一回调出去，让上层提示该先打开哪个开关。
        """
        if getattr(self, "_enabled", True):
            return False
        cb = getattr(self, "on_disabled_click", None)
        if cb:
            try:
                cb()
            except Exception:
                pass
        return True

    def _enter(self, e=None):
        self._hot = True
        self._paint_bg()

    def _leave(self, e=None):
        self._hot = False
        self._paint_bg()

    def _fill(self):
        """当前该用的底色：被禁用最暗、编辑/悬停提亮成纯白，静息是浅灰蓝。"""
        if not getattr(self, "_enabled", True):
            return FIELD_BG_OFF
        if self._hot or self._focus:
            return FIELD_BG_ON
        return FIELD_BG

    def _paint_bg(self):
        on = getattr(self, "_enabled", True)
        state = ("focus" if self._focus else
                 ("hot" if self._hot else ("off" if not on else "idle")))
        key = ("fld2", self.w, self.h, state)
        if key not in _IMG_CACHE:
            bd = {"focus": ACCENT, "hot": FIELD_BD_HOT,
                  "off": FIELD_BD_OFF}.get(state, FIELD_BD)
            im = _rounded(self.w, self.h, FIELD_R, fill=self._fill(),
                          outline=bd, width=1)
            if state == "focus":
                # 贴着蓝边内侧的一圈浅蓝：只有 1px，但放大镜似的把「正在
                # 输入」这件事点明了，比单纯换个深边框更像 Win11 的焦点态
                im.alpha_composite(
                    _rounded(self.w - 2, self.h - 2, max(3, FIELD_R - 1),
                             outline=FIELD_RING, width=1), (1, 1))
            _IMG_CACHE[key] = ImageTk.PhotoImage(im)
        self.delete("fldbg")
        self._bg_id = self.create_image(0, 0, anchor="nw",
                                        image=_IMG_CACHE[key], tags="fldbg")
        self.tag_lower("fldbg")


class NumStepper(_Field):
    """数字选择器：中间数字，右侧上下小箭头。

    点数字区可以直接键盘输入（敲 90 就跳到 90 分钟，不用按几十次箭头），
    点箭头仍是 +1/-1，滚轮也还能微调。
    """

    def __init__(self, parent, variable, lo, hi, width=76, height=FIELD_H,
                 suffix="", on_change=None):
        # 中文「分钟」比英文宽，固定 76px 会让末尾被右侧箭头区盖住。
        # 按最大取值 + 后缀实测宽度，保证任何语言都不截断。
        # 字号说明：数字用 11、单位用 10，和下拉框的 10 号字是一档，
        # 以前数字 12 / 下拉 9，同一行里两种字高看着很跳。
        try:
            f = tkfont.Font(root=parent, font=_font(11))
            fs = tkfont.Font(root=parent, font=_font(10))
            need = (f.measure(str(hi)) + 4 + fs.measure(suffix)
                    + 12 + 22 + 8)
            width = max(width, int(need))
        except Exception:
            pass
        _Field.__init__(self, parent, width, height)
        self.var, self.lo, self.hi = variable, lo, hi
        self._enabled = True
        self.suffix = suffix
        self.on_change = on_change
        self.arrow_x = width - 22
        self._arrow_hover = None
        self._entry = None
        self._pill_img = None   # 箭头区悬停底的图，第一次用到才画
        self._draw()
        self.bind("<Button-1>", self._click)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", self._leave)
        variable.trace("w", lambda *a: self._draw())

    def _value(self):
        try:
            return int(self.var.get())
        except (ValueError, tk.TclError):
            return self.lo

    def _draw(self):
        self.delete("all")
        self._paint_bg()
        on = self._enabled
        editing = self._entry is not None
        # 数字（左侧） + 单位（灰）
        num = str(self._value())
        if not editing:
            self.create_text(12, self.h // 2, anchor="w", text=num,
                             fill=TEXT if on else MUTED, font=_font(11))
            if self.suffix:
                nw = tkfont.Font(root=self, font=_font(11)).measure(num)
                self.create_text(12 + nw + 4, self.h // 2, anchor="w",
                                 text=self.suffix,
                                 fill=MUTED if on else "#B6C0CE", font=_font(10))
        # 上下箭头：细线折角，比实心三角干净；鼠标压到箭头区时先垫一块
        # 浅蓝小圆角，让人知道「这一小块是可以点的」，Feedback 更明确。
        if on and self._arrow_hover:
            if self._pill_img is None:
                self._pill_img = ImageTk.PhotoImage(
                    _rounded(20, max(10, self.h - 10), 7, fill=ACCENT_L))
            self.create_image(self.w - 22, 5, anchor="nw",
                              image=self._pill_img)
        cx = self.w - 12
        up = ACCENT if (self._arrow_hover == "up" and on) else (
            "#7C8CA3" if on else "#D2D9E5")
        dn = ACCENT if (self._arrow_hover == "down" and on) else (
            "#7C8CA3" if on else "#D2D9E5")
        self.create_line(cx - 4, self.h // 2 - 4, cx, self.h // 2 - 8,
                         cx + 4, self.h // 2 - 4, fill=up, width=2,
                         capstyle="round", joinstyle="round")
        self.create_line(cx - 4, self.h // 2 + 4, cx, self.h // 2 + 8,
                         cx + 4, self.h // 2 + 4, fill=dn, width=2,
                         capstyle="round", joinstyle="round")

    def set_enabled(self, on):
        if not on:
            self._cancel()      # 被关掉时正在输入就先退出编辑，别留一个白框
        self._enabled = bool(on)
        if not self._enabled:
            self._arrow_hover = None
        self._draw()

    def cget(self, key):
        if key == "state":
            return "normal" if self._enabled else "disabled"
        return tk.Canvas.cget(self, key)

    def _set_arrow(self, v):
        if v != self._arrow_hover:
            self._arrow_hover = v
            self._draw()

    def _motion(self, e):
        if not self._enabled:
            return
        if e.x < self.arrow_x:
            self._set_arrow(None)
            self.configure(cursor="")
        else:
            self._set_arrow("up" if e.y < self.h // 2 else "down")
            # 只有箭头区能点，光标就在这块变成小手，别让整框都像可点
            self.configure(cursor="hand2")

    def _leave(self, e=None):
        _Field._leave(self, e)
        self._set_arrow(None)
        self.configure(cursor="")

    def _step(self, d):
        if not self._enabled:
            return
        v = max(self.lo, min(self.hi, self._value() + d))
        if v != self._value():
            self.var.set(v)
            if self.on_change:
                self.on_change(v)

    def _click(self, e):
        self.focus_set()
        if self._click_guard():
            return
        if e.x >= self.arrow_x:
            self._step(1 if e.y < self.h // 2 else -1)
        else:
            self._begin_edit()

    # ---------- 键盘输入 ----------
    def _begin_edit(self):
        if self._entry is not None or not self._enabled:
            return
        self._focus = True
        self._draw()
        ent = tk.Entry(self, justify="left", relief="flat", bd=0,
                       bg=self._fill(), fg=TEXT, insertbackground=ACCENT,
                       font=_font(11), highlightthickness=0)
        ent.insert(0, str(self._value()))
        try:
            lh = tkfont.Font(root=self, font=_font(11)).metrics("linespace")
        except Exception:
            lh = 18
        eh = min(self.h - 2, lh + 2)
        # x=11：Entry 内部还有 1px 内边距，落点正好和非编辑态那个 x=12 对齐，
        # 不然点进去数字会「跳」3px 到左边
        ent.place(x=11, y=max(1, (self.h - eh) // 2),
                  width=max(18, self.arrow_x - 15), height=eh)
        self._entry = ent
        ent.focus_set()
        ent.selection_range(0, "end")
        ent.icursor("end")
        ent.bind("<KeyRelease>", self._filter)
        # 输入框是 Canvas 的子控件，事件不会冒泡到父画布上：
        # 不在这里单独绑一次滚轮，点开输入后滚轮就彻底失效了。
        ent.bind("<MouseWheel>", self._wheel)
        ent.bind("<Return>", lambda ev: self._commit())
        ent.bind("<KP_Enter>", lambda ev: self._commit())
        ent.bind("<Escape>", lambda ev: self._cancel())
        ent.bind("<FocusOut>", lambda ev: self._commit())
        _track(self)

    def _filter(self, event=None):
        """只允许数字，最多 4 位。

        注意：绑定到 <KeyRelease> 时 Tk 传进来的是 Event，不是 Entry；
        以前这里写成 _filter(self, ent) 再用 ent.get()，每次敲键都会抛
        AttributeError（日志里一直有），过滤其实从没生效过。
        """
        ent = self._entry
        if ent is None:
            return
        try:
            s = ent.get()
        except tk.TclError:
            return
        clean = "".join(c for c in s if c.isdigit())[:4]
        if clean != s:
            pos = ent.index("insert")
            ent.delete(0, "end")
            ent.insert(0, clean)
            ent.icursor(min(pos, len(clean)))

    def _commit(self):
        ent = self._entry
        if ent is None:
            _untrack(self)
            return
        self._entry = None
        _untrack(self)
        try:
            text = ent.get()
        except tk.TclError:
            text = ""
        try:
            ent.destroy()
        except tk.TclError:
            pass
        self._focus = False
        try:
            v = int("".join(c for c in text if c.isdigit()))
        except ValueError:
            v = self._value()
        v = max(self.lo, min(self.hi, v))
        if v != self._value():
            self.var.set(v)
            if self.on_change:
                self.on_change(v)
        self._draw()

    def _cancel(self):
        ent = self._entry
        if ent is None:
            _untrack(self)
            return
        self._entry = None
        _untrack(self)
        try:
            ent.destroy()
        except tk.TclError:
            pass
        self._focus = False
        self._draw()

    def _wheel(self, e):
        """滚轮 ±1；按住 Ctrl 一次 ±5，45 分钟调到 60 不用滚半天。

        被禁用时滚轮也调不动，干脆也给个提示（闪一下上面那个开关），
        总比「滚了半天没反应」好。
        """
        if not self._enabled:
            self._click_guard()
            return "break"
        ent = self._entry
        step = 5 if (getattr(e, "state", 0) & 0x0004) else 1
        self._step(step if e.delta > 0 else -step)
        if ent is not None:
            try:
                ent.delete(0, "end")
                ent.insert(0, str(self._value()))
                ent.selection_range(0, "end")
                ent.icursor("end")
            except tk.TclError:
                pass
        return "break"


class TimeField(_Field):
    """时间框：时、分是两块独立的小格，点哪块就调哪块。

    以前整框就是一个输入框，塞着「13:30」，点哪儿都只有一个光标，用户
    分不清「我现在调的是小时还是分钟」，滚轮也只好靠坐标去猜。现在画成
    [13] : [30] 两块：点「13」只选中小时，点「30」只选中分钟，滚轮跟着
    选中的那块走，一眼就知道在改什么。

    输入约定：
      - 单击某块：选中该块并就地编辑，直接敲数字就替换；
      - 块内只收 2 位数字，打完回车 / 点别处确认，Esc 放弃；
      - 按 Tab 跳到另一块，方便连着改时和分；
      - 不在编辑时，滚轮调选中的那块；没选就整体 ±5 分钟。
    """

    SEG_W = 22          # 单块宽度（两位数字 + 左右各 3px）
    COL_W = 5           # 中间冒号占的宽度
    PAD = 9             # 左右留白

    def __init__(self, parent, variable, width=None, height=FIELD_H):
        # 每块宽度按当前字体实测「两位数字」再留 4px，而不是写死 22：
        # 中文用雅黑、英文用 Segoe UI，同一个 11 号字宽差 2~3px，写死就会
        # 出现「08 : 00」这种冒号两边空一大截的样子（英文尤其明显）。
        try:
            f = tkfont.Font(root=parent, font=_font(11))
            self.SEG_W = max(16, f.measure("00") + 4)
        except Exception:
            self.SEG_W = self.SEG_W
        w = width or (self.SEG_W * 2 + self.COL_W + self.PAD * 2)
        _Field.__init__(self, parent, w, height)
        self.configure(cursor="xterm")   # 能打字，就用文本光标，别用小手
        self.var = variable
        self.part = None
        self._idle = None
        self._entry = None
        self._editing = None       # 正在编辑哪一块："h" / "m"
        self._draw()
        self.bind("<Button-1>", self._click)
        self.bind("<MouseWheel>", self._wheel)
        variable.trace("w", lambda *a: self._draw())

    # ---------- 几何 ----------
    def _seg_x(self):
        """两块各自的左边界。"""
        x0 = (self.w - (self.SEG_W * 2 + self.COL_W)) // 2
        return {"h": x0, "m": x0 + self.SEG_W + self.COL_W}

    def _part_at(self, x):
        return "h" if x < self._seg_x()["m"] else "m"

    # ---------- 值与绘制 ----------
    def _parse(self):
        try:
            hh, mm = str(self.var.get()).strip().split(":")
            return int(hh), int(mm)
        except Exception:
            return 8, 0

    def _draw(self):
        self.delete("all")
        self._paint_bg()
        hh, mm = self._parse()
        xs = self._seg_x()
        live = self._editing if self._entry is not None else None
        on = getattr(self, "_enabled", True)
        for part, val in (("h", hh), ("m", mm)):
            x = xs[part]
            if self._entry is None and part == self.part:
                # 选中的那块垫一层浅蓝，告诉用户「滚轮现在改这里」
                key = ("tsel", self.SEG_W, self.h)
                if key not in _IMG_CACHE:
                    _IMG_CACHE[key] = ImageTk.PhotoImage(
                        _rounded(self.SEG_W, max(8, self.h - 12), 6,
                                 fill=SEG_SEL))
                self.create_image(x, 6, anchor="nw", image=_IMG_CACHE[key])
            if part == live:
                continue          # 正在编辑的那块由 Entry 自己显示
            self.create_text(x + self.SEG_W // 2, self.h // 2,
                             text="%02d" % val,
                             fill=("#B6C0CE" if not on else
                                   (ACCENT if part == self.part else TEXT)),
                             font=_font(11))
        self.create_text(xs["h"] + self.SEG_W + self.COL_W // 2, self.h // 2,
                         text=":", fill=MUTED if on else "#CBD5E1",
                         font=_font(11))

    def set_enabled(self, on):
        """关掉免打扰/生效时段相关开关时，把时间框一起调暗。

        以前这里靠上层 `configure(state="disabled")` 兜底，但 Canvas 根本
        没有 state 这一项，结果开关关了、时间框还是黑字，看着像还能改。
        """
        if not on:
            self._cancel()
        self._enabled = bool(on)
        if not self._enabled:
            self.part = None
        self._draw()

    def cget(self, key):
        if key == "state":
            return "normal" if getattr(self, "_enabled", True) else "disabled"
        return tk.Canvas.cget(self, key)

    # ---------- 点击 / 编辑 ----------
    def _click(self, e):
        if self._click_guard():
            return "break"
        self._begin_edit(self._part_at(e.x))
        return "break"

    def _begin_edit(self, part):
        if self._entry is not None:
            self._commit()        # 已经在编辑另一块，先把它落到值上
        self.part = part
        self._editing = part
        self._focus = True
        self._draw()
        hh, mm = self._parse()
        e = tk.Entry(self, justify="center", relief="flat", bd=0,
                     bg=SEG_SEL, fg=ACCENT, insertbackground=ACCENT,
                     selectbackground=ACCENT, selectforeground="#FFFFFF",
                     font=_font(11), highlightthickness=0)
        e.insert(0, "%02d" % (hh if part == "h" else mm))
        try:
            lh = tkfont.Font(root=self, font=_font(11)).metrics("linespace")
        except Exception:
            lh = 22
        eh = min(self.h - 2, lh + 2)
        xs = self._seg_x()
        e.place(x=xs[part], y=max(1, (self.h - eh) // 2),
                width=self.SEG_W, height=eh)
        self._entry = e
        _track(self)
        e.focus_set()
        e.selection_range(0, 2)
        e.icursor(2)
        e.bind("<KeyRelease>", self._filter)
        e.bind("<MouseWheel>", self._wheel)
        e.bind("<Return>", lambda ev: self._commit())
        e.bind("<KP_Enter>", lambda ev: self._commit())
        e.bind("<Escape>", lambda ev: self._cancel())
        e.bind("<Tab>", lambda ev: self._tab())
        e.bind("<FocusOut>", lambda ev: self._commit())

    def _tab(self):
        """Tab 跳到另一块，连着改时和分不用再点一次。"""
        part = "m" if self._editing == "h" else "h"
        self._commit()
        self.after(10, lambda: self._begin_edit(part))
        return "break"

    def _filter(self, e):
        """块内只收数字，最多 2 位。"""
        s = e.get()
        clean = "".join(c for c in s if c.isdigit())[:2]
        if clean != s:
            e.delete(0, "end")
            e.insert(0, clean)
            e.icursor("end")

    def _commit(self):
        e = self._entry
        if e is None:
            _untrack(self)
            return
        part = self._editing
        self._entry = None            # 先置空，避免 destroy 触发 FocusOut 再进来
        self._editing = None
        _untrack(self)
        try:
            text = e.get()
        except tk.TclError:
            text = ""
        try:
            e.destroy()
        except tk.TclError:
            pass
        self._focus = False
        hh, mm = self._parse()
        digits = "".join(ch for ch in text if ch.isdigit())
        if digits:
            v = int(digits)
            if part == "h":
                hh = min(23, v)
            elif part == "m":
                mm = min(59, v)
        new = "%02d:%02d" % (hh, mm)
        self.part = None
        if new != str(self.var.get()):
            self.var.set(new)
            cb = getattr(self, "_hr_activity", None)
            if cb:
                try:
                    cb()
                except Exception:
                    pass
        self._draw()

    def _cancel(self):
        e = self._entry
        self._entry = None
        self._editing = None
        _untrack(self)
        if e is not None:
            try:
                e.destroy()
            except tk.TclError:
                pass
        self._focus = False
        self.part = None
        self._draw()

    # ---------- 滚轮 ----------
    def _touch(self):
        if self._idle:
            try:
                self.after_cancel(self._idle)
            except Exception:
                pass
        self._idle = self.after(3000, self._deselect)
        self._draw()

    def _deselect(self):
        self._idle = None
        if self._entry is not None:
            return                # 正在编辑就别偷偷取消选中
        self.part = None
        self._draw()

    def _wheel(self, e):
        """滚轮：调选中的那块；没选就整体 ±5 分钟。编辑态也生效。"""
        if not getattr(self, "_enabled", True):
            return "break"
        hh, mm = self._parse()
        d = 1 if e.delta > 0 else -1
        part = self.part or self._editing
        if part == "h":
            hh = (hh + d) % 24
        elif part == "m":
            step = 1 if (getattr(e, "state", 0) & 0x0004) else 5
            mm = (mm + step * d) % 60
        else:
            mins = (hh * 60 + mm + 5 * d) % 1440
            hh, mm = mins // 60, mins % 60
        new = "%02d:%02d" % (hh, mm)
        self.var.set(new)
        ent = self._entry
        if ent is not None and self._editing:
            v = hh if self._editing == "h" else mm
            try:
                ent.delete(0, "end")
                ent.insert(0, "%02d" % v)
                ent.selection_range(0, "end")
                ent.icursor("end")
            except tk.TclError:
                pass
        self._touch()
        return "break"


F_ACCENT_L = ACCENT_L


class TextField(_Field):
    """单行文字输入：圆角白框 + 灰色占位提示。

    文字直接绑在 StringVar 上，不需要「提交」；点空白处只是让它失焦，
    蓝色聚焦边框和文字选中会一起消失，不会一直挂着。
    """

    def __init__(self, parent, variable, width=220, height=FIELD_H,
                 placeholder=""):
        _Field.__init__(self, parent, width, height)
        self.configure(cursor="xterm")
        self.var = variable
        self.placeholder = placeholder
        self._entry = None
        self._ph = None
        self._focused = False
        self._enabled = True
        self._paint_bg()
        self._make_entry()
        self.bind("<Button-1>", self._on_click)
        variable.trace("w", lambda *a: self._sync_ph())

    def _on_click(self, e=None):
        """点输入框：禁用时就回调上层（提示先开开关），别默默没反应。"""
        if self._click_guard():
            return
        try:
            self._entry.focus_set()
        except tk.TclError:
            pass

    def _make_entry(self):
        e = tk.Entry(self, textvariable=self.var, relief="flat", bd=0,
                     bg=self._fill(), fg=TEXT, insertbackground=ACCENT,
                     font=_font(10), highlightthickness=0)
        # Tk 的 Entry 把文字贴在顶部，框一高字就偏上；按行高定高再垂直居中
        try:
            lh = tkfont.Font(root=self, font=_font(10)).metrics("linespace")
        except Exception:
            lh = 18
        eh = min(self.h - 2, lh + 2)
        ey = max(1, (self.h - eh) // 2)
        e.place(x=11, y=ey, width=max(20, self.w - 22), height=eh)
        e.bind("<FocusIn>", self._on_in)
        e.bind("<FocusOut>", self._on_out)
        e.bind("<Button-1>", self._on_click)
        e.bind("<Return>", lambda ev: self.winfo_toplevel().focus_set())
        self._entry = e
        self._ph = tk.Label(self, text=self.placeholder, bg=self._fill(),
                            fg="#9AA7BC", font=_font(10), anchor="w",
                            cursor="xterm")
        self._ph.bind("<Button-1>", self._on_click)
        self._ph_y = ey
        self._ph_h = eh
        self._sync_ph()

    def _sync_ph(self):
        if self._ph is None:
            return
        # 占位文字和真实输入同字号，敲第一个字时不会「字突然变大」
        fill = self._fill()
        try:
            self._entry.configure(bg=fill)
            self._ph.configure(bg=fill)
        except tk.TclError:
            pass
        empty = not str(self.var.get()).strip()
        if empty and not self._focused:
            self._ph.configure(fg="#9AA7BC" if self._enabled else "#B7C1D0")
            self._ph.place(x=12, y=getattr(self, "_ph_y", 1),
                           width=max(20, self.w - 24),
                           height=getattr(self, "_ph_h", self.h - 2))
        else:
            self._ph.place_forget()

    def _on_in(self, e=None):
        self._focused = True
        self._focus = True
        self._paint_bg()
        self._sync_ph()
        _track(self)

    def _on_out(self, e=None):
        self._focused = False
        self._focus = False
        self._paint_bg()
        self._sync_ph()
        _untrack(self)

    def _commit(self):
        # 点空白处：交出焦点即可（文字本来就在 var 里）
        try:
            self._entry.selection_clear()
            self._entry.icursor("end")
            self.winfo_toplevel().focus_set()
        except tk.TclError:
            pass
        _untrack(self)

    def set_enabled(self, on):
        self._enabled = bool(on)
        try:
            # 禁用的输入框如果沿用系统灰底，看起来像块脏方块；用近白底更干净
            self._entry.configure(state="normal" if on else "disabled",
                                  fg=TEXT if on else MUTED,
                                  disabledbackground="#F7F9FC",
                                  disabledforeground=MUTED)
        except tk.TclError:
            pass
        self._sync_ph()


class ListPicker(tk.Canvas):
    """选项列表：一行行平铺的单选卡片，点哪个选哪个（不用下拉，所见即所得）。"""

    def __init__(self, parent, variable, options, width=300, gap=6):
        """options 是 [(value, 显示名), ...]。"""
        tk.Canvas.__init__(self, parent, width=width,
                           height=len(options) * 32 + (len(options) - 1) * gap,
                           bg=SURFACE, highlightthickness=0, bd=0)
        self.var = variable
        self.options = list(options)
        self.w = width
        self._hover = None
        variable.trace("w", lambda *a: self._draw())
        self._draw()
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))

    def _item_at(self, y):
        idx = int(y // 32)
        return idx if 0 <= idx < len(self.options) else None

    def _draw(self):
        self.delete("all")
        cur = self.var.get()
        for i, (val, name) in enumerate(self.options):
            y0 = i * 32
            on = val == cur
            hover = self._hover == i
            fill = ACCENT_L if on else (HOVER if hover else "#F8FAFC")
            self.create_rectangle(2, y0, self.w - 3, y0 + 30,
                                  fill=fill, outline=BORDER)
            cx, cy = 18, y0 + 15
            self.create_oval(cx - 6, cy - 6, cx + 6, cy + 6,
                             fill=ACCENT if on else "#FFFFFF", outline=ACCENT)
            if on:
                self.create_oval(cx - 2, cy - 2, cx + 2, cy + 2,
                                 fill="#FFFFFF", outline="")
            self.create_text(32, cy, anchor="w", text=name,
                             fill=ACCENT if on else TEXT, font=_font(9))

    def _set_hover(self, i):
        if i != self._hover:
            self._hover = i
            self._draw()

    def _motion(self, e):
        self._set_hover(self._item_at(e.y))

    def _click(self, e):
        i = self._item_at(e.y)
        if i is not None:
            self.var.set(self.options[i][0])


class Dropdown(_Field):
    """下拉框：点击就地弹出选项列表，选完自动收起。"""

    def __init__(self, parent, variable, values, width=170, height=FIELD_H):
        _Field.__init__(self, parent, width, height)
        self.configure(cursor="hand2")
        self.var = variable
        self.values = list(values)
        self._popup = None
        self._draw()
        self.bind("<Button-1>", self._open)
        variable.trace("w", lambda *a: self._draw())

    def _draw(self):
        self.delete("all")
        self._paint_bg()
        txt = self.var.get()
        self.create_text(12, self.h // 2, anchor="w", text=txt,
                         fill=TEXT if self._enabled else MUTED, font=_font(10))
        cx, cy = self.w - 15, self.h // 2
        self.create_line(cx - 4, cy - 2, cx, cy + 2, cx + 4, cy - 2,
                         fill="#6B7C93" if self._enabled else "#D2D9E5", width=2,
                         capstyle="round", joinstyle="round")

    def set_enabled(self, on):
        self._enabled = bool(on)
        if not on:
            self._close()
        try:
            self.configure(cursor="hand2" if on else "arrow")
        except tk.TclError:
            pass
        self._draw()

    def _open(self, e=None):
        if self._click_guard():
            return
        if self._popup is not None:
            self._close()
            return
        row_h = 34
        pad = 5
        h = row_h * len(self.values) + pad * 2
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.h + 4
        # 靠近屏幕底部就翻到上方，别弹到屏幕外
        try:
            if y + h > self.winfo_screenheight() - 48:
                y = self.winfo_rooty() - h - 4
        except Exception:
            pass

        popup = tk.Toplevel(self.winfo_toplevel())
        popup.overrideredirect(True)
        popup.configure(bg=_POPUP_KEY)
        try:
            popup.attributes("-topmost", True)
            popup.attributes("-transparentcolor", _POPUP_KEY)
        except tk.TclError:
            pass
        popup.geometry("%dx%d+%d+%d" % (self.w, h, x, y))

        cv = tk.Canvas(popup, width=self.w, height=h, bg=_POPUP_KEY,
                       highlightthickness=0, bd=0, cursor="hand2")
        cv.pack()
        self._popup_bg_img = ImageTk.PhotoImage(_popup_card(self.w, h))
        cv.create_image(0, 0, anchor="nw", image=self._popup_bg_img)

        # 悬停高亮底：所有行共用一张图，只是显示/隐藏
        self._popup_hl = ImageTk.PhotoImage(
            _rounded(self.w - 12, row_h - 2, 7, fill=ACCENT_L))
        cur = self.var.get()
        self._popup_hl_ids = []
        for i, v in enumerate(self.values):
            y0 = pad + i * row_h
            hl = cv.create_image(6, y0 + 1, anchor="nw",
                                 image=self._popup_hl, state="hidden")
            cv.create_text(18, y0 + row_h // 2, anchor="w", text=v,
                           fill=ACCENT if v == cur else TEXT,
                           font=_font(10, v == cur))
            self._popup_hl_ids.append((y0, hl))

        def _row_at(y):
            idx = int((y - pad) // row_h)
            return idx if 0 <= idx < len(self.values) else -1

        def _motion(ev):
            idx = _row_at(ev.y)
            for j, (_y0, hl) in enumerate(self._popup_hl_ids):
                cv.itemconfigure(hl, state="normal" if j == idx else "hidden")

        def _leave(ev=None):
            for _y0, hl in self._popup_hl_ids:
                cv.itemconfigure(hl, state="hidden")

        def _pick(ev):
            idx = _row_at(ev.y)
            if idx >= 0:
                self.var.set(self.values[idx])
            self._close()

        cv.bind("<Motion>", _motion)
        cv.bind("<Leave>", _leave)
        cv.bind("<Button-1>", _pick)
        popup.bind("<FocusOut>", lambda ev: self._close())
        popup.bind("<Escape>", lambda ev: self._close())
        self._popup = popup
        self._popup_cv = cv
        try:
            popup.focus_force()     # 拿走焦点，点别处就会自动收起
        except tk.TclError:
            pass

    def _close(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            except Exception:
                pass
            self._popup = None
            self._popup_cv = None


class VolumeSlider(tk.Canvas):
    """音量滑块：4 档，点击/拖动设置，蓝色填充。"""

    def __init__(self, parent, variable, width=150, height=FIELD_H,
                 on_change=None):
        tk.Canvas.__init__(self, parent, width=width, height=height, bg=SURFACE,
                           highlightthickness=0, bd=0, cursor="hand2")
        self.var = variable
        self.w, self.h = width, height
        self.on_change = on_change
        self._drag = False
        self._draw()
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._drag_move)
        self.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", False))
        variable.trace("w", lambda *a: self._draw())

    def _track(self):
        return 8, self.w - 8

    def _draw(self):
        self.delete("all")
        x0, x1 = self._track()
        y = self.h // 2
        v = max(0, min(3, int(self.var.get())))
        frac = v / 3.0
        self.create_line(x0, y, x1, y, fill="#E2E8F0", width=4, capstyle="round")
        if frac > 0:
            self.create_line(x0, y, x0 + (x1 - x0) * frac, y,
                             fill=ACCENT, width=4, capstyle="round")
        kx = x0 + (x1 - x0) * frac
        key = ("knob",)
        if key not in Toggle._imgs:
            sz, K = 14, 3
            big = Image.new("RGBA", (sz * K, sz * K), (0, 0, 0, 0))
            ImageDraw.Draw(big).ellipse([0, 0, sz * K - 1, sz * K - 1],
                                        fill="#FFFFFF", outline=ACCENT,
                                        width=2 * K)
            Toggle._imgs[key] = ImageTk.PhotoImage(
                big.resize((sz, sz), Image.LANCZOS))
        self.create_image(kx - 7, y - 7, anchor="nw", image=Toggle._imgs[key])

    def _set_from_x(self, x):
        x0, x1 = self._track()
        frac = 0 if x1 <= x0 else max(0, min(1, (x - x0) / float(x1 - x0)))
        v = int(round(frac * 3))
        if v != int(self.var.get()):
            self.var.set(v)
            if self.on_change:
                self.on_change(v)

    def _press(self, e):
        self._drag = True
        self._set_from_x(e.x)

    def _drag_move(self, e):
        if self._drag:
            self._set_from_x(e.x)


class WeekPicker(tk.Canvas):
    """星期多选：七个圆形按钮，点和状态同步。"""

    def __init__(self, parent, variables, width=300, height=38):
        tk.Canvas.__init__(self, parent, width=width, height=height, bg=SURFACE,
                           highlightthickness=0, bd=0)
        self.vars = variables          # dict: day(1..7) -> BooleanVar
        self.w, self.h = width, height
        self._hover = None
        self._draw()
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._set_hover(None))
        for v in variables.values():
            v.trace("w", lambda *a: self._draw())

    def _day_at(self, x):
        step = self.w / 7.0
        idx = int((x + 5) / step)
        return idx + 1 if 0 <= idx < 7 else None

    def _draw(self):
        self.delete("all")
        step = self.w / 7.0
        for d in range(1, 8):
            # 减掉半个圆的溢出量：第一个圆的左边缘才和上面的输入框对齐
            cx = (d - 0.5) * step - 5
            cy = self.h / 2.0
            r = 16
            on = bool(self.vars[d].get())
            hover = self._hover == d
            fill = ACCENT if on else (ACCENT_L if hover else "#F1F5F9")
            fg = "#FFFFFF" if on else (ACCENT if hover else MUTED)
            # 用 Pillow 预渲染圆底，避免 Canvas 画椭圆的锯齿
            key = ("day", fill, r)
            if key not in Toggle._imgs:
                sz, K = r * 2, 3
                big = Image.new("RGBA", (sz * K, sz * K), (0, 0, 0, 0))
                ImageDraw.Draw(big).ellipse([0, 0, sz * K - 1, sz * K - 1],
                                            fill=fill)
                Toggle._imgs[key] = ImageTk.PhotoImage(
                    big.resize((sz, sz), Image.LANCZOS))
            self.create_image(cx - r, cy - r, anchor="nw", image=Toggle._imgs[key])
            self.create_text(cx, cy, text=i18n.t("day.%d" % d),
                             fill=fg, font=_font(9, on))

    def _set_hover(self, d):
        if d != self._hover:
            self._hover = d
            self._draw()

    def _motion(self, e):
        self._set_hover(self._day_at(e.x))

    def _click(self, e):
        d = self._day_at(e.x)
        if d:
            v = self.vars[d]
            v.set(not bool(v.get()))


def make_card(parent, title, desc=None, icon_color=None, icon_text=None,
              icon_img=None, icon_name=None):
    """一张圆角白卡片，返回 (外层 Canvas, 内容 Frame)。

    用 Canvas 画圆角底，不再用 tk.Frame 的直角边框；内容整体内缩，
    所以内容框的方角不会露到卡片圆角外面。
    """
    outer = tk.Canvas(parent, bg=BG, highlightthickness=0, bd=0)
    outer.pack(fill="x", pady=(0, 9))
    inner = tk.Frame(outer, bg=SURFACE)
    win = outer.create_window(18, 9, window=inner, anchor="nw")

    def _redraw(e=None):
        # 卡片刚建好时 body 还是空的，高度要等调用方塞完控件再量。
        need = inner.winfo_reqheight() + 18
        w = outer.winfo_width()
        if w < 40:
            outer.after(20, _redraw)
            return
        if abs(outer.winfo_height() - need) > 1:
            outer.configure(height=need)
        # 宽度也要记下来：第一次 Configure 时宽度可能还是 1，
        # 只比高度的话会在窄宽度上画完就再也不重画，卡片会缺一截。
        if getattr(outer, "_hr_last", None) == (w, need):
            return
        outer._hr_last = (w, need)
        outer._hr_card_img = ImageTk.PhotoImage(_round_card_img(w, need))
        outer.delete("hrbg")
        outer.create_image(0, 0, anchor="nw", image=outer._hr_card_img,
                           tags="hrbg")
        outer.tag_lower("hrbg")
        outer.itemconfigure(win, width=max(1, w - 36))

    outer.bind("<Configure>", _redraw)

    head = tk.Frame(inner, bg=SURFACE)
    head.pack(fill="x")
    if not title and not (icon_color or icon_img or icon_name):
        head.pack_forget()
    if icon_name and not icon_color and icon_img is None:
        ic = _line_icon(icon_name, 18, ACCENT)
        tk.Label(head, image=ic, bg=SURFACE, bd=0).pack(side="left",
                                                        padx=(0, 8))
    if icon_color or icon_img:
        # 图标底改成浅色圆角块，和参考图一致：颜色只做 10% 浓度
        badge = tk.Canvas(head, width=46, height=46, bg=SURFACE,
                          highlightthickness=0, bd=0)
        badge.pack(side="left", padx=(0, 14))
        if icon_color:
            tint = tuple(int(str(icon_color)[i:i + 2], 16) for i in (1, 3, 5))
            light = "#%02X%02X%02X" % tuple(
                int(255 - (255 - c) * 0.10) for c in tint)
            badge._hr_img = ImageTk.PhotoImage(_rounded(46, 46, 13, fill=light))
            badge.create_image(0, 0, anchor="nw", image=badge._hr_img)
        if icon_img is not None:
            # 按中心贴图：以前写死 (1,1) 贴，图标比底块小，就整体偏左上
            badge.create_image(23, 23, anchor="center", image=icon_img)
        else:
            badge.create_text(23, 23, text=icon_text or "", fill=icon_color,
                              font=_font(15, True))
    if title or desc:
        texts = tk.Frame(head, bg=SURFACE)
        texts.pack(side="left", fill="x", expand=True)
        if title:
            tk.Label(texts, text=title, bg=SURFACE, fg=TEXT,
                     font=_font(11, True), anchor="w").pack(anchor="w")
        if desc:
            tk.Label(texts, text=desc, bg=SURFACE, fg=MUTED,
                     font=_font(8), anchor="w").pack(anchor="w", pady=(4, 0))
    body = tk.Frame(inner, bg=SURFACE)
    # 内容左缩进到标题位置（图标 46 + 间距 14），和参考图一样右对齐成一条线
    body.pack(fill="x", pady=(8 if (title or desc) else 0, 0),
              padx=(60 if (icon_color or icon_img) else 0, 0))

    inner.update_idletasks()
    outer.configure(height=inner.winfo_reqheight() + 18)
    outer.after(10, _redraw)
    return outer, body


class ScrollHost(tk.Frame):
    """可滚动的页面容器：内容比窗口高时，右边缘浮出一条很淡的细滚动条。

    滚动条用 place 盖在内容右侧 8px 上，不占内容宽度 —— 否则这一页的
    卡片会比别的页窄 8px，切页时能看出宽度跳动。

    高度自适应（笔记本 1366×768、高 DPI 缩放）就是靠它：窗口高度压到
    工作区里，内容超出部分滚动查看，底部按钮栏始终露在外面。
    """

    BAR_W = 8
    THUMB = "#C6D0DF"
    THUMB_HOVER = "#A9B6C9"

    def __init__(self, parent, bg=None):
        tk.Frame.__init__(self, parent, bg=bg or BG)
        self._bg = bg or BG
        self.canvas = tk.Canvas(self, bg=self._bg, highlightthickness=0, bd=0,
                                yscrollincrement=24)
        self.canvas.pack(fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=self._bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner,
                                              anchor="nw")
        self._bar = tk.Canvas(self, bg=self._bg, highlightthickness=0, bd=0,
                              width=self.BAR_W)
        self._bar.place(relx=1.0, rely=0.0, anchor="ne",
                        width=self.BAR_W, relheight=1.0)
        self._first, self._last = 0.0, 1.0
        self._hover = False
        self.canvas.configure(yscrollcommand=self._on_yview)
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self._bar.bind("<Button-1>", self._drag)
        self._bar.bind("<B1-Motion>", self._drag)
        self._bar.bind("<Enter>", lambda e: self._set_hover(True))
        self._bar.bind("<Leave>", lambda e: self._set_hover(False))

    # ---- 尺寸同步 ----
    def _on_inner(self, e=None):
        box = self.canvas.bbox("all")
        if box:
            self.canvas.configure(scrollregion=box)
        self._draw_bar()

    def _on_canvas(self, e):
        # 内容宽度跟着视口走，卡片 fill="x" 才不会留一条白边
        self.canvas.itemconfigure(self._win, width=e.width)
        self._draw_bar()

    # ---- 滚动条 ----
    def _on_yview(self, first, last):
        self._first, self._last = float(first), float(last)
        self._draw_bar()

    def _set_hover(self, on):
        self._hover = on
        self._draw_bar()

    def _draw_bar(self):
        self._bar.delete("t")
        if self._last - self._first > 0.999:
            return                       # 一屏放得下，不画条
        h = self._bar.winfo_height()
        if h < 40:
            h = self.canvas.winfo_height()
        if h < 40:
            return
        y1 = 3 + int((h - 6) * self._first)
        y2 = 3 + int((h - 6) * self._last)
        if y2 - y1 < 30:
            y2 = y1 + 30
        self._bar.create_line(self.BAR_W / 2.0, y1, self.BAR_W / 2.0,
                              min(y2, h - 3), width=5, capstyle="round",
                              fill=self.THUMB_HOVER if self._hover
                              else self.THUMB, tags="t")

    def _drag(self, e):
        h = max(1, self._bar.winfo_height())
        span = self._last - self._first
        frac = max(0.0, min(1.0, (e.y / float(h)) - span / 2.0))
        self.canvas.yview_moveto(min(frac, max(0.0, 1.0 - span)))
        return "break"

    # ---- 对外 ----
    def scroll(self, delta, step=2):
        """滚轮：delta>0 向上。一屏放得下就什么都不做。"""
        if self._last - self._first > 0.999:
            return
        self.canvas.yview_scroll(-step if delta > 0 else step, "units")

    def to_top(self):
        self.canvas.yview_moveto(0.0)
