# -*- coding: utf-8 -*-
"""设置 / 关于窗口（有界面的部分就这两个，平时不占屏幕）。"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from . import __version__, config

DAY_NAMES = [(1, "一"), (2, "二"), (3, "三"), (4, "四"), (5, "五"), (6, "六"), (7, "日")]
WIN_W = 470
HINT = "#8A94A3"


def _prep_font():
    try:
        tkfont.nametofont("TkDefaultFont").configure(family="Microsoft YaHei UI", size=9)
        tkfont.nametofont("TkTextFont").configure(family="Microsoft YaHei UI", size=9)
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


class SettingsWindow(object):
    def __init__(self, root, cfg, on_save, get_status=None, on_close=None):
        _prep_font()
        self.on_save = on_save
        self.on_close = on_close
        self.get_status = get_status
        self._status_job = None

        self.win = tk.Toplevel(root)
        self.win.title("健康提醒 · 设置")
        self.win.resizable(False, False)
        self.win.configure(bg="#F7F8FA")
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        body = ttk.Frame(self.win, padding=(16, 12, 16, 12))
        body.pack(fill="both", expand=True)

        self.status_var = tk.StringVar(value="—")
        ttk.Label(body, textvariable=self.status_var, foreground="#5B6675").pack(anchor="w")
        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=(8, 10))

        # ---- 提醒节奏 ----
        g1 = ttk.LabelFrame(body, text=" 提醒节奏 ", padding=(12, 8, 12, 10))
        g1.pack(fill="x", pady=(0, 8))
        self.short_var = tk.IntVar(value=cfg["short_min"])
        self.long_var = tk.IntVar(value=cfg["long_min"])
        self._row(g1, "每", ("spin", self.short_var, 1, 180), "分钟提醒「动一下」")
        self._row(g1, "每", ("spin", self.long_var, 2, 360), "分钟提醒起来活动")
        ttk.Label(g1, text="长间隔请填短间隔的整数倍（如 10 / 30）", foreground=HINT).pack(
            anchor="w", pady=(4, 0))

        # ---- 提示窗 ----
        g2 = ttk.LabelFrame(body, text=" 提示窗 ", padding=(12, 8, 12, 10))
        g2.pack(fill="x", pady=(0, 8))
        self.toast_var = tk.IntVar(value=cfg["toast_seconds"])
        self._row(g2, "停留", ("spin", self.toast_var, 3, 60), "秒后自动消失")
        ttk.Label(g2, text="鼠标移到提示窗上倒计时会暂停，方便点「稍后」",
                  foreground=HINT).pack(anchor="w", pady=(2, 6))
        self.sound_var = tk.BooleanVar(value=cfg["sound"])
        ttk.Checkbutton(g2, text="提醒时播放轻微提示音", variable=self.sound_var).pack(anchor="w")

        # ---- 生效时间 ----
        g3 = ttk.LabelFrame(body, text=" 生效时间 ", padding=(12, 8, 12, 10))
        g3.pack(fill="x", pady=(0, 8))
        self.start_var = tk.StringVar(value=cfg["active_start"])
        self.end_var = tk.StringVar(value=cfg["active_end"])
        self._row(g3, "生效时段", ("entry", self.start_var), "至", ("entry", self.end_var))
        self.lunch_var = tk.BooleanVar(value=cfg["lunch_enabled"])
        self.lunch_s_var = tk.StringVar(value=cfg["lunch_start"])
        self.lunch_e_var = tk.StringVar(value=cfg["lunch_end"])
        self._row(g3, ("check", "午休免打扰", self.lunch_var),
                  ("entry", self.lunch_s_var), "至", ("entry", self.lunch_e_var))

        self._row(g3, "工作日")
        days = ttk.Frame(g3)
        days.pack(anchor="w", padx=(14, 0))
        self.day_vars = {}
        for d, name in DAY_NAMES:
            v = tk.BooleanVar(value=d in cfg["workdays"])
            self.day_vars[d] = v
            ttk.Checkbutton(days, text=name, variable=v).pack(side="left", padx=(0, 8))
        ttk.Label(g3, text="时段写成 09:00–18:00；填 22:00–06:00 表示跨夜",
                  foreground=HINT).pack(anchor="w", pady=(4, 0))

        # ---- 久坐判定 ----
        g4 = ttk.LabelFrame(body, text=" 久坐判定 ", padding=(12, 8, 12, 10))
        g4.pack(fill="x", pady=(0, 8))
        self.idle_var = tk.IntVar(value=cfg["idle_minutes"])
        self._row(g4, "空闲超过", ("spin", self.idle_var, 1, 120), "分钟不计入久坐时间")
        ttk.Label(g4, text="离开座位、锁屏、休眠时都不计时，回来重新累计",
                  foreground=HINT).pack(anchor="w", pady=(4, 0))

        # ---- 系统集成 ----
        g5 = ttk.LabelFrame(body, text=" 系统集成 ", padding=(12, 8, 12, 10))
        g5.pack(fill="x", pady=(0, 10))
        self.dnd_var = tk.BooleanVar(value=cfg.get("respect_dnd", False))
        ttk.Checkbutton(g5, text="系统开启「勿扰 / 专注助手」时不弹提醒",
                        variable=self.dnd_var).pack(anchor="w")
        ttk.Label(g5, text="Win10 1803 及以上、Win11 都支持；默认关闭（全屏也照弹）",
                  foreground=HINT).pack(anchor="w", pady=(4, 0))

        bar = ttk.Frame(body)
        bar.pack(fill="x")
        ttk.Button(bar, text="恢复默认", command=self._reset).pack(side="left")
        ttk.Button(bar, text="保存", command=self._save).pack(side="right")
        ttk.Button(bar, text="取消", command=self.close).pack(side="right", padx=(0, 8))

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

    def _save(self):
        def num(var, lo, hi, name):
            try:
                v = int(var.get())
            except Exception:
                raise ValueError("「%s」请填数字" % name)
            if not (lo <= v <= hi):
                raise ValueError("「%s」需在 %d ~ %d 之间" % (name, lo, hi))
            return v

        try:
            cfg = {
                "short_min": num(self.short_var, 1, 180, "短提醒间隔"),
                "long_min": num(self.long_var, 2, 360, "长提醒间隔"),
                "toast_seconds": num(self.toast_var, 3, 60, "弹窗停留"),
                "sound": bool(self.sound_var.get()),
                "workdays": sorted([d for d, v in self.day_vars.items() if v.get()]),
                "active_start": self.start_var.get().strip(),
                "active_end": self.end_var.get().strip(),
                "lunch_enabled": bool(self.lunch_var.get()),
                "lunch_start": self.lunch_s_var.get().strip(),
                "lunch_end": self.lunch_e_var.get().strip(),
                "idle_minutes": num(self.idle_var, 1, 120, "空闲判定"),
                "respect_dnd": bool(self.dnd_var.get()),
                "first_run_done": True,
            }
        except (ValueError, tk.TclError) as e:
            messagebox.showwarning("填得不太对", str(e), parent=self.win)
            return

        if not cfg["workdays"]:
            messagebox.showwarning("填得不太对", "至少要选一个工作日", parent=self.win)
            return
        for key, label in (("active_start", "生效开始"), ("active_end", "生效结束"),
                           ("lunch_start", "午休开始"), ("lunch_end", "午休结束")):
            if not config.is_hhmm(cfg[key]):
                messagebox.showwarning("填得不太对", "「%s」请用 09:00 这种格式" % label,
                                       parent=self.win)
                return
        if config.to_minutes(cfg["active_start"]) == config.to_minutes(cfg["active_end"]):
            messagebox.showwarning("填得不太对", "生效开始和结束不能是同一时刻",
                                   parent=self.win)
            return
        if cfg["long_min"] % cfg["short_min"] != 0:
            messagebox.showwarning("填得不太对",
                                   "长提醒间隔要是短提醒间隔的整数倍\n比如短 10 分钟 / 长 30 分钟",
                                   parent=self.win)
            return

        cfg = config.sanitize(cfg)
        try:
            self.on_save(cfg)
        except Exception:
            pass
        self.close()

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
        self.win.title("关于 健康提醒")
        self.win.resizable(False, False)
        self.win.configure(bg="#F7F8FA")
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        _set_icon(self.win)

        body = ttk.Frame(self.win, padding=(20, 16, 20, 14))
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="健康提醒", font=("Microsoft YaHei UI", 14, "bold")).pack(anchor="w")
        ttk.Label(body, text="版本 %s" % __version__, foreground="#5B6675").pack(
            anchor="w", pady=(2, 10))
        ttk.Label(body, foreground="#3C4655", justify="left",
                  text=("一个安静的久坐提醒小工具。\n"
                        "无账号、不联网、不收集任何数据。\n"
                        "配置和日志只存在本机。")).pack(anchor="w")

        ttk.Separator(body, orient="horizontal").pack(fill="x", pady=12)

        ttk.Label(body, text="开源地址", foreground=HINT).pack(anchor="w")
        link = ttk.Label(body, text="github.com/anranshiguang/health-reminder",
                         foreground="#1B6FE0", cursor="hand2")
        link.pack(anchor="w", pady=(1, 2))
        link.bind("<Button-1>", lambda e: self._open_repo())
        ttk.Label(body, text="MIT License · © 2026", foreground=HINT).pack(anchor="w", pady=(6, 0))

        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(14, 0))
        if on_open_config:
            ttk.Button(bar, text="配置文件夹", command=on_open_config).pack(side="left")
        if on_quit:
            ttk.Button(bar, text="退出程序", command=on_quit).pack(side="left", padx=(8, 0))
        ttk.Button(bar, text="关闭", command=self.close).pack(side="right")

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
