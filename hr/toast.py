# -*- coding: utf-8 -*-
"""屏幕右上角的无边框提示窗。

三个硬要求如何实现：
  1) 不抢焦点 -> WS_EX_NOACTIVATE + SW_SHOWNOACTIVATE（不是靠 topmost 假装）
  2) 圆角      -> 卡片用 Pillow 画好，四角外涂成「透明色」，系统按颜色抠掉
  3) 悬停暂停  -> 鼠标进窗就停住倒计时，这样几秒才够点按钮

高 DPI 说明：Windows 缩放 125%/150% 时，卡片尺寸按显示器 DPI 放大，
文字必须用「像素」为单位（Tk 字体传负值）才能同步放大，
否则字会显得又小又稀。

宽度说明：中文和英文长度差很多，卡片宽度按实际文字量算出来，
不写死，换语言也不会挤在一起。
"""
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

from . import i18n, winapi

BG = (28, 33, 41)
BORDER = (52, 62, 76)
TITLE_FG = "#F2F6FB"
SUB_FG = "#96A4B6"
SNOOZE_FG = "#7CC6FF"
SNOOZE_HOVER = "#FFFFFF"
SKIP_FG = "#7B879A"
SKIP_HOVER = "#C3CCD8"
ACCENT_SHORT = (52, 211, 153)
ACCENT_LONG = (251, 191, 36)
KEY = "#FF00FE"          # 透明色（抠掉圆角外的部分）
KEY_RGB = (255, 0, 254)
BASE_W, BASE_H = 396, 90
MAX_W = 640
TARGET_ALPHA = 1.0       # 淡入淡出到完全不透明，避免背景文字透出来


def _render_card(w, h, radius, accent):
    """1:1 直接画硬边，绝不做缩放/抗锯齿。

    原因：抠色透明是按「颜色相等」判断的，抗锯齿会在边缘产生
    半透明过渡像素，那些像素没被抠掉，就会露出一圈粉色毛边。
    """
    im = Image.new("RGB", (w, h), KEY_RGB)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=BORDER)
    d.rounded_rectangle([1, 1, w - 2, h - 2], radius=max(1, radius - 1), fill=BG)
    # 左侧竖条：绿=普通提醒，黄=起来活动
    d.rounded_rectangle([13, 15, 17, h - 15], radius=2, fill=accent)
    return im


class ToastManager(object):
    def __init__(self, root, cfg_getter):
        self.root = root
        self.cfg = cfg_getter
        self.current = None

    def show(self, title, sub, kind="short", seconds=None, on_snooze=None):
        self.close()
        if seconds is None:
            seconds = self.cfg().get("toast_seconds", 8)
        self.current = Toast(self.root, title, sub, kind, float(seconds), on_snooze)

    def close(self):
        if self.current is not None:
            try:
                self.current.destroy()
            except Exception:
                pass
            self.current = None


class Toast(object):
    def __init__(self, root, title, sub, kind, seconds, on_snooze):
        self.root = root
        self.alive = True
        self.hover = False
        self.total = max(1.0, seconds)
        self.remain = self.total
        self.on_snooze = on_snooze
        self._after = []
        self._ticks = 0
        self.scale = max(1.0, winapi.dpi_scale())

        fam = i18n.font()
        t_px = max(11, int(round(16 * self.scale)))
        s_px = max(9, int(round(12 * self.scale)))
        f_title = (fam, -t_px, "bold")
        f_sub = (fam, -s_px)
        skip_txt = i18n.t("toast.skip")
        snooze_txt = i18n.t("toast.snooze")

        self.w = self._fit_width(fam, t_px, s_px, title, sub, snooze_txt, skip_txt)
        self.h = int(BASE_H * self.scale)
        self.radius = int(14 * self.scale)

        prev_fg = winapi.foreground()      # 记住现在谁在前台，一会儿还给它
        win = tk.Toplevel(root)
        win.withdraw()
        win.overrideredirect(True)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass
        try:
            win.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        win.attributes("-alpha", 0.0)
        win.configure(bg=KEY)

        self.canvas = tk.Canvas(win, width=self.w, height=self.h, bg=KEY,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        accent = ACCENT_LONG if kind == "long" else ACCENT_SHORT
        self._bg = ImageTk.PhotoImage(_render_card(self.w, self.h, self.radius, accent))
        self.canvas.create_image(0, 0, anchor="nw", image=self._bg)

        # 字体用负值 = 像素，跟着 DPI 一起放大
        pad = int(26 * self.scale)
        self.canvas.create_text(pad, int(14 * self.scale), anchor="nw", text=title,
                                fill=TITLE_FG, font=f_title)
        self.canvas.create_text(pad, int(40 * self.scale), anchor="nw", text=sub,
                                fill=SUB_FG, font=f_sub)

        # 进度条（贴着卡片内边）
        self.bar_y = self.h - int(4 * self.scale)
        self.bar_x0 = int(24 * self.scale)
        self.bar_x1 = self.w - int(24 * self.scale)
        self.bar = self.canvas.create_rectangle(
            self.bar_x0, self.bar_y, self.bar_x1, self.bar_y + int(2 * self.scale),
            fill=("#34D399" if kind != "long" else "#FBBF24"), outline="")

        # 按钮（右侧竖排居中，canvas 文字比控件更轻，也不用管焦点）
        by = int(self.h * 0.55)
        skip = self.canvas.create_text(self.w - int(16 * self.scale), by, anchor="e",
                                       text=skip_txt, fill=SKIP_FG, font=f_sub)
        bbox = self.canvas.bbox(skip)
        snooze_x = (bbox[0] if bbox else self.w - 40) - int(16 * self.scale)
        snooze = self.canvas.create_text(snooze_x, by, anchor="e", text=snooze_txt,
                                         fill=SNOOZE_FG, font=f_sub)

        for tag, normal, hot in ((skip, SKIP_FG, SKIP_HOVER), (snooze, SNOOZE_FG, SNOOZE_HOVER)):
            self.canvas.tag_bind(tag, "<Enter>", lambda e, t=tag, n=normal, h=hot:
                                 self.canvas.itemconfigure(t, fill=h))
            self.canvas.tag_bind(tag, "<Leave>", lambda e, t=tag, n=normal:
                                 self.canvas.itemconfigure(t, fill=n))
        self.canvas.tag_bind(skip, "<Button-1>", lambda e: self.destroy())
        self.canvas.tag_bind(snooze, "<Button-1>", lambda e: self._snooze())

        self.canvas.bind("<Enter>", lambda e: setattr(self, "hover", True))
        self.canvas.bind("<Leave>", lambda e: setattr(self, "hover", False))

        # 右上角定位（跟随鼠标所在显示器，扣掉任务栏）
        left, top, right, bottom = winapi.workarea_at_cursor()
        margin = int(16 * self.scale)
        x = right - self.w - margin
        yy = top + margin
        win.geometry("%dx%d+%d+%d" % (self.w, self.h, x, yy))
        win.update_idletasks()

        self.win = win
        hwnd = winapi.toplevel_hwnd(win)
        self.hwnd = hwnd
        winapi.make_no_activate(hwnd)   # 映射前先加样式，才不会闪一下抢走焦点
        win.deiconify()
        winapi.make_no_activate(hwnd)
        winapi.show_no_activate(hwnd)
        win.update_idletasks()
        winapi.restore_foreground(prev_fg)

        self._fade_in()
        self._tick()

    # ---------- 内部 ----------
    def _fit_width(self, fam, t_px, s_px, title, sub, snooze_txt, skip_txt):
        """按真实文字宽度算卡片宽度：中文窄、英文长，写死就会挤或留白太多。"""
        s = self.scale
        try:
            ft = tkfont.Font(root=self.root, family=fam, size=-t_px, weight="bold")
            fs = tkfont.Font(root=self.root, family=fam, size=-s_px)
            text_w = max(ft.measure(title), fs.measure(sub))
            btn_w = fs.measure(snooze_txt) + int(16 * s) + fs.measure(skip_txt)
        except Exception:
            text_w, btn_w = int(240 * s), int(150 * s)
        need = int(26 * s) + text_w + int(26 * s) + btn_w + int(16 * s)
        return int(max(BASE_W * s, min(need, MAX_W * s)))

    def _snooze(self):
        cb = self.on_snooze
        self.destroy()
        if cb:
            cb()

    def _schedule(self, ms, fn):
        if not self.alive:
            return
        try:
            self._after.append(self.win.after(ms, fn))
        except tk.TclError:
            pass

    def _fade_in(self, step=0, steps=7):
        if not self.alive:
            return
        a = TARGET_ALPHA * (step / float(steps))
        try:
            self.win.attributes("-alpha", a)
        except tk.TclError:
            pass
        if step < steps:
            self._schedule(18, lambda: self._fade_in(step + 1, steps))
        else:
            self._schedule(100, self._tick_countdown)

    def _tick(self):
        """倒计时驱动：每 100ms 走一步，悬停时停住。"""
        self._schedule(100, self._tick_countdown)

    def _tick_countdown(self):
        if not self.alive:
            return
        if not self.hover:
            self.remain -= 0.1
        # 有些全屏软件（监控/播放器）自己也置顶，会反复把自己压上来，
        # 所以提醒窗存活期间每隔约 400ms 重新抢一次最上层，直到它消失。
        self._ticks += 1
        if self._ticks % 4 == 0:
            winapi.show_no_activate(self.hwnd)
        frac = max(0.0, min(1.0, self.remain / self.total))
        x1 = self.bar_x0 + (self.bar_x1 - self.bar_x0) * frac
        try:
            self.canvas.coords(self.bar, self.bar_x0, self.bar_y, x1,
                               self.bar_y + int(2 * self.scale))
        except tk.TclError:
            return
        if self.remain <= 0:
            self._fade_out()
        else:
            self._schedule(100, self._tick_countdown)

    def _fade_out(self, step=6):
        if not self.alive:
            return
        try:
            self.win.attributes("-alpha", TARGET_ALPHA * (step / 6.0))
        except tk.TclError:
            pass
        if step > 0:
            self._schedule(16, lambda: self._fade_out(step - 1))
        else:
            self.destroy()

    def destroy(self):
        self.alive = False
        for aid in self._after:
            try:
                self.win.after_cancel(aid)
            except Exception:
                pass
        self._after = []
        try:
            self.win.destroy()
        except Exception:
            pass
