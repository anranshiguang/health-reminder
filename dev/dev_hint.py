# -*- coding: utf-8 -*-
"""回归：提醒没开时去点下面的输入框，应该闪上面的开关 + 弹一句提示。"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk

from hr import config, i18n, settings_ui, winapi
from hr import fluent as F

winapi.set_dpi_aware()
i18n.set_language("zh")

tmp = tempfile.mkdtemp()
config._cfg_path = os.path.join(tmp, "config.json")
cfg = config.load()
cfg["custom_enabled"] = False
cfg["short_enabled"] = False

root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, cfg, lambda c: None, lambda: "状态")
win = holder.win
win.attributes("-topmost", True)


def pump(s=0.25):
    end = time.time() + s
    while time.time() < end:
        root.update()
        time.sleep(0.01)


pump(0.6)
ok = True


def check(name, cond, extra=""):
    global ok
    print(("PASS  " if cond else "FAIL  ") + name + ("  " + str(extra) if extra else ""))
    if not cond:
        ok = False


def click(w, x=6, y=None):
    y = w.winfo_height() // 2 if y is None else y
    w.event_generate("<Button-1>", x=x, y=y, when="now")
    pump(0.25)


tg = holder._toggles["custom"][1]
check("自定义提醒默认是关的", bool(holder.custom_en.get()) is False)

# 1) 点标题输入框（真实入口是它里面的 Entry）
click(holder.custom_title_field._entry)
check("点标题框后开关开始闪", bool(tg._flashing), tg._flashing)
lbl = holder._hint_labels.get(str(holder._toggles["custom"][2]))
check("弹出了提示小字", lbl is not None and lbl.winfo_ismapped(),
      lbl.winfo_ismapped() if lbl else None)
check("提示文字正确", lbl is not None and lbl.cget("text") == i18n.t("set.enable_hint"),
      lbl.cget("text") if lbl else None)

pump(1.2)
check("闪完自动停下", not tg._flashing, tg._flashing)

# 2) 点间隔数字框
click(holder.custom_num)
check("点间隔框也会闪", bool(tg._flashing), tg._flashing)
pump(1.2)

# 3) 点提醒类型下拉（禁用时不该真的弹出来）
click(holder.custom_type_pick, x=holder.custom_type_pick.w, y=16)
check("禁用的下拉不会弹出", holder.custom_type_pick._popup is None)
check("点下拉也会闪", bool(tg._flashing), tg._flashing)
pump(1.2)

# 4) 打开开关后，提示应该收起，且输入框可以正常点
holder.custom_en.set(True)
pump(0.3)
check("开关打开后提示自动收起", lbl is None or not lbl.winfo_ismapped())
click(holder.custom_title_field._entry)
check("打开后点输入框不再闪", not tg._flashing, tg._flashing)
check("打开后输入框能拿到焦点",
      win.focus_get() is holder.custom_title_field._entry, win.focus_get())

# 5) 别的卡片同样逻辑
short_tg = holder._toggles["short"][1]
check("休息提醒默认关", bool(holder.short_en.get()) is False)
click(holder.short_num)
check("点休息提醒间隔也会闪", bool(short_tg._flashing), short_tg._flashing)
pump(1.2)

# 6) 被禁用的数字框上滚轮：值不动，但要闪一下提示
pump(1.4)
before = holder.short_num._value()
holder.short_num._wheel(type("E", (), {"delta": 120, "state": 0})())
pump(0.05)
check("禁用时滚轮不改值", holder.short_num._value() == before,
      (before, holder.short_num._value()))
check("禁用时滚轮也会闪提示", bool(short_tg._flashing), short_tg._flashing)
pump(1.2)

# 7) 提示 2.8 秒后自己消失
pump(3.2)
check("提示到点自动消失",
      all(not l.winfo_ismapped() for l in holder._hint_labels.values()))

holder.close()
pump(0.3)
root.destroy()
print("\n" + ("全部通过" if ok else "有失败项"))
sys.exit(0 if ok else 1)
