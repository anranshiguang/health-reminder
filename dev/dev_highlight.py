# -*- coding: utf-8 -*-
"""验证「提醒开关关掉 -> 对应数字选择器禁用，打开 -> 恢复」联动。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from hr import config, i18n, settings_ui as s

i18n.set_language("zh")
s._prep_font()
root = tk.Tk()
root.withdraw()
cfg = config.sanitize({})
holder = s.SettingsWindow(root, cfg, lambda c: None, lambda: "状态")

ok = 0


def check(name, cond, extra=""):
    global ok
    print("  %-4s %s %s" % ("OK" if cond else "FAIL", name, extra))
    if cond:
        ok += 1


def state(w):
    return str(w.cget("state"))


# 三个开关默认开，对应数字框可用
check("默认休息框可用", state(holder.short_num) == "normal", state(holder.short_num))
check("默认运动框可用", state(holder.long_num) == "normal", state(holder.long_num))
check("默认喝水框可用", state(holder.water_num) == "normal", state(holder.water_num))

# 关掉休息 -> 休息框禁用，其余不受影响
holder.short_en.set(False)
check("关休息->休息框禁用", state(holder.short_num) == "disabled", state(holder.short_num))
check("关休息->运动框仍可用", state(holder.long_num) == "normal", state(holder.long_num))

# 关掉运动 -> 运动和活动时长都禁用
holder.long_en.set(False)
check("关运动->运动框禁用", state(holder.long_num) == "disabled", state(holder.long_num))
check("关运动->活动时长禁用", state(holder.activity_num) == "disabled",
      state(holder.activity_num))

# 重新打开恢复
holder.short_en.set(True)
check("开休息->休息框恢复", state(holder.short_num) == "normal", state(holder.short_num))

print("\n%d 项通过" % ok)
if ok != 8:
    raise SystemExit(1)
