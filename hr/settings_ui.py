# -*- coding: utf-8 -*-
"""设置 / 关于窗口（有界面的部分就这两个，平时不占屏幕）。

布局完全对齐参考图：
    顶部一条标题栏（图标 + 名称）
    左侧白色导航栏，选中项是浅蓝圆角胶囊
    右侧浅灰底上排白色圆角卡片，一页放得下、不需要滚动
    底部固定操作栏（恢复默认 / 取消 / 保存）

视觉层全部手写（tkinter + Pillow），没有引第三方 UI 库 —— 窗口打开期间
多几 MB，关掉立刻释放，托盘常驻的开销一点没变。
"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from . import __version__, config, i18n, winapi
from . import fluent as F

WIN_W = 1020
WIN_H = 810
NAV_W = 196
LANG_CODES = ("auto", "zh", "en")
VOL_PCT = {0: "0%", 1: "40%", 2: "70%", 3: "100%"}


def _prep_font():
    try:
        fam = i18n.font()
        tkfont.nametofont("TkDefaultFont").configure(family=fam, size=9)
        tkfont.nametofont("TkTextFont").configure(family=fam, size=9)
    except Exception:
        pass


def _set_icon(win):
    from .icon import ico_path
    p = ico_path()
    if not p:
        return
    try:
        win.iconbitmap(default=p)
    except Exception:
        pass


def _lbl(parent, text, bold=False, fg=None, size=9):
    return tk.Label(parent, text=text, bg=F.SURFACE, fg=fg or F.TEXT,
                    font=F._font(size, bold), anchor="w")


def _row(parent, r, label, build, minsize=104, pady=4):
    """Grid 一行：左边固定宽标签，右边控件区。保证各行左端严格对齐。"""
    parent.columnconfigure(0, minsize=minsize)
    lb = _lbl(parent, label)
    lb.grid(row=r, column=0, sticky="w", pady=pady, padx=(0, 18))
    box = tk.Frame(parent, bg=F.SURFACE)
    box.grid(row=r, column=1, sticky="w", pady=pady)
    build(box)
    return box


class _NavItem(tk.Canvas):
    """导航项：选中时浅蓝圆角胶囊 + 蓝色文字，hover 有淡灰反馈。"""

    def __init__(self, parent, icon, label, command, width=NAV_W - 32,
                 height=44):
        tk.Canvas.__init__(self, parent, width=width, height=height,
                           bg=F.SURFACE, highlightthickness=0, bd=0,
                           cursor="hand2")
        self.w, self.h = width, height
        self.command = command
        self.icons = {False: F._line_icon(icon, 18, F.MUTED),
                      True: F._line_icon(icon, 18, F.ACCENT)}
        self._active = False
        self._hover = False
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self._draw(label)

    def _set_hover(self, on):
        self._hover = on
        self._draw(self._label)

    def set_active(self, on):
        self._active = on
        self._draw(self._label)

    def _draw(self, label):
        self._label = label
        self.delete("all")
        if self._active:
            bg = F.ACCENT_L
        elif self._hover:
            bg = F.HOVER
        else:
            bg = F.SURFACE
        key = ("nav", self.w, self.h, bg)
        if key not in F._IMG_CACHE:
            F._IMG_CACHE[key] = F.ImageTk.PhotoImage(
                F._rounded(self.w, self.h, 10, fill=bg))
        self.create_image(0, 0, anchor="nw", image=F._IMG_CACHE[key])
        fg = F.ACCENT if self._active else (F.TEXT if self._hover else F.MUTED)
        self.create_image(16, self.h // 2, anchor="w",
                          image=self.icons[self._active])
        self.create_text(46, self.h // 2, anchor="w", text=label, fill=fg,
                         font=F._font(9, self._active))


class SettingsWindow(object):
    def __init__(self, root, cfg, on_save, get_status=None, on_close=None,
                 on_open_config=None, on_reopen=None):
        _prep_font()
        self.on_save = on_save
        self.on_close = on_close
        self.on_open_config = on_open_config
        self.on_reopen = on_reopen
        self.get_status = get_status
        self.cfg_in = cfg
        self._status_job = None
        self._toast_job = None
        self._preview = None
        # 卡片右上角开关的登记表：key -> (变量, 开关控件, 容器)
        self._toggles = {}
        self._hint_labels = {}
        self._hint_job = None
        self._hint_key = None

        self.win = tk.Toplevel(root)
        self.win.title(i18n.t("set.title"))
        self.win.configure(bg=F.BG)
        # 固定窗口尺寸：用户之前拖窄后导航占满、右侧内容被压没，
        # 设置页不是文档窗口，不需要自由缩放。
        self.win.resizable(False, False)
        # 高分屏（125%/150%）下字体被 Tk 放大，窗口也要跟着放大，否则字会顶出去
        self.ui_scale = max(1.0, winapi.dpi_scale())
        self.win_w = int(WIN_W * self.ui_scale)
        self.win_h = int(WIN_H * self.ui_scale)
        # 屏幕装不下就别硬撑：压到工作区高度，超出的内容靠页面滚动看。
        # 否则 150% 缩放的笔记本上窗口 1215 高，底部「保存」直接掉到屏幕外。
        try:
            avail = self.win.winfo_screenheight() - 80
            if self.win_h > avail:
                self.win_h = max(560, avail)
        except Exception:
            pass
        self.win.minsize(self.win_w, self.win_h)
        self.win.maxsize(self.win_w, self.win_h)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        self._make_vars(cfg)

        # 布局顺序：顶部栏 → 底部栏 → 中间主体（pack 时先占两端，中间自动铺满）
        self._build_topbar()
        self._build_footer()
        body = tk.Frame(self.win, bg=F.BG)
        body.pack(side="top", fill="both", expand=True)
        self._build_nav(body)

        right = tk.Frame(body, bg=F.BG)
        right.pack(side="left", fill="both", expand=True, padx=(22, 22),
                   pady=(14, 12))
        self.content = right

        self.pages = {}
        self._build_page_reminders()
        self._build_page_more()
        self._build_page_about()
        self._align_rows()

        self._show_page("reminders")
        # 键盘习惯：Esc 关掉不保存，Ctrl+S 保存
        self.win.bind("<Escape>", lambda e: self.close())
        self.win.bind("<Control-s>", lambda e: self._save())
        self.win.bind("<Control-S>", lambda e: self._save())
        # 点窗口里任何地方：把还开着的输入框收起并提交
        self.win.bind("<Button-1>", self._on_any_click, add="+")
        self.win.bind("<MouseWheel>", self._on_wheel, add="+")
        self._center()
        self._tick_status()

    def _on_any_click(self, e):
        """点空白处 = 确认：数字框里的值自动生效，文字框取消选中。

        子控件的点击先执行，这里再兜底，所以点到另一个输入框时它不会被误提交。
        """
        try:
            F.dismiss_editors(self.win, e.x_root, e.y_root)
        except Exception:
            pass

    # ---------- 变量 ----------
    def _make_vars(self, cfg):
        self.short_var = tk.IntVar(value=cfg["short_min"])
        self.long_var = tk.IntVar(value=cfg["long_min"])
        self.short_en = tk.BooleanVar(value=cfg.get("short_enabled", True))
        self.long_en = tk.BooleanVar(value=cfg.get("long_enabled", True))
        self.water_en = tk.BooleanVar(value=cfg.get("water_enabled", True))
        self.water_var = tk.IntVar(value=cfg.get("water_min", 60))
        # 自定义提醒
        self.custom_en = tk.BooleanVar(value=cfg.get("custom_enabled", False))
        self.custom_var = tk.IntVar(value=cfg.get("custom_min", 45))
        self.custom_title = tk.StringVar(value=cfg.get("custom_title", ""))
        self.custom_body = tk.StringVar(value=cfg.get("custom_body", ""))
        self._type_codes = ["normal", "strong"]
        self._type_names = [i18n.t("type.normal"), i18n.t("type.strong")]
        _ct = cfg.get("custom_type", "normal")
        self.custom_type_var = tk.StringVar(
            value=self._type_names[self._type_codes.index(_ct)]
            if _ct in self._type_codes else self._type_names[0])
        self.activity_var = tk.IntVar(value=cfg.get("activity_min", 1))
        self.toast_var = tk.IntVar(value=cfg["toast_seconds"])
        self.sound_var = tk.BooleanVar(value=cfg["sound"])
        self.sound_choice = tk.StringVar(value=i18n.t("snd." + cfg.get("sound_choice", "chime")))
        self.volume_var = tk.IntVar(value=cfg.get("volume_level", 2))
        self.hover_var = tk.BooleanVar(value=cfg.get("hover_pause", True))
        self.position_var = tk.StringVar(value=cfg.get("toast_position", "topright"))
        self.start_var = tk.StringVar(value=cfg["active_start"])
        self.end_var = tk.StringVar(value=cfg["active_end"])
        self.lunch_en = tk.BooleanVar(value=cfg["lunch_enabled"])
        self.lunch_s = tk.StringVar(value=cfg["lunch_start"])
        self.lunch_e = tk.StringVar(value=cfg["lunch_end"])
        self.night_en = tk.BooleanVar(value=cfg.get("night_enabled", False))
        self.night_s = tk.StringVar(value=cfg.get("night_start", "22:00"))
        self.night_e = tk.StringVar(value=cfg.get("night_end", "08:00"))
        self.day_vars = {d: tk.BooleanVar(value=d in cfg["workdays"])
                         for d in range(1, 8)}
        self.idle_var = tk.IntVar(value=cfg["idle_minutes"])
        self.autostart_var = tk.BooleanVar(value=winapi.autostart_enabled())
        self.dnd_var = tk.BooleanVar(value=cfg.get("respect_dnd", False))
        self._lang_codes = list(LANG_CODES)
        self._lang_names = [i18n.t("lang." + x) for x in self._lang_codes]
        cur = cfg.get("language", "auto")
        self.lang_var = tk.StringVar(
            value=self._lang_names[self._lang_codes.index(cur)]
            if cur in self._lang_codes else self._lang_names[0])

    # ---------- 顶部 ----------
    def _build_topbar(self):
        bar = tk.Frame(self.win, bg=F.SURFACE)
        bar.pack(side="top", fill="x")
        inner = tk.Frame(bar, bg=F.SURFACE, padx=22, pady=14)
        inner.pack(fill="x")
        # 顶部只留一处标题，靠图标建立品牌感，不再重复系统标题栏文字
        try:
            from PIL import Image as _Image, ImageTk as _ITK
            from .icon import ico_path
            im = _Image.open(ico_path()).convert("RGBA").resize(
                (32, 32), _Image.LANCZOS)
            self._header_icon = _ITK.PhotoImage(im)
            tk.Label(inner, image=self._header_icon, bg=F.SURFACE,
                     bd=0).pack(side="left", padx=(0, 12))
        except Exception:
            pass
        # 顶栏写字要留给「当前页名」：系统标题栏已经写了「健康提醒 · 设置」，
        # 这里再重复一遍就是两层一样的标题，切页时也看不出自己在哪。
        self._top_title = tk.Label(inner, text=i18n.t("nav.reminders"),
                                   bg=F.SURFACE, fg=F.TEXT,
                                   font=F._font(13, True))
        self._top_title.pack(side="left")
        # 运行状态挪到标题栏右侧：下面的内容页就多出一整行的高度
        self.status_canvas = tk.Canvas(inner, bg=F.SURFACE, width=460,
                                       height=30, highlightthickness=0, bd=0)
        self.status_canvas.pack(side="right")
        self.status_text = i18n.t("set.status_dash")
        self._redraw_status()
        tk.Frame(self.win, bg=F.BORDER, height=1).pack(side="top", fill="x")

    def _build_nav(self, parent):
        nav = tk.Frame(parent, bg=F.SURFACE, width=NAV_W)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        wrap = tk.Frame(nav, bg=F.SURFACE)
        wrap.pack(fill="x", padx=16, pady=(16, 0))
        self.nav_items = {}
        for key, label, icon in (("reminders", "nav.reminders", "alarm"),
                                 ("more", "nav.more", "sliders"),
                                 ("about", "nav.about", "info")):
            it = _NavItem(wrap, icon, i18n.t(label),
                          lambda k=key: self._show_page(k))
            it.pack(fill="x", pady=2)
            self.nav_items[key] = it
        # 导航下半截一大块空白，顺手把版本号放这儿：不占地方，
        # 用户反馈问题时也能一眼说出是哪个版本。
        from . import __version__
        tk.Label(nav, text="v%s" % __version__, bg=F.SURFACE, fg="#AAB4C6",
                 font=F._font(8)).pack(side="bottom", anchor="w", padx=22,
                                        pady=(0, 14))

    def _nav_active(self, key):
        for k, it in self.nav_items.items():
            it.set_active(k == key)

    def _new_page(self, key):
        """每页套一层 ScrollHost，返回内容 Frame —— 页面代码照旧往 page 里塞。"""
        host = F.ScrollHost(self.content, F.BG)
        self.pages[key] = host
        return host.inner

    def _align_rows(self):
        """同一页里所有「标签 + 控件」行，标签列取同一个宽度。

        以前每张卡片各算各的：标签短的那张列宽 104，长的那张被
        「鼠标悬停时暂停倒计时」撑到 144，于是两张卡片的控件左边缘
        差了 40px，上下扫一眼就能看出没对齐。这里统一按该页最宽的
        标签列拉平，控件就都落在同一条竖线上了。
        """
        for host in self.pages.values():
            try:
                host.inner.update_idletasks()
            except Exception:
                continue
            grids = []
            stack = [host.inner]
            while stack:
                node = stack.pop()
                for ch in node.winfo_children():
                    stack.append(ch)
                    # 只认「一行标签 + 一列控件」的两列网格；
                    # 高级设置那种 5 列网格不算，它没有标签列。
                    # 注意 grid_size() 返回的是 (列数, 行数)。
                    if isinstance(ch, tk.Frame) and ch.grid_size()[0] == 2:
                        try:
                            box = ch.grid_bbox(0, 0)
                        except Exception:
                            continue
                        if box[2] > 0:
                            grids.append((ch, box[2]))
            if not grids:
                continue
            need = max(w for _f, w in grids)
            for f, _w in grids:
                try:
                    f.columnconfigure(0, minsize=need)
                except Exception:
                    pass

    def _show_page(self, key):
        self._cur_page = key
        self._nav_active(key)
        for k, p in self.pages.items():
            p.pack_forget()
        if getattr(self, "_top_title", None) is not None:
            self._top_title.configure(text=i18n.t("nav." + key))
        host = self.pages[key]
        host.pack(fill="both", expand=True)
        # 切页回到顶部：上一页滚到中间，切过来还停在中段会很懵
        host.to_top()

    def _on_wheel(self, e):
        """窗口级滚轮：内容页跟着滚。

        数字框/时间框自己处理滚轮并 return "break"，到不了这儿，
        所以不会出现「调数值的同时页面也跟着滚」。
        """
        host = self.pages.get(getattr(self, "_cur_page", "reminders"))
        if host is not None:
            try:
                host.scroll(e.delta)
            except Exception:
                pass

    # ---------- 图标 ----------
    def _card_icons(self):
        """复用提示条的抠图素材，缩放成卡片图标。

        PhotoImage 必须挂在实例上，否则函数返回后被 GC 回收，图标变空白。
        """
        from PIL import ImageTk
        from .toast import _icon
        self._card_icon_imgs = []
        out = []
        for kind in ("short", "long", "water", "custom"):
            try:
                photo = ImageTk.PhotoImage(_icon(kind, 38))
                self._card_icon_imgs.append(photo)   # 保住引用
                out.append(photo)
            except Exception:
                out.append(None)
        return out

    # ---------- 页面：提醒设置 ----------
    def _build_page_reminders(self):
        page = self._new_page("reminders")

        imgs = self._card_icons()
        c, body = F.make_card(page, i18n.t("card.rest"), i18n.t("card.rest.desc"),
                              "#2563EB", icon_img=imgs[0])
        self._toggle_top(c, self.short_en, "short")
        row = tk.Frame(body, bg=F.SURFACE)
        row.pack(anchor="w")
        _lbl(row, i18n.t("set.interval")).pack(side="left", padx=(0, 12))
        self.short_num = F.NumStepper(row, self.short_var, 1, 180,
                                      suffix=i18n.t("set.minutes"))
        self.short_num.on_disabled_click = lambda: self._hint_enable("short")
        self.short_num.pack(side="left")

        c, body = F.make_card(page, i18n.t("card.sport"), i18n.t("card.sport.desc"),
                              "#F59E0B", icon_img=imgs[1])
        self._toggle_top(c, self.long_en, "long")
        row = tk.Frame(body, bg=F.SURFACE)
        row.pack(anchor="w")
        _lbl(row, i18n.t("set.interval")).pack(side="left", padx=(0, 12))
        self.long_num = F.NumStepper(row, self.long_var, 2, 360,
                                     suffix=i18n.t("set.minutes"))
        self.long_num.on_disabled_click = lambda: self._hint_enable("long")
        self.long_num.pack(side="left")
        tk.Frame(row, bg="#E7EBF3", width=1, height=18).pack(
            side="left", padx=18)
        _lbl(row, i18n.t("set.activity")).pack(side="left", padx=(0, 12))
        self.activity_num = F.NumStepper(row, self.activity_var, 1, 30,
                                         suffix=i18n.t("set.minutes"))
        self.activity_num.on_disabled_click = lambda: self._hint_enable("long")
        self.activity_num.pack(side="left")

        c, body = F.make_card(page, i18n.t("card.water"), i18n.t("card.water.desc"),
                              "#38BDF8", icon_img=imgs[2])
        self._toggle_top(c, self.water_en, "water")
        row = tk.Frame(body, bg=F.SURFACE)
        row.pack(anchor="w")
        _lbl(row, i18n.t("set.interval")).pack(side="left", padx=(0, 12))
        self.water_num = F.NumStepper(row, self.water_var, 15, 240,
                                      suffix=i18n.t("set.minutes"))
        self.water_num.on_disabled_click = lambda: self._hint_enable("water")
        self.water_num.pack(side="left")

        # 自定义提醒：自己写标题/内容，自己定间隔和提醒强度
        c, body = F.make_card(page, i18n.t("card.custom"),
                              i18n.t("card.custom.desc"), "#8B5CF6",
                              icon_img=imgs[3])
        self._toggle_top(c, self.custom_en, "custom")
        row = tk.Frame(body, bg=F.SURFACE)
        row.pack(anchor="w")
        _lbl(row, i18n.t("set.custom_title")).pack(side="left", padx=(0, 10))
        self.custom_title_field = F.TextField(
            row, self.custom_title, width=150,
            placeholder=i18n.t("set.custom_title_ph"))
        self.custom_title_field.pack(side="left", padx=(0, 16))
        _lbl(row, i18n.t("set.interval")).pack(side="left", padx=(0, 10))
        self.custom_num = F.NumStepper(row, self.custom_var, 1, 720,
                                       suffix=i18n.t("set.minutes"))
        self.custom_num.pack(side="left", padx=(0, 16))
        _lbl(row, i18n.t("set.custom_type")).pack(side="left", padx=(0, 10))
        self.custom_type_pick = F.Dropdown(row, self.custom_type_var,
                                           self._type_names, width=196)
        self.custom_type_pick.pack(side="left")

        row2 = tk.Frame(body, bg=F.SURFACE)
        row2.pack(anchor="w", pady=(8, 0))
        _lbl(row2, i18n.t("set.custom_body")).pack(side="left", padx=(0, 10))
        self.custom_body_field = F.TextField(
            row2, self.custom_body, width=548,
            placeholder=i18n.t("set.custom_body_ph"))
        self.custom_body_field.pack(side="left")

        # 提醒没开就去点这些框：闪一下上面那个开关，并提示一句
        for w in (self.custom_title_field, self.custom_num,
                  self.custom_type_pick, self.custom_body_field):
            w.on_disabled_click = lambda: self._hint_enable("custom")

        # 高级设置：标题单独一行，下面三项分三列摊开，每列
        # 「上面小标签、下面控件」，列间留竖线。之前全挤在一行，
        # 标签长短不一、控件高低不齐，看着很堵。
        c, body = F.make_card(page, i18n.t("set.advanced"), icon_name="sliders")
        grid = tk.Frame(body, bg=F.SURFACE)
        grid.pack(fill="x", pady=(2, 0))
        # 三列等宽铺满整行，竖分割线落在 1/3、2/3 处，右边才不会空一大块
        for _c in (0, 2, 4):
            grid.columnconfigure(_c, weight=1, uniform="acol")

        def _col(i, label, build):
            cell = tk.Frame(grid, bg=F.SURFACE)
            # 分隔线两侧各留 26px：之前只在左侧留了 24、右侧贴死，
            # 看着「开关/下拉被线挤住」。现在两边对称，留白才均匀。
            cell.grid(row=0, column=i * 2, sticky="nw",
                      padx=(0 if i == 0 else 26, 0 if i == 2 else 26))
            _lbl(cell, label, fg=F.MUTED, size=8).pack(anchor="w")
            box = tk.Frame(cell, bg=F.SURFACE)
            box.pack(anchor="w", pady=(8, 0))
            build(box)
            if i < 2:
                tk.Frame(grid, bg="#E7EBF3", width=1).grid(
                    row=0, column=i * 2 + 1, sticky="ns")

        # 开关比输入框矮 8px，上下各补 4 —— 三列底边才在同一条线上
        _col(0, i18n.t("set.autostart"),
             lambda b: F.Toggle(b, self.autostart_var,
                                on_change=self._on_autostart).pack(side="left",
                                                                   pady=4))
        _col(1, i18n.t("set.dnd_short"),
             lambda b: F.Toggle(b, self.dnd_var).pack(side="left", pady=4))
        def _lang_box(b):
            self.lang_pick = F.Dropdown(b, self.lang_var, self._lang_names,
                                        width=142)
            self.lang_pick.pack(side="left")

        _col(2, i18n.t("set.lang_label"), _lang_box)

        # 开关联动禁用
        for en, nums in ((self.short_en, [self.short_num]),
                         (self.long_en, [self.long_num, self.activity_num]),
                         (self.water_en, [self.water_num]),
                         (self.custom_en, [self.custom_num,
                                           self.custom_title_field,
                                           self.custom_body_field,
                                           self.custom_type_pick])):
            en.trace("w", lambda *a, n=nums, v=en: self._sync_enable(v, n))
            self._sync_enable(en, nums)

    def _redraw_status(self):
        """状态胶囊：宽度跟着文字走，文字变了就重画。"""
        c = self.status_canvas
        h = 30
        c.delete("all")
        try:
            f = tkfont.Font(root=self.win, font=F._font(9))
            need = f.measure(self.status_text) + 54
        except Exception:
            need = 380
        w = max(180, min(660, need))
        if int(c.cget("height")) != h:
            c.configure(height=h)
        if int(c.cget("width")) != w:
            c.configure(width=w)
        img = F._rounded(w, h, h // 2, fill=F.ACCENT_L)
        c._img = F.ImageTk.PhotoImage(img)
        c.create_image(0, 0, anchor="nw", image=c._img)
        c.create_oval(13, 11, 21, 19, fill="#22C55E", outline="")
        c.create_text(30, h // 2, anchor="w", text=self.status_text,
                      fill=F.ACCENT, font=F._font(9))

    def _toggle_top(self, card, var, key=None):
        """卡片右上角的开关 + 「已开启」小字。

        key 用来登记这套开关，方便下面的输入框在被禁用时点上来
        「闪一下这里」（见 _hint_enable）。
        """
        box = tk.Frame(card, bg=F.SURFACE)
        box.place(relx=1.0, x=-22, y=18, anchor="ne")
        tg = F.Toggle(box, var)
        tg.pack(side="left")
        lbl = tk.Label(box, text=i18n.t("set.enabled"), bg=F.SURFACE,
                       fg=F.MUTED, font=F._font(8), cursor="hand2")
        lbl.pack(side="left", padx=(8, 0))
        # 点文字也能切换开关：小字单独点容易点不中
        lbl.bind("<Button-1>", lambda e: var.set(not bool(var.get())))
        if key:
            self._toggles[key] = (var, tg, box)
            var.trace("w", lambda *a, k=key: self._on_toggle_changed(k))
        return tg, box

    def _on_toggle_changed(self, key):
        """开关被打开就把提示收掉，别让那句「先打开开关」一直挂着。"""
        var = self._toggles[key][0]
        if bool(var.get()) and key == self._hint_key:
            self._hide_hint()

    def _hint_enable(self, key):
        """输入框禁用时被点：闪一下这张卡右上角的开关，并短暂弹一句提示。"""
        item = self._toggles.get(key)
        if item is None:
            return
        var, tg, box = item
        if bool(var.get()):
            return
        self._hint_key = key
        tg.flash(3)
        self._show_hint(box, tg, i18n.t("set.enable_hint"))

    def _show_hint(self, box, toggle, text):
        """提示小字临时出现在开关左边（往左长，卡片右边缘不动）。"""
        lbl = self._hint_labels.get(str(box))
        if lbl is None or not lbl.winfo_exists():
            lbl = tk.Label(box, text=text, bg=F.SURFACE, fg=F.ACCENT,
                           font=F._font(8, True))
            self._hint_labels[str(box)] = lbl
        lbl.configure(text=text)
        lbl.pack(side="left", padx=(0, 10), before=toggle)
        if self._hint_job:
            try:
                self.win.after_cancel(self._hint_job)
            except Exception:
                pass
        self._hint_job = self.win.after(2800, self._hide_hint)

    def _hide_hint(self):
        self._hint_job = None
        self._hint_key = None
        for lbl in self._hint_labels.values():
            try:
                lbl.pack_forget()
            except Exception:
                pass

    def _on_autostart(self, on):
        """开机自启要立刻写注册表；写失败就把开关拨回去，不能只改界面。"""
        ok = winapi.set_autostart(on)
        if not ok:
            messagebox.showwarning(i18n.t("msg.title"),
                                   i18n.t("info.autostart_fail_sub"),
                                   parent=self.win)
            self.autostart_var.set(not on)

    def _sync_enable(self, var, widgets):
        on = bool(var.get())
        for w in widgets:
            try:
                if hasattr(w, "set_enabled"):
                    w.set_enabled(on)
                else:
                    w.configure(state="normal" if on else "disabled")
            except Exception:
                pass

    # ---------- 页面：更多设置 ----------
    def _build_page_more(self):
        page = self._new_page("more")

        # ① 通知样式：原来单独占一页，并到这里省掉一个导航项
        c, body = F.make_card(page, i18n.t("set.notify"), icon_name="bell")

        _row(body, 0, i18n.t("set.duration"),
             lambda b: F.NumStepper(b, self.toast_var, 3, 60,
                                    suffix=i18n.t("set.seconds")).pack(side="left"))

        choices = [(k, i18n.t("snd." + k)) for k in ("chime", "bell", "soft", "tick")]
        names = [n for _k, n in choices]
        self._sound_names = names
        self._sound_keys = [k for k, _n in choices]
        cur_key = self.cfg_in.get("sound_choice", "chime")
        self.sound_choice.set(names[self._sound_keys.index(cur_key)]
                              if cur_key in self._sound_keys else names[0])

        def _sound_row(b):
            F.Toggle(b, self.sound_var).pack(side="left", padx=(0, 16))
            F.Dropdown(b, self.sound_choice, names, width=180).pack(side="left")

        _row(body, 1, i18n.t("set.sound_enable"), _sound_row)

        def _vol_row(b):
            # 滑块宽度和上面那排 180px 的下拉框对齐，右边缘落在同一条竖线上
            F.VolumeSlider(b, self.volume_var, width=180).pack(side="left")
            pct = tk.Label(b, text=VOL_PCT.get(int(self.volume_var.get()), "70%"),
                           bg=F.SURFACE, fg=F.MUTED, font=F._font(9), anchor="w",
                           width=6)
            pct.pack(side="left", padx=(10, 0))

            def _sync(*_a):
                pct.configure(text=VOL_PCT.get(int(self.volume_var.get()), "70%"))
            self.volume_var.trace("w", _sync)

        _row(body, 2, i18n.t("set.volume"), _vol_row)

        _row(body, 3, i18n.t("set.hover_pause"),
             lambda b: F.Toggle(b, self.hover_var).pack(side="left"))

        self._pos_codes = ["topright", "bottomright", "custom"]
        self._pos_names = [i18n.t("pos." + k) for k in self._pos_codes]
        cur_pos = self.cfg_in.get("toast_position", "topright")
        self.position_var.set(i18n.t("pos." + cur_pos)
                              if cur_pos in self._pos_codes
                              else self._pos_names[0])

        def _pos_row(b):
            F.Dropdown(b, self.position_var, self._pos_names,
                       width=180).pack(side="left")
            # 旁边放个预览：改完大小/位置马上能看到实际效果，不用等到点提醒
            F.Button(b, i18n.t("btn.preview"), self._preview_toast,
                     height=F.FIELD_H, width=72).pack(side="left", padx=(12, 0))

        _row(body, 4, i18n.t("set.position"), _pos_row)

        # ② 生效时段 + 工作日 + 免打扰 + 空闲检测：合成一张卡，
        #    省掉一张只放星期的卡，避免卡片过多显得碎
        c, body = F.make_card(page, i18n.t("set.active_dnd"), icon_name="sun")

        def _period(b):
            F.TimeField(b, self.start_var).pack(side="left")
            tk.Label(b, text="—", bg=F.SURFACE, fg=F.MUTED,
                     font=F._font(9)).pack(side="left", padx=10)
            F.TimeField(b, self.end_var).pack(side="left")

        _row(body, 0, i18n.t("set.period_label"), _period)

        _row(body, 1, i18n.t("set.workdays"),
             lambda b: F.WeekPicker(b, self.day_vars, width=336).pack(side="left"))

        dnd_pairs = []

        def _mk_dnd(en_var, s_var, e_var):
            def build(b):
                F.Toggle(b, en_var).pack(side="left", padx=(0, 16))
                s = F.TimeField(b, s_var)
                s.pack(side="left")
                tk.Label(b, text="—", bg=F.SURFACE, fg=F.MUTED,
                         font=F._font(9)).pack(side="left", padx=10)
                e = F.TimeField(b, e_var)
                e.pack(side="left")
                # 开关关掉时把时间框一起调暗：不然「夜间免打扰」明明是关的，
                # 右边 22:00 还是黑字，看着像已经在生效
                dnd_pairs.append((en_var, [s, e]))
            return build

        _row(body, 2, i18n.t("set.lunch_dnd"), _mk_dnd(self.lunch_en,
                                                      self.lunch_s, self.lunch_e))
        _row(body, 3, i18n.t("set.night_dnd"), _mk_dnd(self.night_en,
                                                      self.night_s, self.night_e))

        for en_var, flds in dnd_pairs:
            en_var.trace("w", lambda *a, v=en_var, fs=flds:
                         self._sync_enable(v, fs))
            self._sync_enable(en_var, flds)

        def _idle(b):
            F.NumStepper(b, self.idle_var, 1, 120,
                         suffix=i18n.t("set.minutes")).pack(side="left")
            tk.Label(b, text=i18n.t("set.idle_detect_desc"), bg=F.SURFACE,
                     fg=F.MUTED, font=F._font(8)).pack(side="left", padx=(20, 0))

        _row(body, 4, i18n.t("set.idle_detect"), _idle)

        # ③ 其他：配置文件夹从托盘菜单挪到这里。做成一条紧凑的行，
        #    不单独开一张大卡，避免这页多出一整块高。
        c, body = F.make_card(page, "")
        row = tk.Frame(body, bg=F.SURFACE)
        row.pack(fill="x")
        ic = F._line_icon("folder", 22, F.MUTED)
        tk.Label(row, image=ic, bg=F.SURFACE, bd=0).pack(side="left",
                                                         padx=(0, 12))
        texts = tk.Frame(row, bg=F.SURFACE)
        texts.pack(side="left")
        tk.Label(texts, text=i18n.t("set.config_folder"), bg=F.SURFACE, fg=F.TEXT,
                 font=F._font(9), anchor="w").pack(anchor="w")
        tk.Label(texts, text=i18n.t("set.config_folder_desc"), bg=F.SURFACE,
                 fg=F.MUTED, font=F._font(8), anchor="w").pack(anchor="w",
                                                              pady=(2, 0))
        F.Button(row, i18n.t("btn.open"), self._open_config,
                 height=F.FIELD_H, width=78).pack(side="right")

    def _preview_toast(self):
        """按当前界面上的设置弹一条示例提醒，马上能看到大小、按钮和位置。"""
        try:
            F.commit_all_editors()
        except Exception:
            pass
        if self._preview is not None:
            try:
                self._preview.destroy()
            except Exception:
                pass
            self._preview = None
        try:
            from .toast import Toast
            secs = max(3, int(self.toast_var.get()))
            self._preview = Toast(
                self.win, i18n.t("app.short_title"), i18n.t("app.short_sub"),
                "short", float(secs), None,
                position=self._selected_pos(), hover_pause=False,
                pos_xy=(self.cfg_in.get("toast_x", -1),
                        self.cfg_in.get("toast_y", -1)))
        except Exception:
            self._preview = None

    def _open_config(self):
        if self.on_open_config:
            try:
                self.on_open_config()
            except Exception:
                pass

    # ---------- 页面：关于 ----------
    def _build_page_about(self):
        page = self._new_page("about")
        # 不传标题：下面大图标 + 名称已经说明了，再挂一个卡片标题会重复
        c, body = F.make_card(page, "")

        head = tk.Frame(body, bg=F.SURFACE)
        head.pack(fill="x")
        badge = tk.Canvas(head, width=72, height=72, bg=F.SURFACE,
                          highlightthickness=0, bd=0)
        badge.pack(side="left", padx=(0, 22))
        try:
            from PIL import Image as _Image, ImageTk as _ITK
            from .icon import ico_path
            im = _Image.open(ico_path()).convert("RGBA").resize(
                (72, 72), _Image.LANCZOS)
            self._about_icon = _ITK.PhotoImage(im)
            badge.create_image(0, 0, anchor="nw", image=self._about_icon)
        except Exception:
            badge.create_text(36, 36, text="健", fill=F.ACCENT,
                              font=F._font(24, True))
        info = tk.Frame(head, bg=F.SURFACE)
        info.pack(side="left", fill="x", expand=True, pady=4)
        tk.Label(info, text=i18n.t("about.name"), bg=F.SURFACE, fg=F.TEXT,
                 font=F._font(17, True), anchor="w").pack(anchor="w")
        tk.Label(info, text=i18n.t("about.version", __version__), bg=F.SURFACE,
                 fg=F.MUTED, font=F._font(9), anchor="w").pack(anchor="w",
                                                               pady=(6, 0))

        tk.Frame(body, bg=F.BORDER, height=1).pack(fill="x", pady=(20, 16))
        tk.Label(body, text=i18n.t("about.desc"), bg=F.SURFACE, fg=F.TEXT,
                 font=F._font(9), justify="left", anchor="w").pack(anchor="w")

        # 一句关心的话：关于页不该只是版本号
        tk.Frame(body, bg=F.BORDER, height=1).pack(fill="x", pady=(16, 14))
        care = tk.Label(body, text=i18n.t("about.care"), bg=F.SURFACE,
                        fg="#334155", font=F._font(9), justify="left",
                        anchor="w", wraplength=560)
        care.pack(anchor="w")

        tk.Frame(body, bg=F.BORDER, height=1).pack(fill="x", pady=(16, 14))
        # 链接区：图标、标签、链接、版权左端全部对齐同一条竖线
        r = tk.Frame(body, bg=F.SURFACE)
        r.pack(anchor="w", fill="x")
        ic = F._line_icon("info", 16, F.MUTED)
        tk.Label(r, image=ic, bg=F.SURFACE, bd=0).pack(side="left", padx=(0, 10))
        tk.Label(r, text=i18n.t("about.repo"), bg=F.SURFACE, fg=F.MUTED,
                 font=F._font(8), anchor="w").pack(side="left")
        link = tk.Label(body, text="github.com/anranshiguang/health-reminder ↗",
                        bg=F.SURFACE, fg=F.ACCENT, cursor="hand2",
                        font=F._font(9, True))
        link.pack(anchor="w", pady=(6, 0), padx=(26, 0))
        link.bind("<Button-1>", lambda e: self._open_repo())
        tk.Label(body, text="MIT License · © 2026", bg=F.SURFACE, fg=F.MUTED,
                 font=F._font(8), anchor="w").pack(anchor="w", pady=(16, 0),
                                                   padx=(26, 0))

    def _open_repo(self):
        import webbrowser
        try:
            webbrowser.open("https://github.com/anranshiguang/health-reminder")
        except Exception:
            pass

    # ---------- 底部 ----------
    def _build_footer(self):
        bar = tk.Frame(self.win, bg=F.SURFACE)
        bar.pack(side="bottom", fill="x")
        tk.Frame(bar, bg=F.BORDER, height=1).pack(side="top", fill="x")
        foot = tk.Frame(bar, bg=F.SURFACE, padx=22, pady=12)
        foot.pack(fill="x")
        F.Button(foot, i18n.t("btn.reset"), self._reset).pack(side="left")
        F.Button(foot, i18n.t("btn.save"), self._save,
                 primary=True, width=104).pack(side="right")
        F.Button(foot, i18n.t("btn.cancel"), self.close).pack(
            side="right", padx=(0, 10))

    def _center(self):
        self.win.update_idletasks()
        w, h = self.win_w, self.win_h
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        # 屏幕实在太矮（1080p + 150%）时优先保证能看到，不硬撑出屏幕外
        h = min(h, max(560, sh - 80))
        self.win.geometry("%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2),
                                           max(0, (sh - h) // 2 - 10)))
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
                text = self.get_status()
                if text != self.status_text:
                    self.status_text = text
                    self._redraw_status()
            except Exception:
                pass
        try:
            self._status_job = self.win.after(1000, self._tick_status)
        except Exception:
            self._status_job = None

    # ---------- 动作 ----------
    def _reset(self):
        if not messagebox.askyesno(i18n.t("msg.title"), i18n.t("msg.reset_confirm"),
                                   parent=self.win):
            return
        d = config.DEFAULTS
        self.short_var.set(d["short_min"]); self.long_var.set(d["long_min"])
        self.short_en.set(d["short_enabled"]); self.long_en.set(d["long_enabled"])
        self.water_en.set(d["water_enabled"]); self.water_var.set(d["water_min"])
        self.custom_en.set(d["custom_enabled"]); self.custom_var.set(d["custom_min"])
        self.custom_title.set(d["custom_title"]); self.custom_body.set(d["custom_body"])
        self.custom_type_var.set(self._type_names[self._type_codes.index(d["custom_type"])])
        self.activity_var.set(d["activity_min"])
        self.toast_var.set(d["toast_seconds"]); self.sound_var.set(d["sound"])
        self.sound_choice.set(i18n.t("snd." + d["sound_choice"]))
        self.volume_var.set(d["volume_level"]); self.hover_var.set(d["hover_pause"])
        self.position_var.set(i18n.t("pos." + d["toast_position"]))
        self.start_var.set(d["active_start"]); self.end_var.set(d["active_end"])
        self.lunch_en.set(d["lunch_enabled"])
        self.lunch_s.set(d["lunch_start"]); self.lunch_e.set(d["lunch_end"])
        self.night_en.set(d["night_enabled"])
        self.night_s.set(d["night_start"]); self.night_e.set(d["night_end"])
        for k, v in self.day_vars.items():
            v.set(k in d["workdays"])
        self.idle_var.set(d["idle_minutes"])
        self.autostart_var.set(winapi.autostart_enabled())
        self.dnd_var.set(d["respect_dnd"])
        self.lang_var.set(self._lang_names[0])

    def _save(self):
        # 还有开着的输入框先提交：用户点了保存，刚敲的数字不能丢
        F.commit_all_editors()

        def num(var, lo, hi, key):
            try:
                v = int(var.get())
            except Exception:
                raise ValueError(i18n.t("msg.num", i18n.t("field." + key)))
            if not (lo <= v <= hi):
                raise ValueError(i18n.t("msg.range", i18n.t("field." + key), lo, hi))
            return v

        try:
            sound_choice = (self._sound_keys[self._sound_names.index(self.sound_choice.get())]
                            if self.sound_choice.get() in self._sound_names else "chime")
            pos = self._selected_pos()
            # 从原配置起手再覆盖界面上的字段：界面管不到的键（自定义位置
            # 的 toast_x / toast_y）才不会被这次保存抹掉
            cfg = dict(self.cfg_in)
            cfg.update({
                "short_min": num(self.short_var, 1, 180, "short"),
                "long_min": num(self.long_var, 2, 360, "long"),
                "short_enabled": bool(self.short_en.get()),
                "long_enabled": bool(self.long_en.get()),
                "water_enabled": bool(self.water_en.get()),
                "water_min": num(self.water_var, 15, 240, "water"),
                "custom_enabled": bool(self.custom_en.get()),
                "custom_min": num(self.custom_var, 1, 720, "custom"),
                "custom_title": self.custom_title.get().strip(),
                "custom_body": self.custom_body.get().strip(),
                "custom_type": self._selected_type(),
                "activity_min": num(self.activity_var, 1, 30, "toast"),
                "toast_seconds": num(self.toast_var, 3, 60, "toast"),
                "sound": bool(self.sound_var.get()),
                "sound_choice": sound_choice,
                "volume_level": int(self.volume_var.get()),
                "hover_pause": bool(self.hover_var.get()),
                "toast_position": pos,
                "workdays": sorted([d for d, v in self.day_vars.items() if v.get()]),
                "active_start": self.start_var.get().strip(),
                "active_end": self.end_var.get().strip(),
                "lunch_enabled": bool(self.lunch_en.get()),
                "lunch_start": self.lunch_s.get().strip(),
                "lunch_end": self.lunch_e.get().strip(),
                "night_enabled": bool(self.night_en.get()),
                "night_start": self.night_s.get().strip(),
                "night_end": self.night_e.get().strip(),
                "idle_minutes": num(self.idle_var, 1, 120, "idle"),
                "respect_dnd": bool(self.dnd_var.get()),
                "language": self._selected_lang(),
                "first_run_done": True,
            })
        except (ValueError, tk.TclError) as e:
            messagebox.showwarning(i18n.t("msg.title"), str(e), parent=self.win)
            return

        if not cfg["workdays"]:
            messagebox.showwarning(i18n.t("msg.title"), i18n.t("msg.no_workday"),
                                   parent=self.win)
            return
        for key, label in (("active_start", "field.active_start"),
                           ("active_end", "field.active_end"),
                           ("lunch_start", "field.lunch_start"),
                           ("lunch_end", "field.lunch_end"),
                           ("night_start", "field.lunch_start"),
                           ("night_end", "field.lunch_end")):
            if not config.is_hhmm(cfg[key]):
                messagebox.showwarning(i18n.t("msg.title"),
                                       i18n.t("msg.hhmm", i18n.t(label)), parent=self.win)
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
        if cfg.get("language") != self.cfg_in.get("language"):
            # 语言换了：直接按新语言重开一扇窗，比让用户自己关掉再打开省事
            self._reopen()
            return
        self._flash_saved()

    def _reopen(self):
        """关掉当前窗口，交给 App 用新语言重新开一个。"""
        cb, root = self.on_reopen, self.win.master
        self.close()
        if cb:
            try:
                root.after(80, cb)
            except Exception:
                pass

    def _flash_saved(self):
        """轻量级保存反馈：底部短暂显示绿色提示。"""
        lbl = tk.Label(self.win, text="✓ " + i18n.t("msg.saved"), bg="#DCFCE7",
                       fg="#166534", font=F._font(9), padx=12, pady=5)
        lbl.place(relx=1.0, rely=1.0, x=-22, y=-66, anchor="se")
        self.win.after(1800, lambda: lbl.destroy())

    def _selected_lang(self):
        name = self.lang_var.get()
        try:
            return self._lang_codes[self._lang_names.index(name)]
        except ValueError:
            return "auto"

    def _selected_pos(self):
        """下拉里显示的是翻译后的名字，这里换回内部代码。"""
        name = self.position_var.get()
        for code in ("topright", "bottomright", "custom"):
            if i18n.t("pos." + code) == name:
                return code
        return "topright"

    def _selected_type(self):
        name = self.custom_type_var.get()
        try:
            return self._type_codes[self._type_names.index(name)]
        except ValueError:
            return "normal"

    def close(self):
        if self._status_job:
            try:
                self.win.after_cancel(self._status_job)
            except Exception:
                pass
            self._status_job = None
        if self._hint_job:
            try:
                self.win.after_cancel(self._hint_job)
            except Exception:
                pass
            self._hint_job = None
        if self._preview is not None:
            try:
                self._preview.destroy()
            except Exception:
                pass
            self._preview = None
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
        self.on_close = on_close
        self.win = tk.Toplevel(root)
        self.win.title(i18n.t("about.title"))
        self.win.configure(bg=F.BG)
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        card = tk.Frame(self.win, bg=F.SURFACE)
        card.pack(fill="both", expand=True, padx=16, pady=16)
        inner = tk.Frame(card, bg=F.SURFACE, padx=30, pady=26)
        inner.pack(fill="both", expand=True)

        # 头部：大图标 + 竖分割线 + 名称/版本/介绍，层级向参考图靠齐
        head = tk.Frame(inner, bg=F.SURFACE)
        head.pack(anchor="w")
        badge = tk.Canvas(head, width=96, height=96, bg=F.SURFACE,
                          highlightthickness=0, bd=0)
        badge.pack(side="left", padx=(0, 24))
        try:
            from PIL import Image as _Image, ImageTk as _ITK
            from .icon import ico_path
            im = _Image.open(ico_path()).convert("RGBA").resize(
                (96, 96), _Image.LANCZOS)
            self._icon = _ITK.PhotoImage(im)
            badge.create_image(0, 0, anchor="nw", image=self._icon)
        except Exception:
            badge.create_rectangle(2, 2, 94, 94, fill=F.ACCENT, outline="")
            badge.create_text(48, 48, text="健", fill="#FFFFFF",
                              font=F._font(30, True))
        tk.Frame(head, bg=F.BORDER, width=1, height=92).pack(
            side="left", padx=(0, 24))
        texts = tk.Frame(head, bg=F.SURFACE)
        texts.pack(side="left", anchor="n")
        tk.Label(texts, text=i18n.t("about.name"), bg=F.SURFACE, fg=F.TEXT,
                 font=F._font(19, True)).pack(anchor="w", pady=(4, 0))
        tk.Label(texts, text=i18n.t("about.version", __version__), bg=F.SURFACE,
                 fg=F.MUTED, font=F._font(9)).pack(anchor="w", pady=(8, 0))
        tk.Label(texts, text=i18n.t("about.desc"), bg=F.SURFACE, fg=F.TEXT,
                 font=F._font(9), justify="left", anchor="w").pack(
                     anchor="w", pady=(18, 0))

        tk.Frame(inner, bg=F.BORDER, height=1).pack(fill="x", pady=(24, 16))
        r = tk.Frame(inner, bg=F.SURFACE)
        r.pack(anchor="w")
        ic = F._line_icon("info", 16, F.MUTED)
        tk.Label(r, image=ic, bg=F.SURFACE, bd=0).pack(side="left", padx=(0, 10))
        tk.Label(r, text=i18n.t("about.repo"), bg=F.SURFACE, fg=F.MUTED,
                 font=F._font(8)).pack(side="left")
        r2 = tk.Frame(inner, bg=F.SURFACE)
        r2.pack(anchor="w", pady=(4, 0), padx=(26, 0))
        link = tk.Label(r2, text="github.com/anranshiguang/health-reminder ↗",
                        bg=F.SURFACE, fg=F.ACCENT, cursor="hand2",
                        font=F._font(9, True))
        link.pack(anchor="w")
        link.bind("<Button-1>", lambda e: self._open_repo())
        r3 = tk.Frame(inner, bg=F.SURFACE)
        r3.pack(anchor="w", pady=(14, 0), padx=(26, 0))
        tk.Label(r3, text="MIT License · © 2026", bg=F.SURFACE, fg=F.MUTED,
                 font=F._font(8)).pack(side="left")

        bar = tk.Frame(self.win, bg=F.SURFACE)
        bar.pack(side="bottom", fill="x")
        tk.Frame(bar, bg=F.BORDER, height=1).pack(side="top", fill="x")
        foot = tk.Frame(bar, bg=F.SURFACE, padx=22, pady=12)
        foot.pack(fill="x")
        if on_quit:
            F.Button(foot, i18n.t("btn.quit"), on_quit,
                     icon="logout").pack(side="left")
        if on_open_config:
            F.Button(foot, i18n.t("btn.config_folder"), on_open_config,
                     icon="folder").pack(side="left", padx=(10, 0))
        F.Button(foot, i18n.t("btn.close"), self.close,
                 primary=True, width=104).pack(side="right")

        self.win.update_idletasks()
        w = max(620, self.win.winfo_reqwidth())
        h = self.win.winfo_reqheight()
        sw = self.win.winfo_screenwidth(); sh = self.win.winfo_screenheight()
        self.win.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, (sh - h) // 3))
        self.win.lift()
        self.win.focus_force()

    def _open_repo(self):
        import webbrowser
        try:
            webbrowser.open("https://github.com/anranshiguang/health-reminder")
        except Exception:
            pass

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


def open_window(root, cfg, on_save, get_status=None, on_close=None,
                on_open_config=None, on_reopen=None):
    return SettingsWindow(root, cfg, on_save, get_status, on_close,
                          on_open_config, on_reopen)


def open_about(root, on_close=None, on_open_config=None, on_quit=None):
    return AboutWindow(root, on_close, on_open_config, on_quit)
