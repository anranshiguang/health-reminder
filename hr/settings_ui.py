# -*- coding: utf-8 -*-
"""设置 / 关于窗口（有界面的部分就这两个，平时不占屏幕）。

视觉层是手写的：白色卡片 + 1px 淡边框 + 统一行距 + 主次按钮。
没有引第三方 UI 库 —— tkinter 是系统自带的，好看与否只取决于
配色和留白，跟内存没关系。窗口打开期间多几 MB，关掉立刻释放，
托盘常驻的开销一点没变。
"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from . import __version__, config, i18n

WIN_W = 500
LANG_CODES = ("auto", "zh", "en")

BG = "#F4F6FA"          # 窗口底色
CARD = "#FFFFFF"        # 卡片
BORDER = "#E3E8F0"      # 卡片描边
TEXT = "#2A3342"        # 正文
TITLE = "#161E2B"       # 卡片标题
MUTED = "#8A94A6"       # 说明文字
ACCENT = "#2F6BEB"      # 主色
ACCENT_D = "#1F58C8"    # 主色按下
OK = "#22C55E"          # 状态点
LABEL_W = 88            # 左列标签宽度（像素），保证所有输入框竖直对齐


def _prep_font():
    try:
        fam = i18n.font()
        tkfont.nametofont("TkDefaultFont").configure(family=fam, size=9)
        tkfont.nametofont("TkTextFont").configure(family=fam, size=9)
    except Exception:
        pass


def _style():
    """统一控件外观。

    刻意不用 clam 主题：它能把边框颜色改得很精致，但复选框的勾会被画成
    一个「✕」，在 Windows 上看着像出错。系统自带主题（vista）的勾、下拉
    箭头都更正常，只需把控件底色对齐卡片的白，别留一块灰。
    """
    st = ttk.Style()
    st.configure(".", background=CARD, foreground=TEXT)
    for name in ("TEntry", "TSpinbox"):
        st.configure(name, fieldbackground="#FFFFFF", background="#FFFFFF",
                     insertcolor=TEXT, padding=(5, 2))
    st.configure("TCheckbutton", background=CARD, foreground=TEXT,
                 focuscolor=CARD, padding=0)
    st.map("TCheckbutton", background=[("active", CARD), ("pressed", CARD)])
    st.configure("TCombobox", padding=(5, 2))
    st.map("TCombobox", fieldbackground=[("readonly", "#FFFFFF")])


def _set_icon(win):
    """窗口左上角用自绘图标，别留 Tk 的羽毛。"""
    from .icon import ico_path
    p = ico_path()
    if not p:
        return
    try:
        win.iconbitmap(default=p)
    except Exception:
        pass


def _day_names():
    return [(d, i18n.t("day.%d" % d)) for d in range(1, 8)]


# ---------------- 小部件 ----------------
class _Card(object):
    """一张白卡片的可编辑区域。

    卡里所有行都 grid 在同一个容器上 —— 这是关键。早先每行各建一个 Frame
    各自 grid，列宽由各自那一行最长的标签决定，于是「生效时段」的输入框在
    x=108、「午休免打扰」在 x=126，肉眼一看就是歪的。挂在同一张网格上，
    列宽取全卡最宽的那个标签，所有输入框必然落在同一条竖线上。
    """

    def __init__(self, inner, area):
        self.inner = inner
        self.area = area
        self.n = 0
        self.row_labels = {}     # 行号 -> (标签控件, 原字体, 原颜色)

    def _register(self, r, widget):
        """记住这一行的标签控件，供「选中整行时放大变色」用。"""
        if widget is None:
            return
        self.row_labels[r] = (widget, widget.cget("font"), widget.cget("fg"))

    def row(self, label=None, check=None):
        r = self.n
        self.n += 1
        if check is not None:
            # 开关型：勾选框连同文字就是左列，右边的输入框照样对齐
            chk = _Check(self.area, label or "", check)
            chk.grid(row=r, column=0, sticky="w", pady=1)
            chk._hr_card, chk._hr_row = self, r
            self._register(r, chk.label)
        elif label:
            lbl = tk.Label(self.area, text=label, bg=CARD, fg=TEXT, anchor="w",
                           font=(i18n.font(), 9))
            lbl.grid(row=r, column=0, sticky="w", pady=1)
            self._register(r, lbl)
        box = tk.Frame(self.area, bg=CARD)
        box.grid(row=r, column=1, sticky="w", pady=1)
        box._hr_card, box._hr_row = self, r
        return box

    def full(self, text, var):
        """整行一句话的勾选框，跨两列、贴着卡片左边缘。"""
        chk = _Check(self.area, text, var)
        chk.grid(row=self.n, column=0, columnspan=2, sticky="w", pady=1)
        chk._hr_card, chk._hr_row = self, self.n
        self._register(self.n, chk.label)
        self.n += 1

    def highlight(self, r):
        """选中第 r 行：只把这一行左边的标签文字放大、变绿，3 秒后复原。

        全卡片共用这一套逻辑 —— 不管是数字框、时间框还是勾选框，点到哪一行
        都调用它。不画整行的底框，也不高亮框里的数字（框本来就小，放大挤不下）。
        """
        prev = getattr(self, "_hl", None)
        if prev:
            lbl, font, fg = prev
            try:
                lbl.configure(font=font, fg=fg)
            except tk.TclError:
                pass
        self._hl = None
        if getattr(self, "_hl_job", None):
            try:
                self.area.after_cancel(self._hl_job)
            except Exception:
                pass
            self._hl_job = None
        item = self.row_labels.get(r)
        if not item:
            return
        lbl, font, fg = item
        try:
            lbl.configure(font=(i18n.font(), 11, "bold"), fg="#16A34A")
        except tk.TclError:
            return
        self._hl = item
        self._hl_job = self.area.after(3000, self._unhighlight)

    def _unhighlight(self):
        self._hl_job = None
        prev = getattr(self, "_hl", None)
        if prev:
            lbl, font, fg = prev
            try:
                lbl.configure(font=font, fg=fg)
            except tk.TclError:
                pass
            self._hl = None

    def wire(self, box, r):
        """给这一行的所有控件挂上「一交互就高亮行标签」。

        bind 用 add="+" 追加，不会覆盖控件自己的点击 / 滚轮处理。
        """
        seen = set()

        def walk(w):
            if id(w) in seen:
                return
            seen.add(id(w))
            try:
                w.bind("<Button-1>", lambda e, rr=r: self.highlight(rr), add="+")
                w.bind("<MouseWheel>", lambda e, rr=r: self.highlight(rr), add="+")
            except tk.TclError:
                pass
            for child in w.winfo_children():
                walk(child)

        walk(box)

    def hint(self, s):
        """灰色说明文字也走网格，这样它的位置跟着调用顺序走。

        早先为了让说明文字缩进，用 pack 塞进卡片容器 —— 结果它永远排在
        所有 grid 行的下面，把「系统集成」里本该紧跟复选框的说明挤到了
        最底部，中间还空出一段。
        """
        lbl = tk.Label(self.area, text=s, bg=CARD, fg=MUTED, anchor="w",
                       justify="left", font=(i18n.font(), 8), wraplength=400)
        lbl.grid(row=self.n, column=0, columnspan=2, sticky="w", pady=(5, 1))
        self.n += 1


def _card(parent, title, note=None):
    """一张白卡片，返回可放内容的 _Card。note 是标题右边的灰色小字，
    用来放「格式示例」这类一句话说明，省一行高度。"""
    outer = tk.Frame(parent, bg=CARD, highlightbackground=BORDER,
                     highlightthickness=1)
    outer.pack(fill="x", pady=(0, 8))
    inner = tk.Frame(outer, bg=CARD, padx=14, pady=10)
    inner.pack(fill="x")
    head = tk.Frame(inner, bg=CARD)
    head.pack(anchor="w", pady=(0, 6))
    tick = tk.Frame(head, bg=ACCENT, width=3, height=12)
    tick.pack(side="left", padx=(0, 7))
    tick.pack_propagate(False)
    tk.Label(head, text=title, bg=CARD, fg=TITLE,
             font=(i18n.font(), 9, "bold")).pack(side="left")
    if note:
        tk.Label(head, text=note, bg=CARD, fg=MUTED,
                 font=(i18n.font(), 8)).pack(side="left", padx=(10, 0))
    area = tk.Frame(inner, bg=CARD)
    area.pack(fill="x")
    area.columnconfigure(0, minsize=LABEL_W)
    area.columnconfigure(1, weight=1)
    return _Card(inner, area)


def _text(parent, s, color=TEXT, size=9, bold=False, wrap=0):
    f = (i18n.font(), size, "bold") if bold else (i18n.font(), size)
    lbl = tk.Label(parent, text=s, bg=CARD, fg=color, font=f,
                   anchor="w", justify="left")
    if wrap:
        lbl.configure(wraplength=wrap)
    return lbl


class _NumBox(tk.Canvas):
    """自绘数字框：右侧上下箭头各占一半、紧贴无空隙。

    ttk.Spinbox 的箭头是系统画的，上下两个按钮之间有一道明显的凹槽，
    在一个 22px 高的小框里显得很空。这里整块自己画：白底 + 淡边框 +
    两个首尾相连的三角，点上半 +1、下半 -1，滚轮同样有效。
    """

    def __init__(self, parent, var, lo, hi, width=54, height=22):
        tk.Canvas.__init__(self, parent, width=width, height=height, bg=CARD,
                           highlightthickness=0, bd=0)
        self.var, self.lo, self.hi = var, lo, hi
        self.w, self.h = width, height
        self.arrow_x = width - 17
        self.entry = tk.Entry(self, textvariable=var, bd=0, relief="flat",
                              bg="#FFFFFF", fg=TEXT, justify="center",
                              highlightthickness=0, insertbackground=ACCENT,
                              font=(i18n.font(), 9), width=3)
        self._draw()
        self.bind("<Button-1>", self._click)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self._paint_arrows())
        self.entry.bind("<MouseWheel>", self._wheel)
        var.trace("w", lambda *a: self._paint_arrows())

    def _draw(self):
        self.delete("all")
        self.create_rectangle(0.5, 0.5, self.w - 0.5, self.h - 0.5,
                              fill="#FFFFFF", outline=BORDER)
        self.create_window(1, 1, anchor="nw", window=self.entry,
                           width=self.arrow_x - 2, height=self.h - 2)
        self._paint_arrows()

    def _paint_arrows(self, hover=None):
        # 先清掉旧的箭头（保留边框和 Entry 窗口）
        for it in getattr(self, "_arrows", ()):
            try:
                self.delete(it)
            except tk.TclError:
                pass
        ax, mid = self.arrow_x, self.h // 2
        # 右侧做成上下两格浅灰按钮，铺满高度、中间只隔一条 1px 细线。
        # 每格中央一个小三角（不是过去那种拉满的菱形），鼠标移上去整格变蓝。
        items = []
        for name, y0, y1 in (("up", 4, mid - 2), ("down", mid + 2, self.h - 4)):
            active = hover == name
            cx = ax + (self.w - ax) / 2.0
            if name == "up":
                pts = (cx, y0, cx - 3, y1, cx + 3, y1)
            else:
                pts = (cx - 3, y0, cx + 3, y0, cx, y1)
            items.append(self.create_polygon(
                pts, fill=ACCENT if active else "#8FA0B8", outline=""))
        # 中间一条淡分隔线即可，不再画整块浅灰格子
        self._arrows = tuple(items)

    def _motion(self, e):
        if e.x < self.arrow_x:
            hover = None
        else:
            hover = "up" if e.y < self.h // 2 else "down"
        if hover != getattr(self, "_hover", None):
            self._hover = hover
            self._paint_arrows(hover)

    def _step(self, d):
        try:
            v = int(self.var.get())
        except (ValueError, tk.TclError):
            return
        self.var.set(max(self.lo, min(self.hi, v + d)))

    def _click(self, e):
        if e.x >= self.arrow_x:
            self._step(1 if e.y < self.h // 2 else -1)
        else:
            self.entry.focus_set()

    def _wheel(self, e):
        self._step(1 if e.delta > 0 else -1)
        return "break"


class _TimeBox(tk.Canvas):
    """自绘时间框：点「时」改时、点「分」改分。

    选中的一半放大、变绿，而不是像 Entry 那样把整块文字刷成蓝色；
    3 秒没有操作就自动取消选中。滚轮作用于当前选中的那一半，
    没点击过时按原来的整体 5 分钟步进，保证老习惯还能用。
    """

    IDLE_MS = 3000
    GREEN = "#16A34A"

    def __init__(self, parent, var, width=64, height=22):
        tk.Canvas.__init__(self, parent, width=width, height=height,
                           bg=CARD, highlightthickness=0, bd=0)
        self.var = var
        self.w, self.h = width, height
        self.part = None          # None / 'h' / 'm'
        self._idle = None
        self._draw()
        self.bind("<Button-1>", self._click)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Destroy>", self._on_destroy)
        var.trace("w", lambda *a: self._draw())

    def _parse(self):
        try:
            hh, mm = self.var.get().strip().split(":")
            return int(hh), int(mm)
        except Exception:
            return 0, 0

    def _draw(self):
        self.delete("all")
        # 浅灰底 + 稍深的描边，才能在白色卡片上看清框的边界
        self.create_rectangle(0.5, 0.5, self.w - 0.5, self.h - 0.5,
                              fill="#F8FAFD", outline="#C3CDDC")
        hh, mm = self._parse()
        # 框里的数字始终普通显示。选中的视觉反馈交给行标签（放大变绿），
        # 因为框本身只有 64px 宽，数字放大后会挤掉冒号，得不偿失。
        fh = fm = (i18n.font(), 9)
        ch = cm = TEXT
        try:
            ft = tkfont.Font(root=self, family=i18n.font(), size=9)
            half = ft.measure("00") + 1
            colon = ft.measure(":")
        except Exception:
            half, colon = 14, 4
        total = half * 2 + colon
        x = (self.w - total) / 2.0
        y = self.h // 2
        self.create_text(x, y, text="%02d" % hh, font=fh, fill=ch, anchor="w")
        self.create_text(x + half, y, text=":", font=(i18n.font(), 9),
                         fill=MUTED, anchor="w")
        self.create_text(x + half + colon, y, text="%02d" % mm,
                         font=fm, fill=cm, anchor="w")

    def _touch(self):
        """每次操作都重新计时 3 秒，到点恢复普通样式。"""
        if self._idle:
            try:
                self.after_cancel(self._idle)
            except Exception:
                pass
        self._idle = self.after(self.IDLE_MS, self._deselect)
        self._draw()

    def _deselect(self):
        self._idle = None
        self.part = None
        self._draw()

    def _click(self, e):
        self.part = "h" if e.x < self.w // 2 else "m"
        self._touch()

    def _wheel(self, e):
        hh, mm = self._parse()
        d = 1 if e.delta > 0 else -1
        if self.part == "h":
            hh = (hh + d) % 24
        elif self.part == "m":
            step = 1 if (e.state & 0x0004) else 5
            mm = (mm + step * d) % 60
        else:
            mins = (hh * 60 + mm + d * 5) % 1440
            hh, mm = mins // 60, mins % 60
        self.var.set("%02d:%02d" % (hh, mm))
        self._touch()
        return "break"

    def _on_destroy(self, e):
        if self._idle:
            try:
                self.after_cancel(self._idle)
            except Exception:
                pass
            self._idle = None


class _Check(tk.Frame):
    """自绘复选框：文字在前、方框在后，点哪都切换。"""

    def __init__(self, parent, text, variable, size=12):
        tk.Frame.__init__(self, parent, bg=CARD)
        self.var = variable
        self.size = size
        self.label = tk.Label(self, text=text, bg=CARD, fg=TEXT, anchor="w",
                              font=(i18n.font(), 9))
        self.label.pack(side="left")
        self.box = tk.Canvas(self, width=size + 2, height=size + 2, bg=CARD,
                             highlightthickness=0, bd=0)
        self.box.pack(side="left", padx=(6, 0))
        self._draw()
        variable.trace("w", lambda *a: self._draw())
        for w in (self, self.box):
            w.bind("<Button-1>", self._toggle)
        for child in self.winfo_children():
            child.bind("<Button-1>", self._toggle)

    def _draw(self):
        c = self.box
        c.delete("all")
        s = self.size
        on = bool(self.var.get())
        c.create_rectangle(1, 1, s + 1, s + 1, fill="#FFFFFF" if not on else ACCENT,
                           outline=BORDER if not on else ACCENT)
        if on:
            c.create_line(3, s // 2 + 1, 6, s - 1, fill="#FFFFFF", width=2)
            c.create_line(6, s - 1, s, 2, fill="#FFFFFF", width=2)

    def _toggle(self, e):
        self.var.set(not bool(self.var.get()))


def _btn(parent, s, cmd, primary=False):
    if primary:
        return tk.Button(parent, text=s, command=cmd, bg=ACCENT, fg="#FFFFFF",
                         activebackground=ACCENT_D, activeforeground="#FFFFFF",
                         relief="flat", bd=0, padx=22, pady=6, cursor="hand2",
                         font=(i18n.font(), 9))
    return tk.Button(parent, text=s, command=cmd, bg=CARD, fg=TEXT,
                     activebackground="#EDF1F8", activeforeground=TEXT,
                     relief="flat", bd=0, padx=16, pady=6, cursor="hand2",
                     highlightbackground=BORDER, highlightthickness=1,
                     font=(i18n.font(), 9))


class SettingsWindow(object):
    def __init__(self, root, cfg, on_save, get_status=None, on_close=None):
        _prep_font()
        _style()
        self.on_save = on_save
        self.on_close = on_close
        self.get_status = get_status
        self._status_job = None

        self.win = tk.Toplevel(root)
        self.win.title(i18n.t("set.title"))
        self.win.resizable(False, False)
        self.win.configure(bg=BG)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        self._build_header()
        body = tk.Frame(self.win, bg=BG, padx=16, pady=14)
        body.pack(fill="both", expand=True)

        # ---- 提醒节奏 ----
        c = _card(body, i18n.t("group.rhythm"))
        self.short_var = tk.IntVar(value=cfg["short_min"])
        self.long_var = tk.IntVar(value=cfg["long_min"])
        b = c.row(i18n.t("set.every"))
        _NumBox(b, self.short_var, 1, 180).pack(side="left")
        _text(b, i18n.t("set.min_short")).pack(side="left", padx=(6, 0))
        b = c.row(i18n.t("set.every"))
        _NumBox(b, self.long_var, 2, 360).pack(side="left")
        _text(b, i18n.t("set.min_long")).pack(side="left", padx=(6, 0))
        self.water_var = tk.BooleanVar(value=cfg.get("water_enabled", True))
        self.water_min_var = tk.IntVar(value=cfg.get("water_min", 60))
        b = c.row(i18n.t("set.water"), self.water_var)
        _NumBox(b, self.water_min_var, 15, 240).pack(side="left")
        _text(b, i18n.t("set.water_min")).pack(side="left", padx=(6, 0))
        c.hint(i18n.t("set.rhythm_hint"))

        # ---- 提示窗 ----
        c = _card(body, i18n.t("group.toast"))
        self.toast_var = tk.IntVar(value=cfg["toast_seconds"])
        self.sound_var = tk.BooleanVar(value=cfg["sound"])
        b = c.row(i18n.t("set.stay"))
        _NumBox(b, self.toast_var, 3, 60).pack(side="left")
        _text(b, i18n.t("set.seconds_auto")).pack(side="left", padx=(6, 0))
        _Check(b, i18n.t("set.sound"), self.sound_var).pack(side="left", padx=(12, 0))
        c.hint(i18n.t("set.toast_hint"))

        # ---- 生效时间（含久坐判定，两者都是「算不算时间」） ----
        c = _card(body, i18n.t("group.hours"), i18n.t("set.hours_note"))
        self.start_var = tk.StringVar(value=cfg["active_start"])
        self.end_var = tk.StringVar(value=cfg["active_end"])
        b = c.row(i18n.t("set.active_range"))
        _TimeBox(b, self.start_var).pack(side="left")
        _text(b, i18n.t("set.to")).pack(side="left", padx=6)
        _TimeBox(b, self.end_var).pack(side="left")

        self.lunch_var = tk.BooleanVar(value=cfg["lunch_enabled"])
        self.lunch_s_var = tk.StringVar(value=cfg["lunch_start"])
        self.lunch_e_var = tk.StringVar(value=cfg["lunch_end"])
        b = c.row(i18n.t("set.lunch"), self.lunch_var)
        _TimeBox(b, self.lunch_s_var).pack(side="left")
        _text(b, i18n.t("set.to")).pack(side="left", padx=6)
        _TimeBox(b, self.lunch_e_var).pack(side="left")

        b = c.row(i18n.t("set.workdays"))
        self.day_vars = {}
        for d, name in _day_names():
            v = tk.BooleanVar(value=d in cfg["workdays"])
            self.day_vars[d] = v
            _Check(b, name, v).pack(side="left", padx=(0, 6))

        self.idle_var = tk.IntVar(value=cfg["idle_minutes"])
        b = c.row(i18n.t("set.idle"))
        _NumBox(b, self.idle_var, 1, 120).pack(side="left")
        _text(b, i18n.t("set.idle_min")).pack(side="left", padx=(6, 0))

        # ---- 系统与语言 ----
        c = _card(body, i18n.t("group.system"))
        self.dnd_var = tk.BooleanVar(value=cfg.get("respect_dnd", False))
        c.full(i18n.t("set.dnd"), self.dnd_var)
        c.hint(i18n.t("set.dnd_hint"))

        self._lang_codes = list(LANG_CODES)
        self._lang_names = [i18n.t("lang." + x) for x in self._lang_codes]
        cur = cfg.get("language", "auto")
        self.lang_var = tk.StringVar(
            value=self._lang_names[self._lang_codes.index(cur)]
            if cur in self._lang_codes else self._lang_names[0])
        b = c.row(i18n.t("set.lang_label"))
        ttk.Combobox(b, textvariable=self.lang_var, values=self._lang_names,
                     state="readonly", width=13).pack(side="left")

        # 所有卡片的每一行都接上「交互即高亮该行标签」，一套逻辑通用。
        self._wire_all(body)

        self._build_footer()
        self._center()
        self._tick_status()

    def _wire_all(self, parent):
        """找出所有带 _hr_card 标记的容器，统一接上行高亮。"""
        for w in parent.winfo_children():
            card, r = getattr(w, "_hr_card", None), getattr(w, "_hr_row", None)
            if card is not None and r is not None:
                card.wire(w, r)
            self._wire_all(w)

    # ---------- 头部 / 底部 ----------
    def _build_header(self):
        head = tk.Frame(self.win, bg=CARD)
        head.pack(fill="x")
        inner = tk.Frame(head, bg=CARD, padx=16, pady=13)
        inner.pack(fill="x")

        self.status_var = tk.StringVar(value=i18n.t("set.status_dash"))
        dot = tk.Canvas(inner, width=9, height=9, bg=CARD,
                        highlightthickness=0, bd=0)
        dot.pack(side="left", pady=(3, 0))
        dot.create_oval(1, 1, 8, 8, fill=OK, outline="")
        tk.Label(inner, textvariable=self.status_var, bg=CARD, fg=TEXT,
                 font=(i18n.font(), 9)).pack(side="left", padx=(8, 0))
        tk.Label(inner, text="v" + __version__, bg=CARD, fg=MUTED,
                 font=(i18n.font(), 8)).pack(side="right")

        tk.Frame(self.win, bg=BORDER, height=1).pack(fill="x")

    def _build_footer(self):
        tk.Frame(self.win, bg=BORDER, height=1).pack(fill="x")
        foot = tk.Frame(self.win, bg=CARD, padx=16, pady=12)
        foot.pack(fill="x")
        _btn(foot, i18n.t("btn.save"), self._save, primary=True).pack(side="right")
        _btn(foot, i18n.t("btn.cancel"), self.close).pack(side="right", padx=(0, 8))
        _btn(foot, i18n.t("btn.reset"), self._reset).pack(side="left")

    def _center(self):
        self.win.update_idletasks()
        w = max(WIN_W, self.win.winfo_reqwidth())
        h = self.win.winfo_reqheight()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry("%dx%d+%d+%d" % (w, h,
                                           max(0, (sw - w) // 2),
                                           max(0, (sh - h) // 3)))
        self.win.lift()
        self.win.attributes("-topmost", True)
        self.win.after(400, self._safe_topmost_off)
        self.win.focus_force()

    def _safe_topmost_off(self):
        try:
            self.win.attributes("-topmost", False)
        except Exception:
            pass

    def _tick_status(self):
        if self.get_status:
            try:
                self.status_var.set(self.get_status())
            except Exception:
                pass
        try:
            self._status_job = self.win.after(1000, self._tick_status)
        except Exception:
            self._status_job = None

    # ---------- 动作 ----------
    def _reset(self):
        d = config.DEFAULTS
        self.short_var.set(d["short_min"])
        self.long_var.set(d["long_min"])
        self.water_var.set(d["water_enabled"])
        self.water_min_var.set(d["water_min"])
        self.toast_var.set(d["toast_seconds"])
        self.sound_var.set(d["sound"])
        self.start_var.set(d["active_start"])
        self.end_var.set(d["active_end"])
        for k, v in self.day_vars.items():
            v.set(k in d["workdays"])
        self.lunch_var.set(d["lunch_enabled"])
        self.lunch_s_var.set(d["lunch_start"])
        self.lunch_e_var.set(d["lunch_end"])
        self.idle_var.set(d["idle_minutes"])
        self.dnd_var.set(d["respect_dnd"])
        self.lang_var.set(self._lang_names[0])

    def _save(self):
        def num(var, lo, hi, name):
            try:
                v = int(var.get())
            except Exception:
                raise ValueError(i18n.t("msg.num", name))
            if not (lo <= v <= hi):
                raise ValueError(i18n.t("msg.range", name, lo, hi))
            return v

        try:
            cfg = {
                "short_min": num(self.short_var, 1, 180, i18n.t("field.short")),
                "long_min": num(self.long_var, 2, 360, i18n.t("field.long")),
                "water_enabled": bool(self.water_var.get()),
                "water_min": num(self.water_min_var, 15, 240, i18n.t("field.water")),
                "toast_seconds": num(self.toast_var, 3, 60, i18n.t("field.toast")),
                "sound": bool(self.sound_var.get()),
                "workdays": sorted([d for d, v in self.day_vars.items() if v.get()]),
                "active_start": self.start_var.get().strip(),
                "active_end": self.end_var.get().strip(),
                "lunch_enabled": bool(self.lunch_var.get()),
                "lunch_start": self.lunch_s_var.get().strip(),
                "lunch_end": self.lunch_e_var.get().strip(),
                "idle_minutes": num(self.idle_var, 1, 120, i18n.t("field.idle")),
                "respect_dnd": bool(self.dnd_var.get()),
                "language": self._selected_lang(),
                "first_run_done": True,
            }
        except (ValueError, tk.TclError) as e:
            messagebox.showwarning(i18n.t("msg.title"), str(e), parent=self.win)
            return

        if not cfg["workdays"]:
            messagebox.showwarning(i18n.t("msg.title"), i18n.t("msg.no_workday"),
                                   parent=self.win)
            return
        for key, label in (("active_start", i18n.t("field.active_start")),
                           ("active_end", i18n.t("field.active_end")),
                           ("lunch_start", i18n.t("field.lunch_start")),
                           ("lunch_end", i18n.t("field.lunch_end"))):
            if not config.is_hhmm(cfg[key]):
                messagebox.showwarning(i18n.t("msg.title"), i18n.t("msg.hhmm", label),
                                       parent=self.win)
                return
        if config.to_minutes(cfg["active_start"]) == config.to_minutes(cfg["active_end"]):
            messagebox.showwarning(i18n.t("msg.title"), i18n.t("msg.same_time"),
                                   parent=self.win)
            return
        if cfg["long_min"] % cfg["short_min"] != 0:
            messagebox.showwarning(i18n.t("msg.title"), i18n.t("msg.multiple"),
                                   parent=self.win)
            return

        cfg = config.sanitize(cfg)
        try:
            self.on_save(cfg)
        except Exception:
            pass
        self.close()

    def _selected_lang(self):
        name = self.lang_var.get()
        try:
            return self._lang_codes[self._lang_names.index(name)]
        except ValueError:
            return "auto"

    def close(self):
        if self._status_job:
            try:
                self.win.after_cancel(self._status_job)
            except Exception:
                pass
            self._status_job = None
        try:
            self.win.destroy()
        except Exception:
            pass
        if self.on_close:
            try:
                self.on_close()
            except Exception:
                pass


class AboutWindow(object):
    def __init__(self, root, on_close=None, on_open_config=None, on_quit=None):
        _prep_font()
        _style()
        self.on_close = on_close
        self.win = tk.Toplevel(root)
        self.win.title(i18n.t("about.title"))
        self.win.resizable(False, False)
        self.win.configure(bg=BG)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        card = tk.Frame(self.win, bg=CARD, highlightbackground=BORDER,
                        highlightthickness=1)
        card.pack(fill="both", expand=True, padx=16, pady=16)
        body = tk.Frame(card, bg=CARD, padx=18, pady=16)
        body.pack(fill="both", expand=True)

        _text(body, i18n.t("about.name"), TITLE, 13, True).pack(anchor="w")
        _text(body, i18n.t("about.version", __version__), MUTED, 8).pack(
            anchor="w", pady=(3, 11))
        _text(body, i18n.t("about.desc"), TEXT, 9).pack(anchor="w")

        tk.Frame(body, bg=BORDER, height=1).pack(fill="x", pady=13)

        _text(body, i18n.t("about.repo"), MUTED, 8).pack(anchor="w")
        link = tk.Label(body, text="github.com/anranshiguang/health-reminder",
                        bg=CARD, fg=ACCENT, cursor="hand2",
                        font=(i18n.font(), 9, "underline"))
        link.pack(anchor="w", pady=(3, 2))
        link.bind("<Button-1>", lambda e: self._open_repo())
        _text(body, "MIT License · © 2026", MUTED, 8).pack(anchor="w", pady=(7, 0))

        tk.Frame(self.win, bg=BORDER, height=1).pack(fill="x")
        foot = tk.Frame(self.win, bg=CARD, padx=16, pady=12)
        foot.pack(fill="x")
        if on_quit:
            _btn(foot, i18n.t("btn.quit"), on_quit).pack(side="left")
        if on_open_config:
            _btn(foot, i18n.t("btn.config_folder"),
                 on_open_config).pack(side="left", padx=(8, 0))
        _btn(foot, i18n.t("btn.close"), self.close, primary=True).pack(side="right")

        self._center()

    def _open_repo(self):
        import webbrowser
        try:
            webbrowser.open("https://github.com/anranshiguang/health-reminder")
        except Exception:
            pass

    def _center(self):
        self.win.update_idletasks()
        w = max(380, self.win.winfo_reqwidth())
        h = self.win.winfo_reqheight()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry("%dx%d+%d+%d" % (w, h,
                                           max(0, (sw - w) // 2),
                                           max(0, (sh - h) // 3)))
        self.win.lift()
        self.win.focus_force()

    def close(self):
        try:
            self.win.destroy()
        except Exception:
            pass
        if self.on_close:
            try:
                self.on_close()
            except Exception:
                pass


def open_window(root, cfg, on_save, get_status=None, on_close=None):
    return SettingsWindow(root, cfg, on_save, get_status, on_close)


def open_about(root, on_close=None, on_open_config=None, on_quit=None):
    return AboutWindow(root, on_close, on_open_config, on_quit)
