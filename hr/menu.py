# -*- coding: utf-8 -*-
"""托盘右键菜单：自己画的圆角卡片。

为什么不用系统菜单：pystray / Win32 的 TrackPopupMenu 弹的是 Windows 画的
原生菜单，Win10 上永远是直角、灰底、系统字体，改不了样式。所以只能接管
右键消息，用 Tk + Pillow 画一张卡片，视觉才和提醒弹窗统一。

和 toast.py 一样用「抠色透明」做圆角：四角涂成一个几乎不会出现的品红，
系统按颜色把那些像素抠掉。代价是不能用抗锯齿，否则边缘会留一圈粉毛边，
所以卡片全部按 1:1 硬边绘制。
"""
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

from . import winapi

KEY = "#FF00FE"
KEY_RGB = (255, 0, 254)

CARD = (255, 255, 255)
BORDER = (219, 226, 238)
SEP = (237, 241, 247)
HOVER = (237, 243, 253)

FG = "#2B3341"
FG_MUTED = "#7C8798"
FG_HOVER = "#1F5ECB"
RADIUS = 10
PAD_X = 16           # 文字距卡片左右边
ROW_H = 32           # 普通行高
STATUS_H = 30
SEP_H = 9
CHECK_W = 20         # 左侧勾选标记占位


def _card_image(w, h):
    im = Image.new("RGB", (w, h), KEY_RGB)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=RADIUS, fill=BORDER)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=RADIUS - 1, fill=CARD)
    return im


def _hover_image(w, h):
    """hover 底的四个角要填卡片白，不能填透明色。

    填透明色的后果是那四个小三角会被系统一并抠掉，直接透出桌面，
    在浅色卡片上像被蛀了四个洞。
    """
    im = Image.new("RGB", (w, h), CARD)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=6, fill=HOVER)
    return im


class TrayMenu(object):
    """items 是一个列表，元素为：
        ("status", 文本)                  —— 顶部只读状态
        ("sep",)                          —— 分隔线
        ("item", 文本, 回调, 勾选, 可用)    —— 可点的一行
    """

    def __init__(self, root, items):
        self.root = root
        self.items = items
        self.scale = max(1.0, winapi.dpi_scale())
        self.closed = False

        fam = i18n_font()
        self.f_text = (fam, -int(round(13 * self.scale)))
        self.f_status = (fam, -int(round(12 * self.scale)))

        self.row_h = int(ROW_H * self.scale)
        self.status_h = int(STATUS_H * self.scale)
        self.sep_h = int(SEP_H * self.scale)
        self.pad_x = int(PAD_X * self.scale)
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

        self.rows = []          # (y0, y1, item)
        self._draw()

        self.win = win
        self._prev_fg = prev_fg
        self._place()
        win.update_idletasks()
        hwnd = winapi.toplevel_hwnd(win)
        win.deiconify()
        win.lift()
        # 菜单要抢焦点才能收到 Esc 和「点到别处就关」，所以这里不还原前台；
        # 关掉菜单时再还回去。
        try:
            win.focus_force()
        except tk.TclError:
            pass

        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", lambda e: self._set_hover(-1))
        self.canvas.bind("<Button-1>", self._on_click)
        win.bind("<Escape>", lambda e: self.close())
        win.bind("<FocusOut>", lambda e: self.close())

    # ---------- 尺寸 ----------
    def _measure(self):
        try:
            ft = tkfont.Font(root=self.root, font=self.f_text)
            widest = max([ft.measure(x[1]) for x in self.items
                          if x[0] in ("status", "item")] + [80])
        except Exception:
            widest = int(180 * self.scale)
        return widest + self.pad_x * 2 + self.check_w + int(22 * self.scale)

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
        # 托盘在屏幕右下角：优先往左上展开，放不下再翻到右边 / 下边
        x = px - self.w - gap if px - self.w - gap >= left else px + gap
        y = py - self.h - gap if py - self.h - gap >= top else py + gap
        self.win.geometry("%dx%d+%d+%d" % (self.w, self.h,
                                           max(left, min(x, right - self.w)),
                                           max(top, y)))

    # ---------- 绘制 ----------
    def _draw(self):
        y = int(6 * self.scale)
        for it in self.items:
            if it[0] == "sep":
                ly = y + self.sep_h // 2
                self.canvas.create_line(self.pad_x, ly, self.w - self.pad_x, ly,
                                        fill="#%02X%02X%02X" % SEP)
                y += self.sep_h
                continue
            if it[0] == "status":
                self.canvas.create_text(self.pad_x, y + self.status_h // 2,
                                        anchor="w", text=it[1], fill=FG_MUTED,
                                        font=self.f_status)
                y += self.status_h
                continue

            _, text, cb, checked, enabled = it
            tx = self.pad_x + (self.check_w if checked is not None else 0)
            fg = FG if enabled else FG_MUTED
            self.canvas.create_text(tx, y + self.row_h // 2, anchor="w",
                                    text=text, fill=fg, font=self.f_text,
                                    tags=("t%d" % len(self.rows),))
            if checked:
                cx = self.pad_x + int(3 * self.scale)
                cy = y + self.row_h // 2
                self.canvas.create_line(cx, cy, cx + 4 * self.scale, cy + 4 * self.scale,
                                        cx + 11 * self.scale, cy - 5 * self.scale,
                                        fill="#2F6BEB", width=max(1, int(1.6 * self.scale)),
                                        capstyle="round", joinstyle="round")
            self.rows.append((y, y + self.row_h, it))
            y += self.row_h

    # ---------- 交互 ----------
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
        self.canvas.tag_raise(self._hover_id)
        for j in range(len(self.rows)):
            self.canvas.tag_raise("t%d" % j)

    def _on_click(self, e):
        i = self._row_at(e.y)
        if i < 0:
            return
        item = self.rows[i][2]
        _, text, cb, checked, enabled = item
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
