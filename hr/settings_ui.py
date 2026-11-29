# -*- coding: utf-8 -*-
"""设置 / 关于窗口（有界面的部分就这两个，平时不占屏幕）。"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from . import __version__, config, i18n

WIN_W = 470
HINT = "#8A94A3"
LANG_CODES = ("auto", "zh", "en")


def _prep_font():
    try:
        fam = i18n.font()
        tkfont.nametofont("TkDefaultFont").configure(family=fam, size=9)
        tkfont.nametofont("TkTextFont").configure(family=fam, size=9)
    except Exception:
        pass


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


class SettingsWindow(object):
    def __init__(self, root, cfg, on_save, get_status=None, on_close=None):
        _prep_font()
        self.on_save = on_save
        self.on_close = on_close
        self.get_status = get_status
        self._status_job = None

        self.win = tk.Toplevel(root)
        self.win.title(i18n.t("set.title"))
        self.win.resizable(False, False)
        self.win.configure(bg="#F7F8FA")
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        body = ttk.Frame(self.win, padding=(18, 10, 18, 10))
        body.pack(fill="both", expand=True)

        self.status_var = tk.StringVar(value=i18n.t("set.status_dash"))
        ttk.Label(body, textvariable=self.status_var, foreground="#5B6675").pack(anchor="w")
        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=(8, 10))

        # ---- 提醒节奏 ----
        g1 = ttk.LabelFrame(body, text=i18n.t("group.rhythm"), padding=(12, 6, 12, 10))
        g1.pack(fill="x", pady=(0, 6))
        self.short_var = tk.IntVar(value=cfg["short_min"])
        self.long_var = tk.IntVar(value=cfg["long_min"])
        self._row(g1, i18n.t("set.every"), ("spin", self.short_var, 1, 180),
                  i18n.t("set.min_short"))
        self._row(g1, i18n.t("set.every"), ("spin", self.long_var, 2, 360),
                  i18n.t("set.min_long"))
        ttk.Label(g1, text=i18n.t("set.rhythm_hint"), foreground=HINT).pack(
            anchor="w", pady=(4, 0))

        # ---- 提示窗 ----
        g2 = ttk.LabelFrame(body, text=i18n.t("group.toast"), padding=(12, 6, 12, 10))
        g2.pack(fill="x", pady=(0, 6))
        self.toast_var = tk.IntVar(value=cfg["toast_seconds"])
        self._row(g2, i18n.t("set.stay"), ("spin", self.toast_var, 3, 60),
                  i18n.t("set.seconds_auto"))
        ttk.Label(g2, text=i18n.t("set.toast_hint"), foreground=HINT).pack(
            anchor="w", pady=(2, 6))
        self.sound_var = tk.BooleanVar(value=cfg["sound"])
        ttk.Checkbutton(g2, text=i18n.t("set.sound"), variable=self.sound_var).pack(anchor="w")

        # ---- 生效时间 ----
        g3 = ttk.LabelFrame(body, text=i18n.t("group.hours"), padding=(12, 6, 12, 10))
        g3.pack(fill="x", pady=(0, 6))
        self.start_var = tk.StringVar(value=cfg["active_start"])
        self.end_var = tk.StringVar(value=cfg["active_end"])
        self._row(g3, i18n.t("set.active_range"), ("entry", self.start_var),
                  i18n.t("set.to"), ("entry", self.end_var))
        self.lunch_var = tk.BooleanVar(value=cfg["lunch_enabled"])
        self.lunch_s_var = tk.StringVar(value=cfg["lunch_start"])
        self.lunch_e_var = tk.StringVar(value=cfg["lunch_end"])
        self._row(g3, ("check", i18n.t("set.lunch"), self.lunch_var),
                  ("entry", self.lunch_s_var), i18n.t("set.to"), ("entry", self.lunch_e_var))

        row = self._row(g3, i18n.t("set.workdays"))
        days = ttk.Frame(row)
        days.pack(side="left", padx=(4, 0))
        self.day_vars = {}
        for d, name in _day_names():
            v = tk.BooleanVar(value=d in cfg["workdays"])
            self.day_vars[d] = v
            ttk.Checkbutton(days, text=name, variable=v).pack(side="left", padx=(0, 8))
        ttk.Label(g3, text=i18n.t("set.hours_hint"), foreground=HINT).pack(
            anchor="w", pady=(4, 0))

        # ---- 久坐判定 ----
        g4 = ttk.LabelFrame(body, text=i18n.t("group.sitting"), padding=(12, 6, 12, 10))
        g4.pack(fill="x", pady=(0, 6))
        self.idle_var = tk.IntVar(value=cfg["idle_minutes"])
        self._row(g4, i18n.t("set.idle"), ("spin", self.idle_var, 1, 120),
                  i18n.t("set.idle_min"))
        ttk.Label(g4, text=i18n.t("set.idle_hint"), foreground=HINT).pack(
            anchor="w", pady=(4, 0))

        # ---- 系统集成 ----
        g5 = ttk.LabelFrame(body, text=i18n.t("group.system"), padding=(12, 6, 12, 10))
        g5.pack(fill="x", pady=(0, 10))
        self.dnd_var = tk.BooleanVar(value=cfg.get("respect_dnd", False))
        ttk.Checkbutton(g5, text=i18n.t("set.dnd"),
                        variable=self.dnd_var).pack(anchor="w")
        ttk.Label(g5, text=i18n.t("set.dnd_hint"), foreground=HINT).pack(
            anchor="w", pady=(4, 0))

        self._lang_codes = list(LANG_CODES)
        self._lang_names = [i18n.t("lang." + c) for c in self._lang_codes]
        cur = cfg.get("language", "auto")
        self.lang_var = tk.StringVar(
            value=self._lang_names[self._lang_codes.index(cur)]
            if cur in self._lang_codes else self._lang_names[0])
        self._row(g5, i18n.t("set.lang_label"),
                  ("combo", self.lang_var, self._lang_names))

        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(2, 0))
        ttk.Button(bar, text=i18n.t("btn.reset"), command=self._reset).pack(side="left")
        ttk.Button(bar, text=i18n.t("btn.save"), command=self._save).pack(side="right")
        ttk.Button(bar, text=i18n.t("btn.cancel"), command=self.close).pack(
            side="right", padx=(0, 8))

        self._center()
        self._tick_status()

    # ---------- 布局小工具 ----------
    @staticmethod
    def _row(parent, *specs):
        """一行控件。spec 为字符串=普通标签，元组=控件（必须在行容器里创建，
        否则 pack 会摆回原父级，出现标签和输入框错位）。"""
        f = ttk.Frame(parent)
        f.pack(anchor="w", pady=2)
        for s in specs:
            if isinstance(s, str):
                ttk.Label(f, text=s).pack(side="left", padx=(0, 4))
                continue
            kind = s[0]
            if kind == "spin":
                ttk.Spinbox(f, from_=s[2], to=s[3], textvariable=s[1],
                            width=5, justify="center").pack(side="left", padx=(0, 4))
            elif kind == "entry":
                ttk.Entry(f, textvariable=s[1], width=6, justify="center").pack(
                    side="left", padx=(0, 4))
            elif kind == "check":
                ttk.Checkbutton(f, text=s[1], variable=s[2]).pack(side="left", padx=(0, 4))
            elif kind == "combo":
                ttk.Combobox(f, textvariable=s[1], values=s[2], state="readonly",
                             width=14).pack(side="left", padx=(0, 4))
        return f

    def _center(self):
        self.win.update_idletasks()
        w = max(WIN_W, self.win.winfo_reqwidth())
        h = self.win.winfo_reqheight()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry("%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 3)))
        self.win.lift()
        self.win.attributes("-topmost", True)
        self.win.after(400, lambda: self._safe_topmost_off())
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
        self.on_close = on_close
        self.win = tk.Toplevel(root)
        self.win.title(i18n.t("about.title"))
        self.win.resizable(False, False)
        self.win.configure(bg="#F7F8FA")
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        body = ttk.Frame(self.win, padding=(20, 16, 20, 14))
        body.pack(fill="both", expand=True)

        ttk.Label(body, text=i18n.t("about.name"),
                  font=(i18n.font(), 14, "bold")).pack(anchor="w")
        ttk.Label(body, text=i18n.t("about.version", __version__),
                  foreground="#5B6675").pack(anchor="w", pady=(2, 10))
        ttk.Label(body, foreground="#3C4655", justify="left",
                  text=i18n.t("about.desc")).pack(anchor="w")

        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=12)

        ttk.Label(body, text=i18n.t("about.repo"), foreground=HINT).pack(anchor="w")
        link = ttk.Label(body, text="github.com/anranshiguang/health-reminder",
                         foreground="#1B6FE0", cursor="hand2")
        link.pack(anchor="w", pady=(1, 2))
        link.bind("<Button-1>", lambda e: self._open_repo())
        ttk.Label(body, text="MIT License · © 2026", foreground=HINT).pack(anchor="w", pady=(6, 0))

        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(14, 0))
        if on_open_config:
            ttk.Button(bar, text=i18n.t("btn.config_folder"),
                       command=on_open_config).pack(side="left")
        if on_quit:
            ttk.Button(bar, text=i18n.t("btn.quit"),
                       command=on_quit).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text=i18n.t("btn.close"), command=self.close).pack(side="right")

        self._center()

    def _open_repo(self):
        import webbrowser
        try:
            webbrowser.open("https://github.com/anranshiguang/health-reminder")
        except Exception:
            pass

    def _center(self):
        self.win.update_idletasks()
        w = max(360, self.win.winfo_reqwidth())
        h = self.win.winfo_reqheight()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry("%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 3)))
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
