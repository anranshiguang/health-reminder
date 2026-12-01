# -*- coding: utf-8 -*-
"""托盘右键菜单：自己画的圆角卡片。

为什么不用系统菜单：pystray / Win32 的 TrackPopupMenu 弹的是 Windows 画的
原生菜单，Win10 上永远是直角、灰底、系统字体，改不了样式。所以只能接管
右键消息，用 Tk + Pillow 画一张卡片，视觉才和提醒弹窗统一。

和 toast.py 一样用「抠色透明」做圆角：四角涂成一个几乎不会出现的品红，
系统按颜色把那些像素抠掉。代价是不能用抗锯齿，否则边缘会留一圈粉毛边，
所以卡片全部按 1:1 硬边绘制；卡片内部的图标用 3 倍超采样再缩回，保证干净。
"""
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

from . import winapi

KEY = "#FF00FE"
KEY_RGB = (255, 0, 254)

CARD = (255, 255, 255)
BORDER = (226, 232, 240)
SEP = (237, 241, 247)
HOVER = (239, 246, 255)
STATUS_BG = (232, 240, 254)     # 顶部浅蓝状态区
STATUS_FG = (37, 99, 235)

FG = (31, 41, 55)
FG_MUTED = (100, 116, 139)
FG_HOVER = (29, 78, 216)
DANGER = (220, 38, 38)
RADIUS = 12
PAD_X = 14
ROW_H = 34
STATUS_H = 34
SEP_H = 9
ICON_W = 22           # 图标占位宽
CHECK_W = 16          # 勾选标记占位

_ICON_CACHE = {}


def _draw_icon(name, size, color):
    """菜单图标：复用设置界面那套线性图标（8 倍超采样）。

    以前这里单独画一套 3 倍采样的，和设置窗口的图标风格、精度都不一致，
    16px 下「咖啡杯」糊成一团、「齿轮」只剩个圆点。现在两边共用一份
    画法，菜单里只是把线宽调粗一点点 —— 白底小图标太细会发虚。
    """
    key = (name, color, size)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    from .fluent import _icon_img
    im = _icon_img(name, size, color, lw=max(1.5, size * 0.10))
    _ICON_CACHE[key] = ImageTk.PhotoImage(im)
    return _ICON_CACHE[key]


def _card_image(w, h):
    im = Image.new("RGB", (w, h), KEY_RGB)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=RADIUS, fill=BORDER)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=RADIUS - 1, fill=CARD)
    return im


def _status_image(w, h, r=8):
    """顶部状态区底：浅蓝圆角块，四角填卡片白（不能填透明色）。"""
    im = Image.new("RGB", (w, h), CARD)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=STATUS_BG)
    return im


def _hover_image(w, h):
    """hover 底四角填卡片白，避免被抠出四个洞。"""
    im = Image.new("RGB", (w, h), CARD)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=7, fill=HOVER)
    return im


class TrayMenu(object):
    """items 元素：
        ("status", 文本)
        ("sep",)
        ("item", 文本, 回调, 勾选, 可用, 图标key)
    """

    def __init__(self, root, items):
        self.root = root
        self.items = items
        self.scale = max(1.0, winapi.dpi_scale())
        self.closed = False

        fam = i18n_font()
        self.f_text = (fam, -int(round(12 * self.scale)))
        self.f_status = (fam, -int(round(11.5 * self.scale)))

        self.row_h = int(ROW_H * self.scale)
        self.status_h = int(STATUS_H * self.scale)
        self.sep_h = int(SEP_H * self.scale)
        self.pad_x = int(PAD_X * self.scale)
        self.icon_w = int(ICON_W * self.scale)
        self.check_w = int(CHECK_W * self.scale)

        self.w = self._measure()
        self.h = self._measure_height()

        prev_fg = winapi.foreground()
        win = tk.Toplevel(root)
        win.withdraw()
        win.overrideredirect(True)
        try:
            win.attributes("-topmost", True)
            win.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        win.configure(bg=KEY)

        self.canvas = tk.Canvas(win, width=self.w, height=self.h, bg=KEY,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        self._bg = ImageTk.PhotoImage(_card_image(self.w, self.h))
        self.canvas.create_image(0, 0, anchor="nw", image=self._bg)

        self._hover_bg = ImageTk.PhotoImage(
            _hover_image(self.w - self.pad_x, self.row_h - int(4 * self.scale)))
        self._hover_id = self.canvas.create_image(0, 0, anchor="nw",
                                                 image=self._hover_bg,
                                                 state="hidden")
        self._hover_row = -1

        self.rows = []
        self._draw()
        self.win = win
        self._prev_fg = prev_fg
        self._place()
        win.update_idletasks()
        win.deiconify()
        win.lift()
        try:
            win.focus_force()
        except tk.TclError:
            pass

        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", lambda e: self._set_hover(-1))
        self.canvas.bind("<Button-1>", self._on_click)
        win.bind("<Escape>", lambda e: self.close())
        win.bind("<FocusOut>", lambda e: self.close())

    def _measure(self):
        try:
            ft = tkfont.Font(root=self.root, font=self.f_text)
            fs = tkfont.Font(root=self.root, font=self.f_status)
            widest = max([ft.measure(x[1]) for x in self.items
                          if x[0] == "item"] +
                         [fs.measure(x[1]) for x in self.items if x[0] == "status"] +
                         [80])
        except Exception:
            widest = int(170 * self.scale)
        return widest + self.pad_x * 2 + self.icon_w + self.check_w + int(16 * self.scale)

    def _measure_height(self):
        h = 0
        for it in self.items:
            if it[0] == "sep":
                h += self.sep_h
            elif it[0] == "status":
                h += self.status_h
            else:
                h += self.row_h
        return h + int(8 * self.scale)

    def _place(self):
        px, py = self.root.winfo_pointerxy()
        left, top, right, bottom = winapi.workarea_at_cursor()
        gap = int(6 * self.scale)
        x = px - self.w - gap if px - self.w - gap >= left else px + gap
        y = py - self.h - gap if py - self.h - gap >= top else py + gap
        self.win.geometry("%dx%d+%d+%d" % (self.w, self.h,
                                           max(left, min(x, right - self.w)),
                                           max(top, min(y, bottom - self.h))))

    def _draw(self):
        y = int(5 * self.scale)
        for it in self.items:
            if it[0] == "sep":
                ly = y + self.sep_h // 2
                self.canvas.create_line(self.pad_x, ly, self.w - self.pad_x, ly,
                                        fill="#%02X%02X%02X" % SEP)
                y += self.sep_h
                continue
            if it[0] == "status":
                inset = int(4 * self.scale)
                # 状态胶囊按文字宽度收窄，不铺满整行：文案短的时候（「已暂停」）
                # 铺满会留一大片空蓝底，看着像没加载完。宽度取文字实测 + 图标
                # + 左右内边距，右边再多留 4px 呼吸。
                ck = int(17 * self.scale)
                try:
                    tw = tkfont.Font(root=self.root, font=self.f_status).measure(it[1])
                except Exception:
                    tw = self.w // 2
                chip_w = min(self.w - inset * 2,
                             int(10 * self.scale) + ck + int(8 * self.scale)
                             + tw + int(14 * self.scale))
                chip_h = self.status_h - int(6 * self.scale)
                self._status_bg = ImageTk.PhotoImage(
                    _status_image(chip_w, chip_h, chip_h // 2))
                cy = y + self.status_h // 2
                self.canvas.create_image(inset, cy - chip_h // 2, anchor="nw",
                                         image=self._status_bg)
                # 时钟小图标：15px，再小就糊成一坨圆
                clk = _draw_icon("clock", ck, STATUS_FG)
                self.canvas.create_image(inset + int(10 * self.scale),
                                         cy - ck // 2,
                                         anchor="nw", image=clk)
                self.canvas.create_text(inset + int(10 * self.scale) + ck + int(8 * self.scale),
                                        cy, anchor="w",
                                        text=it[1], fill="#%02X%02X%02X" % STATUS_FG,
                                        font=self.f_status)
                y += self.status_h
                continue

            text, cb, checked, enabled = it[1], it[2], it[3], it[4]
            icon_key = it[5] if len(it) > 5 else None
            idx = len(self.rows)
            cy = y + self.row_h // 2
            # 图标
            if icon_key:
                ic = _draw_icon(icon_key, int(16 * self.scale),
                                DANGER if icon_key == "quit" else
                                (FG if enabled else FG_MUTED))
                self.canvas.create_image(self.pad_x, cy - int(8 * self.scale),
                                         anchor="nw", image=ic,
                                         tags=("i%d" % idx,))
            tx = self.pad_x + self.icon_w
            fg = ("#%02X%02X%02X" % DANGER if icon_key == "quit" else
                  ("#%02X%02X%02X" % FG if enabled else
                   "#%02X%02X%02X" % FG_MUTED))
            self.canvas.create_text(tx, cy, anchor="w", text=text, fill=fg,
                                    font=self.f_text, tags=("t%d" % idx,))
            # 勾选放在最右
            if checked:
                cx = self.w - self.pad_x - int(10 * self.scale)
                self.canvas.create_line(
                    cx - int(4 * self.scale), cy,
                    cx - int(1 * self.scale), cy + int(4 * self.scale),
                    cx + int(4 * self.scale), cy - int(4 * self.scale),
                    fill="#%02X%02X%02X" % STATUS_FG,
                    width=max(1, int(2 * self.scale)),
                    capstyle="round", joinstyle="round",
                    tags=("c%d" % idx,))
            self.rows.append((y, y + self.row_h, it))
            y += self.row_h

    def _row_at(self, y):
        for i, (y0, y1, _) in enumerate(self.rows):
            if y0 <= y < y1:
                return i
        return -1

    def _on_motion(self, e):
        i = self._row_at(e.y)
        if i == self._hover_row:
            return
        self._set_hover(i)

    def _set_hover(self, i):
        self._hover_row = i
        if i < 0:
            self.canvas.itemconfigure(self._hover_id, state="hidden")
            return
        y0 = self.rows[i][0]
        self.canvas.coords(self._hover_id, self.pad_x // 2,
                           y0 + int(2 * self.scale))
        self.canvas.itemconfigure(self._hover_id, state="normal")
        # hover 底图在 _draw() 之前创建，本来就位于所有行元素下方。
        # 不要把它 tag_raise 到最上层，否则会盖住图标和勾选标记。
        for j in range(len(self.rows)):
            self.canvas.tag_raise("i%d" % j)
            self.canvas.tag_raise("t%d" % j)
            self.canvas.tag_raise("c%d" % j)

    def _on_click(self, e):
        i = self._row_at(e.y)
        if i < 0:
            return
        item = self.rows[i][2]
        text, cb, enabled = item[1], item[2], item[4]
        if not enabled or cb is None:
            return
        self.close()
        try:
            self.root.after(10, cb)
        except Exception:
            pass

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.win.destroy()
        except Exception:
            pass
        try:
            winapi.restore_foreground(self._prev_fg)
        except Exception:
            pass


def i18n_font():
    from . import i18n
    return i18n.font()
