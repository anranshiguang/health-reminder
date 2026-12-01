# -*- coding: utf-8 -*-
"""核心：计时状态机 + 托盘 + 弹窗调度。

计时只用一个累加器 counter（单位秒），到 10/20/30 分钟自然触发，
不存在「两个计时器各走各的、最后连弹两次」的问题。

界面文字一律走 i18n，方便中英文切换。
"""
import datetime
import os
import queue
import sys
import threading
import time
import winsound

import pystray
import tkinter as tk

from . import config, i18n, log, menu, settings_ui, tray, winapi
from .icon import GREEN, GRAY, make_image
from .toast import ToastManager

FOCUS_MINUTES = 60
STARTUP_DELAY = 30      # 开机自启时延迟开始计时，避免和开机项抢资源
SNOOZE_MINUTES = 5
MIN_GAP = 60            # 两次提醒至少间隔 60 秒（防抖）
TITLE_REFRESH = 5       # 托盘 tooltip 每 5 秒刷一次，刷太快悬停时会闪
LOCK_CHECK = 3          # 锁屏检测每 3 秒一次就够了，不必每秒开一次输入桌面
DND_CHECK = 5           # 系统勿扰检测同样降频
MB_ICONASTERISK = 0x00000040


class App(object):
    def __init__(self, argv=None):
        self.argv = argv if argv is not None else sys.argv[1:]
        self.cfg = config.load()
        i18n.set_language(self.cfg.get("language", "auto"))
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title(i18n.t("about.name"))
        self._apply_tk_scaling()
        self.cmds = queue.Queue()
        self.toast = ToastManager(self.root, lambda: self.cfg, self._toast_moved)

        self.counter = 0.0      # 累计久坐秒数
        self.k = 0              # 已跨过的短间隔格子数
        self.water_counter = 0.0  # 距上次喝水提醒的秒数（和久坐独立）
        self.custom_counter = 0.0  # 自定义提醒的独立计时
        self.paused = False
        self.focus_until = 0.0
        self.snooze_at = 0.0
        self.snooze_kind = "short"   # 稍后到点时按原等级弹对应提醒
        self.pending_long = False
        self.last_fire = 0.0
        self.reason = "reason.normal"
        self.counting = True
        self._last_tick = time.time()
        self._last_title = 0.0
        self._last_tip = ""
        self._locked = False
        self._dnd = False
        self._last_lock_check = 0.0
        self._last_dnd_check = 0.0
        self._settings = None
        self._about = None
        self._tray_menu = None
        self._menu_closed_at = 0.0

        delay = STARTUP_DELAY if "--startup" in self.argv else 0
        self.armed_at = time.time() + delay

        self.icon = None
        self._icon_green = make_image(64, GREEN)
        self._icon_gray = make_image(64, GRAY)

    def _apply_tk_scaling(self):
        """让 tkinter 控件（设置窗口）跟着系统缩放一起放大，否则高分屏上字很小。"""
        try:
            dpi = winapi.dpi_scale() * 96.0
            self.root.tk.call("tk", "scaling", max(1.0, dpi / 72.0))
        except Exception:
            pass

    # ---------------- 生命周期 ----------------
    def run(self):
        self._start_tray()
        self.root.after(120, self._pump)
        self.root.after(700, self._tick)
        if self.armed_at > time.time():
            self._info("info.startup_title", "info.startup_sub")
        elif not self.cfg.get("first_run_done"):
            self._info("info.firstrun_title", "info.firstrun_sub")
            self.cfg["first_run_done"] = True
            config.save(self.cfg)
        self.root.mainloop()
        os._exit(0)   # 双保险：确保退出后不残留进程

    def _start_tray(self):
        # menu 传 None：右键由 tray.TrayIcon 拦下来交给我们自己画，
        # 传了原生菜单的话它会自己去弹 TrackPopupMenuEx。
        self.icon = tray.make_icon("HealthReminder", self._icon_green,
                                   self._tooltip(), None, self._on_tray_click)
        threading.Thread(target=self.icon.run, daemon=True).start()

    def _on_tray_click(self):
        """托盘线程里回调：只许塞队列，不能碰界面。"""
        self.cmds.put(self.open_menu)

    def open_menu(self):
        """弹出（或收起）托盘菜单。必须在主线程跑。"""
        if self._tray_menu is not None:
            self._close_menu()
            return
        # 鼠标点托盘时，菜单会先因失焦而关掉，紧接着才收到这次点击；
        # 不加这道判断就会「刚关掉又弹出来」。
        if time.time() - self._menu_closed_at < 0.25:
            return
        try:
            self._tray_menu = menu.TrayMenu(self.root, self._menu_items())
            self._tray_menu.win.bind("<Destroy>",
                                     lambda e: self._clear_menu(), add="+")
        except Exception as e:
            log.write("菜单打开失败 %r\n%s" % (e, _tb()))
            self._tray_menu = None

    def _close_menu(self):
        m = self._tray_menu
        self._tray_menu = None
        if m is not None:
            try:
                m.close()
            except Exception:
                pass

    def _clear_menu(self):
        self._tray_menu = None
        self._menu_closed_at = time.time()

    def _menu_items(self):
        """自绘菜单的内容。6 元组：(类型, 文字, 回调, 是否勾选, 是否可点, 图标)。

        菜单只留日常操作：测试 / 暂停 / 专注 / 设置 / 退出。
        开机自启、配置文件夹、关于都收进设置窗口 —— 右键菜单越短越好用。
        """
        return [
            ("status", self._menu_status()),
            ("sep",),
            ("item", i18n.t("menu.test"), self.test_reminder, False, True, "play"),
            ("item", i18n.t("menu.resume") if self.paused else i18n.t("menu.pause"),
             self.toggle_pause, False, True, "pause"),
            ("item", self._focus_label(), self.toggle_focus, False, True, "cup"),
            ("sep",),
            ("item", i18n.t("menu.settings"), self.open_settings, False, True, "gear"),
            ("sep",),
            ("item", i18n.t("menu.quit"), self.quit_app, False, True, "quit"),
        ]

    def _menu(self):
        M = pystray.MenuItem
        S = pystray.Menu.SEPARATOR
        # 菜单文字都用 lambda 取，切换语言后调 update_menu() 就能整体刷新
        return pystray.Menu(
            # 第一行是「只读状态」：某些美化工具 / Win11 折叠区里 tooltip 不显示，
            # 右键菜单里照样能看到倒计时，不至于「完全不知道还剩多久」
            M(lambda i: self._tooltip(), None, enabled=False),
            S,
            M(lambda i: i18n.t("menu.test"), self._act(self.test_reminder), default=True),
            S,
            M(lambda i: i18n.t("menu.resume") if self.paused else i18n.t("menu.pause"),
              self._act(self.toggle_pause)),
            M(lambda i: self._focus_label(), self._act(self.toggle_focus)),
            S,
            M(lambda i: i18n.t("menu.settings"), self._act(self.open_settings)),
            S,
            M(lambda i: i18n.t("menu.quit"), self._act(self.quit_app)),
        )

    def _act(self, fn):
        """托盘回调在 pystray 的线程里跑，不能直接碰 tkinter，塞队列给它。"""
        def _h(icon=None, item=None):
            self.cmds.put(fn)
        return _h

    def _pump(self):
        try:
            while True:
                fn = self.cmds.get_nowait()
                try:
                    fn()
                except Exception as e:
                    log.write("命令执行失败 %r\n%s" % (e, _tb()))
        except queue.Empty:
            pass
        self.root.after(120, self._pump)

    def _tick(self):
        try:
            self._step()
        except Exception as e:
            log.write("tick 异常 %r\n%s" % (e, _tb()))
        self.root.after(1000, self._tick)

    # ---------------- 计时 ----------------
    def _step(self):
        now = time.time()
        dt = now - self._last_tick
        self._last_tick = now
        if dt < 0:
            dt = 0.0
        if dt > 30:      # 说明刚休眠/待机回来，直接重来，别一睁眼弹一堆
            self._reset_cycle()
            dt = 0.0

        self.counting, self.reason = self._judge(now)

        if now >= self.armed_at and self.counting:
            self.counter += dt
            self.water_counter += dt
            self.custom_counter += dt
            self._check_due(now)
            self._check_water(now)
            self._check_custom(now)

        if self.pending_long and not self._suppressed():
            if now - self.last_fire >= MIN_GAP:
                self.pending_long = False
                self._fire_long()
                self._reset_cycle()

        if self.snooze_at and now >= self.snooze_at and not self._suppressed():
            self.snooze_at = 0.0
            self._fire_snooze_due()
            self._reset_cycle()

        self._refresh_title(now)

    def _judge(self, now):
        """返回 (是否累计久坐时间, 原因 key)。"""
        cfg = self.cfg
        if self.paused:
            return False, "reason.paused"
        if now < self.armed_at:
            return False, "reason.starting"

        # 锁屏检测比较贵，降频到几秒一次
        if now - self._last_lock_check >= LOCK_CHECK:
            self._last_lock_check = now
            try:
                self._locked = winapi.is_locked()
            except Exception:
                self._locked = False
        if self._locked:
            self._reset_cycle()
            return False, "reason.locked"

        lt = time.localtime(now)
        if not self._in_work_time(lt):
            self._reset_cycle()
            return False, "reason.offhours"

        if cfg["lunch_enabled"] and self._in_range(
                lt.tm_hour * 60 + lt.tm_min,
                config.to_minutes(cfg["lunch_start"]),
                config.to_minutes(cfg["lunch_end"])):
            self._reset_cycle()
            return False, "reason.lunch"

        if cfg.get("night_enabled") and self._in_range(
                lt.tm_hour * 60 + lt.tm_min,
                config.to_minutes(cfg["night_start"]),
                config.to_minutes(cfg["night_end"])):
            self._reset_cycle()
            return False, "reason.lunch"

        try:
            if winapi.idle_seconds() >= cfg["idle_minutes"] * 60:
                self._reset_cycle()
                return False, "reason.away"
        except Exception:
            pass

        if cfg.get("respect_dnd"):
            if now - self._last_dnd_check >= DND_CHECK:
                self._last_dnd_check = now
                try:
                    self._dnd = winapi.system_dnd()
                except Exception:
                    self._dnd = False
            if self._dnd:
                return False, "reason.dnd"

        if self.focus_until > now:
            return True, "reason.focus"
        return True, "reason.normal"

    def _in_work_time(self, lt):
        cfg = self.cfg
        if (lt.tm_wday + 1) not in cfg["workdays"]:
            return False
        cur = lt.tm_hour * 60 + lt.tm_min
        s = config.to_minutes(cfg["active_start"])
        e = config.to_minutes(cfg["active_end"])
        return self._in_range(cur, s, e)

    @staticmethod
    def _in_range(cur, s, e):
        if s <= e:
            return s <= cur < e
        return cur >= s or cur < e     # 跨零点时段

    def _suppressed(self):
        """只在专注 / 系统勿扰时压下弹窗；全屏、游戏照弹。"""
        if self.focus_until > time.time():
            return True
        return bool(self.cfg.get("respect_dnd") and self._dnd)

    def _reset_cycle(self):
        self.counter = 0.0
        self.k = 0

    def _check_water(self, now):
        """喝水单独计时，不走久坐的 k 网格 —— 免得长提醒一重置就永远弹不出来。"""
        if not self.cfg.get("water_enabled", True):
            return
        sec = max(60, int(self.cfg.get("water_min", 60)) * 60)
        if self.water_counter < sec:
            return
        if now - self.last_fire < MIN_GAP:   # 别和刚弹过的久坐提醒撞一起
            return
        self.water_counter = 0.0
        self._fire_water()

    def _fire_water(self):
        self.last_fire = time.time()
        self._beep()
        extra = min(60, self.cfg["toast_seconds"] + 2)
        self.toast.show(i18n.t("app.water_title"), i18n.t("app.water_sub"),
                        "water", extra, self._on_snooze)

    def _check_custom(self, now):
        """自定义提醒：和久坐、喝水都独立，间隔用户自己定。"""
        if not self.cfg.get("custom_enabled", False):
            return
        sec = max(60, int(self.cfg.get("custom_min", 45)) * 60)
        if self.custom_counter < sec:
            return
        if now - self.last_fire < MIN_GAP:
            return
        self.custom_counter = 0.0
        self._fire_custom()

    def _fire_custom(self):
        self.last_fire = time.time()
        self._beep()
        title = (self.cfg.get("custom_title") or "").strip() or \
            i18n.t("app.custom_title")
        sub = (self.cfg.get("custom_body") or "").strip() or \
            i18n.t("app.custom_sub")
        strong = self.cfg.get("custom_type", "normal") == "strong"
        # 普通提醒 10 秒后自己消失；增强提醒要用户点一下才关
        self.toast.show(title, sub, "custom", 10, None, sticky=strong)

    def _check_due(self, now):
        short_sec = max(60, self.cfg["short_min"] * 60)
        long_sec = max(short_sec, self.cfg["long_min"] * 60)
        k = int(self.counter // short_sec)
        if k <= self.k:
            return
        due_long = any((i * short_sec) % long_sec == 0 for i in range(self.k + 1, k + 1))

        if self._suppressed():
            self.k = k
            if due_long:
                self.pending_long = True
            return
        # 有挂起的长提醒时，短提醒让位：先让长提醒出来，避免「一结束专注
        # 先蹦个短提醒、一分钟后又蹦个长提醒」这种连着打扰两次
        if self.pending_long:
            self.k = k
            return
        # 防抖：间隔不够就先不动 k，下一轮 tick 再判定，
        # 不能直接吞掉这次（否则会少一次提醒）
        if now - self.last_fire < MIN_GAP:
            return

        self.k = k
        if due_long:
            # 运动提醒关了就跳过这一轮，不弹休息提醒顶替
            if self.cfg.get("long_enabled", True):
                self._fire_long()
                self._reset_cycle()
        else:
            # 休息提醒关了就跳过这一轮
            if self.cfg.get("short_enabled", True):
                self._fire_short()

    # ---------------- 弹窗 ----------------
    def _fire_short(self):
        self.last_fire = time.time()
        self._beep()
        self.toast.show(i18n.t("app.short_title"), i18n.t("app.short_sub"), "short",
                        self.cfg["toast_seconds"], self._on_snooze)

    def _fire_long(self):
        self.last_fire = time.time()
        self._beep()
        act = max(1, int(self.cfg.get("activity_min", 1)))
        sub = i18n.t("app.long_sub_min", act) if act != 1 else i18n.t("app.long_sub")
        self.toast.show(i18n.t("app.long_title"), sub,
                        "long", self.cfg["toast_seconds"], self._on_snooze)

    def _info(self, title_key, sub_key):
        """用同一个弹窗给一条短提示（4 秒，不带按钮）。"""
        self.toast.show(i18n.t(title_key), i18n.t(sub_key), "short", 4, None)

    def _fire_snooze_due(self):
        """稍后 5 分钟到了：按原来那一级弹一条简短提醒。"""
        self._beep()
        kind = self.snooze_kind
        if kind == "water":
            title, sub = i18n.t("app.water_title"), i18n.t("app.water_sub")
        elif kind == "long":
            title, sub = i18n.t("app.long_title"), i18n.t("app.long_sub")
        else:
            title, sub = i18n.t("app.short_title"), i18n.t("app.snooze_sub")
        self.toast.show(title, sub, kind, 5, None)

    def _on_snooze(self, kind="short"):
        self.snooze_kind = kind
        self.snooze_at = time.time() + SNOOZE_MINUTES * 60

    def _beep(self):
        if not self.cfg.get("sound"):
            return
        vol = max(0, min(3, int(self.cfg.get("volume_level", 2))))
        if vol == 0:                    # 音量 0 = 静音
            return
        choice = self.cfg.get("sound_choice", "chime")
        try:
            if choice == "bell":
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            elif choice == "soft":
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            elif choice == "tick":
                winsound.Beep(880, 60)
            else:                       # chime：两声轻提示，档位越高越密
                winsound.MessageBeep(MB_ICONASTERISK)
                if vol >= 2:
                    self.root.after(120, lambda: self._safe_beep(1175, 70))
                if vol >= 3:
                    self.root.after(240, lambda: self._safe_beep(1568, 70))
        except Exception:
            pass

    def _safe_beep(self, freq, ms):
        try:
            winsound.Beep(freq, ms)
        except Exception:
            pass

    # ---------------- 托盘菜单动作 ----------------
    def test_reminder(self):
        self.pending_long = False
        self._fire_long()

    def toggle_pause(self):
        self.paused = not self.paused
        if not self.paused:
            self._last_tick = time.time()
        if self.paused:
            self._info("info.paused_title", "info.paused_sub")
        else:
            self._info("info.resumed_title", "info.resumed_sub")
        self._refresh_tray()

    def toggle_focus(self):
        if self.focus_until > time.time():
            self.focus_until = 0.0
            self._info("info.focus_end_title", "info.focus_end_sub")
            # 刚才攒下的久坐时间要补一次提醒，别让「专注结束后提醒一次」落空
            if self.counter >= max(60, self.cfg["short_min"] * 60):
                self._fire_short()
                self._reset_cycle()
        else:
            self.focus_until = time.time() + FOCUS_MINUTES * 60
            self._info("info.focus_start_title", "info.focus_start_sub")
        self._refresh_tray()

    def toggle_autostart(self):
        on = not winapi.autostart_enabled()
        ok = winapi.set_autostart(on)
        if not ok:
            self._info("info.autostart_fail_title", "info.autostart_fail_sub")
        elif on:
            self._info("info.autostart_on_title", "info.autostart_on_sub")
        else:
            self._info("info.autostart_off_title", "info.autostart_off_sub")
        self._refresh_tray()

    def open_settings(self):
        if self._settings is not None:
            try:
                self._settings.win.deiconify()
                self._settings.win.lift()
                self._settings.win.focus_force()
                return
            except Exception:
                self._settings = None
        self._settings = settings_ui.open_window(
            self.root, self.cfg, self._apply_cfg, self.status_text,
            on_close=self._on_settings_closed, on_open_config=self.reveal_config,
            on_reopen=self.open_settings)

    def _toast_moved(self, x, y, w=0, h=0):
        """提示条被拖到新位置：夹回屏幕后写进配置，下次还出现在这儿。"""
        try:
            x, y = winapi.clamp_to_screen(int(x), int(y), int(w), int(h))
        except Exception:
            pass
        self.cfg["toast_x"] = int(x)
        self.cfg["toast_y"] = int(y)
        try:
            config.save(self.cfg)
        except Exception:
            pass

    def _on_settings_closed(self):
        self._settings = None

    def _apply_cfg(self, cfg):
        if not config.save(cfg):
            log.write("配置保存失败：%s" % config.config_path())
            self._info("info.save_fail_title", "info.save_fail_sub")
            return
        self.cfg = cfg
        lang_changed = i18n.set_language(cfg.get("language", "auto"))
        self._reset_cycle()
        self.water_counter = 0.0      # 改了间隔就从现在重新算
        self.custom_counter = 0.0
        self._last_tick = time.time()
        self._refresh_tray()
        if lang_changed:
            self._info("info.lang_title", "info.lang_sub")

    def reveal_config(self):
        p = config.config_path()
        if not os.path.exists(p):
            config.save(self.cfg)
        winapi.reveal(p)

    def open_about(self):
        if self._about is not None:
            try:
                self._about.win.deiconify()
                self._about.win.lift()
                self._about.win.focus_force()
                return
            except Exception:
                self._about = None
        self._about = settings_ui.open_about(self.root, self._on_about_closed,
                                            self.reveal_config, self.quit_app)

    def _on_about_closed(self):
        self._about = None

    def quit_app(self):
        self._close_menu()
        try:
            self.toast.close()
        except Exception:
            pass
        try:
            self.icon.stop()
        except Exception:
            pass
        self.root.quit()

    # ---------------- 托盘文字 ----------------
    def _focus_label(self):
        left = self.focus_until - time.time()
        if left > 0:
            return i18n.t("menu.focus_left", max(1, int(left // 60) + 1))
        return i18n.t("menu.focus")

    def _next_remain(self):
        short_sec = max(60, self.cfg["short_min"] * 60)
        return max(0.0, (self.k + 1) * short_sec - self.counter)

    def _next_active(self, now):
        """返回 (还要等多少分钟, 下次生效的时间戳)，0 表示现在就在时段内。

        星期只用 workdays 判断，不考虑法定节假日 —— 所以周日看到的
        「还有十几个小时」是对的：下一次确实是周一早上。
        """
        lt = time.localtime(now)
        cfg = self.cfg
        s = config.to_minutes(cfg["active_start"])
        e = config.to_minutes(cfg["active_end"])
        cur = lt.tm_hour * 60 + lt.tm_min
        for add in range(0, 8):
            day = (lt.tm_wday + add) % 7 + 1
            if day not in cfg["workdays"]:
                continue
            if add == 0:
                if self._in_range(cur, s, e):
                    return 0, now
                if s > cur:
                    mins = s - cur
                    return mins, now + mins * 60
                continue
            mins = (1440 - cur) + (add - 1) * 1440 + s
            return mins, now + mins * 60
        return 0, now

    def _when_label(self, ts, now=None):
        """把时间戳说成人话：今天 09:00 / 明天 09:00 / 周一 09:00。"""
        target = time.localtime(ts)
        today = time.localtime(now if now is not None else time.time())
        days = (datetime.date(target.tm_year, target.tm_mon, target.tm_mday) -
                datetime.date(today.tm_year, today.tm_mon, today.tm_mday)).days
        hhmm = "%02d:%02d" % (target.tm_hour, target.tm_min)
        if days <= 0:
            return i18n.t("tip.today_at", hhmm)
        if days == 1:
            return i18n.t("tip.tomorrow_at", hhmm)
        return i18n.t("tip.weekday_at", i18n.t("day.%d" % (target.tm_wday + 1)), hhmm)

    def _idle_hint(self):
        """不计时的时候，尽量说「还有多久」，而不是只报状态。"""
        if self.reason == "reason.offhours":
            mins, ts = self._next_active(time.time())
            if mins > 0:
                when = self._when_label(ts)
                if mins >= 60:
                    return i18n.t("tip.until_active", mins // 60, when)
                return i18n.t("tip.until_active_min", mins, when)
            return i18n.t("reason.offhours")
        if self.reason == "reason.lunch":
            return i18n.t("tip.lunch_until", self.cfg["lunch_end"])
        return i18n.t(self.reason)

    def _menu_status(self):
        """托盘菜单顶部那行状态：短、只说有用的，别把卡片撑宽。

        以前这行和悬停提示共用一句话，「健康提醒 · 距下次提醒 9 小时（明天
        08:00）」挂上去，菜单最宽的一项就从「专注 1 小时」变成这行字，卡片
        从 205px 被顶到 323px，又宽又空。现在：

          * 不带「健康提醒 ·」前缀 —— 菜单本来就在这个程序里，名字是废话；
          * 超过 1 小时只说时间点（明天 08:00 / 周一 08:00），分钟级才说
            「25 分钟后」，计时中说「还剩 12 分」；
          * 秒数只留给悬停提示：菜单是打开那一刻的快照，本来也不会跳秒。
        """
        if self.paused:
            return i18n.t("mstat.paused")
        if self.focus_until > time.time():
            # 还剩几分钟由下面那行「结束专注（剩 X 分）」交代，这里不重复
            return i18n.t("mstat.focus")
        if time.time() < self.armed_at:
            return i18n.t("mstat.soon")
        if not self.counting:
            if self.reason == "reason.offhours":
                mins, ts = self._next_active(time.time())
                if mins >= 60:
                    return self._when_label(ts)
                if mins > 0:
                    return i18n.t("mstat.in_min", mins)
            return self._idle_hint()
        return i18n.t("mstat.left", max(1, int(self._next_remain()) // 60))

    def _tooltip(self):
        if self.paused:
            return i18n.t("tip.paused")
        if self.focus_until > time.time():
            return i18n.t("tip.focus",
                          max(1, int((self.focus_until - time.time()) // 60) + 1))
        if time.time() < self.armed_at:
            return i18n.t("tip.soon")
        if not self.counting:
            return i18n.t("tip.reason", self._idle_hint())
        r = int(self._next_remain())
        return i18n.t("tip.next", r // 60, r % 60)

    def status_text(self):
        if self.paused:
            return i18n.t("status.paused")
        if self.focus_until > time.time():
            return i18n.t("status.focus",
                          max(1, int((self.focus_until - time.time()) // 60) + 1))
        if not self.counting:
            return i18n.t("status.idle", self._idle_hint())
        r = int(self._next_remain())
        return i18n.t("status.normal", i18n.t(self.reason), r // 60, r % 60)

    def _refresh_title(self, now):
        if now - self._last_title < TITLE_REFRESH:
            return
        self._last_title = now
        self._set_title()

    def _set_title(self):
        """只在文字真的变了才写 title。

        原因：pystray 每次赋 title 都会向系统发一次 NIM_MODIFY，
        而这个动作会让正在显示的 tooltip 消失。倒计时每秒都在变，
        如果每次都推，用户鼠标刚移上去就被刷掉了 —— 看起来就像「没有提示」。
        """
        if self.icon is None:
            return
        txt = self._tooltip()
        if txt == self._last_tip:
            return
        self._last_tip = txt
        try:
            self.icon.title = txt
        except Exception:
            pass

    def _refresh_tray(self):
        if self.icon is None:
            return
        try:
            self.icon.icon = self._icon_gray if (self.paused or self._suppressed()) else self._icon_green
            self._set_title()
            self.icon.update_menu()
        except Exception:
            pass


def _tb():
    import traceback
    return traceback.format_exc()
