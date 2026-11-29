# -*- coding: utf-8 -*-
"""核心：计时状态机 + 托盘 + 弹窗调度。

计时只用一个累加器 counter（单位秒），到 10/20/30 分钟自然触发，
不存在「两个计时器各走各的、最后连弹两次」的问题。
"""
import os
import queue
import random
import sys
import threading
import time
import winsound

import pystray
import tkinter as tk

from . import config, log, settings_ui, winapi
from .icon import GREEN, GRAY, make_image
from .toast import ToastManager

SHORT_TITLE = "动一下～"
SHORT_SUB = "换换姿势 · 喝口水 · 看看远处"
SNOOZE_SUB = "5 分钟到了，真的起来动一下吧"
LONG_TITLE = "该起来运动一下了"
LONG_ACTIONS = ["肩颈拉伸 30 秒", "站起来接杯水", "靠墙站 1 分钟", "手腕放松转一转",
                "远眺窗外 20 秒", "起来走两步", "扩胸伸展 10 次", "转转腰放松一下"]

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
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("健康提醒")
        self._apply_tk_scaling()
        self.cmds = queue.Queue()
        self.toast = ToastManager(self.root, lambda: self.cfg)

        self.counter = 0.0      # 累计久坐秒数
        self.k = 0              # 已跨过的短间隔格子数
        self.paused = False
        self.focus_until = 0.0
        self.snooze_at = 0.0
        self.pending_long = False
        self.last_fire = 0.0
        self.reason = "正常计时"
        self.counting = True
        self._last_tick = time.time()
        self._last_title = 0.0
        self._locked = False
        self._dnd = False
        self._last_lock_check = 0.0
        self._last_dnd_check = 0.0
        self._settings = None
        self._about = None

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
            self._info("已随开机启动", "30 秒后开始计时")
        elif not self.cfg.get("first_run_done"):
            self._info("已经开始计时啦", "图标在右下角托盘，右键有菜单")
            self.cfg["first_run_done"] = True
            config.save(self.cfg)
        self.root.mainloop()
        os._exit(0)   # 双保险：确保退出后不残留进程

    def _start_tray(self):
        self.icon = pystray.Icon("HealthReminder", self._icon_green,
                                 self._tooltip(), menu=self._menu())
        threading.Thread(target=self.icon.run, daemon=True).start()

    def _menu(self):
        M = pystray.MenuItem
        S = pystray.Menu.SEPARATOR
        return pystray.Menu(
            M("立即测试提醒", self._act(self.test_reminder), default=True),
            S,
            M(lambda i: "恢复提醒" if self.paused else "暂停提醒", self._act(self.toggle_pause)),
            M(lambda i: self._focus_label(), self._act(self.toggle_focus)),
            S,
            M("开机自启", self._act(self.toggle_autostart),
              checked=lambda i: winapi.autostart_enabled()),
            M("设置…", self._act(self.open_settings)),
            M("打开配置文件位置", self._act(self.reveal_config)),
            S,
            M("关于", self._act(self.open_about)),
            M("退出", self._act(self.quit_app)),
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
            self._check_due(now)

        if self.pending_long and not self._suppressed():
            if now - self.last_fire >= MIN_GAP:
                self.pending_long = False
                self._fire_long()
                self._reset_cycle()

        if self.snooze_at and now >= self.snooze_at and not self._suppressed():
            self.snooze_at = 0.0
            self._info(SHORT_TITLE, SNOOZE_SUB)
            self._beep()
            self._reset_cycle()

        self._refresh_title(now)

    def _judge(self, now):
        """返回 (是否累计久坐时间, 原因文案)。"""
        cfg = self.cfg
        if self.paused:
            return False, "已暂停"
        if now < self.armed_at:
            return False, "刚启动，稍后开始"

        # 锁屏检测比较贵，降频到几秒一次
        if now - self._last_lock_check >= LOCK_CHECK:
            self._last_lock_check = now
            try:
                self._locked = winapi.is_locked()
            except Exception:
                self._locked = False
        if self._locked:
            self._reset_cycle()
            return False, "锁屏中"

        lt = time.localtime(now)
        if not self._in_work_time(lt):
            self._reset_cycle()
            return False, "非生效时段"

        if cfg["lunch_enabled"] and self._in_range(
                lt.tm_hour * 60 + lt.tm_min,
                config.to_minutes(cfg["lunch_start"]),
                config.to_minutes(cfg["lunch_end"])):
            self._reset_cycle()
            return False, "午休免打扰"

        try:
            if winapi.idle_seconds() >= cfg["idle_minutes"] * 60:
                self._reset_cycle()
                return False, "离开座位"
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
                return False, "系统勿扰中"

        if self.focus_until > now:
            return True, "专注中"
        return True, "正常计时"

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
            self._fire_long()
            self._reset_cycle()
        else:
            self._fire_short()

    # ---------------- 弹窗 ----------------
    def _fire_short(self):
        self.last_fire = time.time()
        self._beep()
        self.toast.show(SHORT_TITLE, SHORT_SUB, "short",
                        self.cfg["toast_seconds"], self._on_snooze)

    def _fire_long(self):
        self.last_fire = time.time()
        self._beep()
        self.toast.show(LONG_TITLE, "%s · 起来活动 1 分钟" % random.choice(LONG_ACTIONS),
                        "long", self.cfg["toast_seconds"], self._on_snooze)

    def _info(self, title, sub):
        self.toast.show(title, sub, "short", 4, None)

    def _on_snooze(self):
        self.snooze_at = time.time() + SNOOZE_MINUTES * 60

    def _beep(self):
        if not self.cfg.get("sound"):
            return
        try:
            # MB_ICONASTERISK 比默认的 MB_OK 更轻，不刺耳
            winsound.MessageBeep(MB_ICONASTERISK)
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
        self._info("已暂停提醒" if self.paused else "已恢复提醒",
                   "托盘右键可以随时恢复" if self.paused else "继续帮你盯着坐姿")
        self._refresh_tray()

    def toggle_focus(self):
        if self.focus_until > time.time():
            self.focus_until = 0.0
            self._info("专注结束", "恢复正常提醒")
            # 刚才攒下的久坐时间要补一次提醒，别让「专注结束后提醒一次」落空
            if self.counter >= max(60, self.cfg["short_min"] * 60):
                self._fire_short()
                self._reset_cycle()
        else:
            self.focus_until = time.time() + FOCUS_MINUTES * 60
            self._info("专注 1 小时", "这 1 小时不打扰你，结束后提醒一次")
        self._refresh_tray()

    def toggle_autostart(self):
        on = not winapi.autostart_enabled()
        ok = winapi.set_autostart(on)
        if not ok:
            self._info("设置失败", "写注册表被拒绝了")
        else:
            self._info("开机自启已开启" if on else "开机自启已关闭",
                       "下次开机生效（延迟 30 秒启动）" if on else "重启后不再自动运行")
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
            on_close=self._on_settings_closed)

    def _on_settings_closed(self):
        self._settings = None

    def _apply_cfg(self, cfg):
        self.cfg = cfg
        if not config.save(cfg):
            log.write("配置保存失败：%s" % config.config_path())
            self._info("配置没保存上", "文件夹可能是只读的")
            return
        self._reset_cycle()
        self._last_tick = time.time()
        self._refresh_tray()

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
            return "结束专注（剩 %d 分）" % max(1, int(left // 60) + 1)
        return "专注 1 小时（不打扰）"

    def _next_remain(self):
        short_sec = max(60, self.cfg["short_min"] * 60)
        return max(0.0, (self.k + 1) * short_sec - self.counter)

    def _tooltip(self):
        if self.paused:
            return "健康提醒 · 已暂停"
        if self.focus_until > time.time():
            return "健康提醒 · 专注中，剩 %d 分" % max(1, int((self.focus_until - time.time()) // 60) + 1)
        if time.time() < self.armed_at:
            return "健康提醒 · 稍后开始计时"
        if not self.counting:
            return "健康提醒 · %s" % self.reason
        r = int(self._next_remain())
        return "距下次提醒 %d 分 %d 秒" % (r // 60, r % 60)

    def status_text(self):
        if self.paused:
            return "状态：已暂停提醒（托盘菜单里可以恢复）"
        if self.focus_until > time.time():
            return "状态：专注中，剩 %d 分" % max(1, int((self.focus_until - time.time()) // 60) + 1)
        if not self.counting:
            return "状态：%s，暂不计时" % self.reason
        r = int(self._next_remain())
        return "状态：%s · 距下次提醒 %d 分 %d 秒" % (self.reason, r // 60, r % 60)

    def _refresh_title(self, now):
        if now - self._last_title < TITLE_REFRESH:
            return
        self._last_title = now
        self._set_title()

    def _set_title(self):
        if self.icon is None:
            return
        try:
            self.icon.title = self._tooltip()
        except Exception:
            pass

    def _refresh_tray(self):
        if self.icon is None:
            return
        try:
            self.icon.icon = self._icon_gray if (self.paused or self._suppressed()) else self._icon_green
            self.icon.title = self._tooltip()
            self.icon.update_menu()
        except Exception:
            pass


def _tb():
    import traceback
    return traceback.format_exc()
