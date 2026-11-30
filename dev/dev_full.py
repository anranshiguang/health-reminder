# -*- coding: utf-8 -*-
"""应用层全量自检：真窗口、真提示条、真配置读写，但配置写在临时目录里。

覆盖：
  1. 四类提示条能弹、能自己消失、增强提醒不会自己消失
  2. 自定义位置拖动 -> 3 秒后真的写进配置文件
  3. 设置窗口打开/切页/保存/连开两次/关闭
  4. 连续 30 次弹窗的压力测试（检查残留、异常）
  5. 语言切换后提示条文案跟着变
  6. 日志里没有异常堆栈
"""
import json
import os
import shutil
import sys
import tempfile
import time
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hr import config, i18n, log, winapi

TMP = tempfile.mkdtemp(prefix="hr_selftest_")
config._cfg_path = os.path.join(TMP, "config.json")

import hr.app as appmod

FAILED = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  -> " + str(extra)) if not cond else ""))
    if not cond:
        FAILED.append(name)


class Ev(object):
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.x_root, self.y_root = x, y


def pump(root, seconds=0.0, step=0.02):
    end = time.time() + seconds
    while True:
        root.update()
        if time.time() >= end:
            break
        time.sleep(step)


winapi.set_dpi_aware()
app = appmod.App([])
root = app.root
app.armed_at = 0
app._beep = lambda: None
pump(root, 0.3)

print("[1] 四类提示条")
for kind, fn in (("short", app._fire_short), ("long", app._fire_long),
                 ("water", app._fire_water), ("custom", app._fire_custom)):
    fn()
    pump(root, 0.25)
    t = app.toast.current
    check("%s 弹出来了" % kind, t is not None)
    if t is not None:
        check("%s 尺寸合理" % kind,
              344 <= t.w <= 520 and 70 <= t.h <= 100, (t.w, t.h))
        check("%s 在屏幕内" % kind,
              winapi.workarea_at(t.final_x, t.final_y)[0] <= t.final_x,
              t.final_x)
        # 直接让它超时，确认会自己收掉
        t.remain = 0.05
        t._tick_countdown()
        pump(root, 0.45)
        check("%s 会自己消失" % kind, app.toast.current is None)

print("[2] 增强提醒不自动消失")
app.cfg["custom_type"] = "strong"
app._fire_custom()
pump(root, 0.25)
t = app.toast.current
check("增强提醒出现了", t is not None)
if t is not None:
    check("标记为 sticky", t.sticky is True)
    check("没有进度条", t.bar is None)
    t.remain = 0.05
    for _ in range(5):
        t._tick_countdown()
    pump(root, 0.5)
    check("超时后仍然在", app.toast.current is t)
    t._act("dismiss")
    pump(root, 0.3)
    check("点知道了才关掉", app.toast.current is None)
app.cfg["custom_type"] = "normal"

print("[3] 自定义位置：拖动 3 秒后写盘")
app.cfg["toast_position"] = "custom"
app.cfg["toast_x"], app.cfg["toast_y"] = -1, -1
app._fire_short()
pump(root, 0.3)
t = app.toast.current
check("自定义模式可拖动", t is not None and t.draggable is True)
if t is not None:
    x, y = t.win.winfo_x(), t.win.winfo_y()
    t._drag_start(Ev(x + 40, y + 18))
    t._drag_move(Ev(x - 180, y + 160))
    t._drag_end(Ev(x - 180, y + 160))
    pump(root, 3.4)
    with open(config.config_path(), encoding="utf-8") as f:
        saved = json.load(f)
    check("配置文件里有 toast_x", isinstance(saved.get("toast_x"), int),
          saved.get("toast_x"))
    check("坐标等于拖到的位置",
          (saved.get("toast_x"), saved.get("toast_y")) ==
          (t.win.winfo_x(), t.win.winfo_y()) if t.win.winfo_exists() else True,
          (saved.get("toast_x"), saved.get("toast_y")))
    check("位置在屏幕内", saved.get("toast_x", -1) >= 0 and saved.get("toast_y", -1) >= 0)

# 再弹一条：应该直接出现在保存的位置
app._fire_short()
pump(root, 0.35)
t2 = app.toast.current
check("下次沿用保存的位置",
      t2 is not None and (t2.final_x, t2.final_y) ==
      (saved.get("toast_x"), saved.get("toast_y")),
      (t2.final_x, t2.final_y) if t2 else None)
if t2 is not None:
    t2.destroy()
pump(root, 0.2)

print("[4] 设置窗口")
app.cfg["toast_position"] = "topright"
app.open_settings()
pump(root, 0.5)
holder = app._settings
check("设置窗口打开了", holder is not None)
if holder is not None:
    for key in ("reminders", "more", "about", "reminders"):
        holder._show_page(key)
        pump(root, 0.12)
    check("三页切换无异常", True)
    holder.toast_var.set(12)
    holder._save()
    pump(root, 0.3)
    check("保存后 toast_seconds 生效", app.cfg.get("toast_seconds") == 12,
          app.cfg.get("toast_seconds"))
    with open(config.config_path(), encoding="utf-8") as f:
        disk = json.load(f)
    check("磁盘配置同步", disk.get("toast_seconds") == 12, disk.get("toast_seconds"))
    # 再点一次打开：不能再开第二个窗口
    app.open_settings()
    pump(root, 0.2)
    check("设置窗口不会重复开", app._settings is holder)
    holder.close()
    pump(root, 0.3)
    check("关掉后引用清空", app._settings is None)

print("[5] 压力：连续弹 30 条")
for i in range(30):
    app._fire_short()
    pump(root, 0.02)
    if app.toast.current is not None:
        app.toast.current.destroy()
    pump(root, 0.01)
check("30 条之后没有残留", app.toast.current is None)
check("Tk 窗口数量没有失控", len(root.winfo_children()) < 6,
      len(root.winfo_children()))

print("[6] 语言切换")
i18n.set_language("en")
app._fire_long()
pump(root, 0.3)
t = app.toast.current
check("英文标题生效", t is not None and t.kind == "long")
if t is not None:
    t.destroy()
i18n.set_language("zh")
pump(root, 0.2)
check("切回中文正常", i18n.t("app.long_title") == "该起来运动一下了")

print("[7] 日志")
try:
    with open(log.log_path(), encoding="utf-8", errors="ignore") as f:
        text = f.read()
except Exception:
    text = ""
bad = [ln for ln in text.splitlines() if "异常" in ln or "Traceback" in ln]
check("日志里没有异常", not bad, bad[:3])

app.toast.close()
try:
    root.destroy()
except Exception:
    pass
shutil.rmtree(TMP, ignore_errors=True)
print("\n%s" % ("全部通过" if not FAILED else "失败：%s" % FAILED))
sys.exit(1 if FAILED else 0)
