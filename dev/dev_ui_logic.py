# -*- coding: utf-8 -*-
"""设置窗口的交互自检：

  1. 三页都能放得下，不需要滚动（内容高度 <= 可用高度）
  2. 关掉某个提醒 -> 对应数字框立刻变灰，其它不受影响
  3. 导航切换 -> 页面切换、选中态跟着走
  4. 保存 -> 收集到的配置和控件里的值一致
  5. 状态胶囊 -> 文字变长时跟着变宽，不会把字截掉
  6. 时间框 -> 可以直接键盘输入，非法输入不写回

只检查逻辑与尺寸，不模拟真实鼠标。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk

from hr import config, i18n, settings_ui
from hr import fluent as F

i18n.set_language("zh")

root = tk.Tk()
root.withdraw()

saved = {}
holder = settings_ui.open_window(root, config.load(), lambda c: saved.update(c),
                                 lambda: "状态：正常计时 · 距下次提醒 6 分 12 秒")
win = holder.win
win.update_idletasks()
win.update()

bad = []


def ok(name, cond, got=""):
    print(("  OK   " if cond else "  FAIL ") + name +
          (("  -> " + str(got)) if not cond else ""))
    if not cond:
        bad.append(name)


# ---------- 1. 三页不滚动 ----------
avail = holder.content.winfo_height()
for key in ("reminders", "more", "about"):
    holder._show_page(key)
    win.update_idletasks()
    win.update()
    page = holder.pages[key]
    need = page.winfo_reqheight()
    ok("页面 %s 放得下（%d <= %d）" % (key, need, avail), need <= avail, need)

# ---------- 2. 开关联动 ----------
holder._show_page("reminders")
holder.short_en.set(False)
win.update_idletasks()
ok("关休息 -> 休息数字框禁用",
   holder.short_num.cget("state") == "disabled", holder.short_num.cget("state"))
ok("关休息 -> 运动数字框仍可用",
   holder.long_num.cget("state") == "normal", holder.long_num.cget("state"))
holder.long_en.set(False)
win.update_idletasks()
ok("关运动 -> 活动时长禁用",
   holder.activity_num.cget("state") == "disabled",
   holder.activity_num.cget("state"))
holder.short_en.set(True)
holder.long_en.set(True)
win.update_idletasks()
ok("重新打开 -> 恢复可用",
   holder.short_num.cget("state") == "normal", holder.short_num.cget("state"))

# ---------- 3. 导航选中态 ----------
holder._show_page("more")
win.update_idletasks()
ok("切到更多设置 -> 该项选中",
   holder.nav_items["more"]._active is True)
ok("切到更多设置 -> 其它项取消选中",
   holder.nav_items["reminders"]._active is False)
ok("只剩三个导航项", len(holder.nav_items) == 3, sorted(holder.nav_items))
ok("页面只显示一个", sum(1 for p in holder.pages.values()
                          if p.winfo_ismapped()) == 1)

# ---------- 4. 保存 ----------
holder.short_var.set(12)
holder.long_var.set(36)
holder.water_var.set(45)
holder.short_en.set(True)
holder.long_en.set(True)
holder.water_en.set(True)
holder.custom_en.set(True)
holder.custom_var.set(50)
holder.custom_title.set("该做眼保健操了")
holder.custom_body.set("闭眼休息 20 秒")
holder.idle_var.set(5)
holder.toast_var.set(9)
holder._save()
win.update_idletasks()
ok("保存写回 short_min", saved.get("short_min") == 12, saved.get("short_min"))
ok("保存写回 long_min", saved.get("long_min") == 36, saved.get("long_min"))
ok("保存写回 water_min", saved.get("water_min") == 45, saved.get("water_min"))
ok("保存写回 toast_seconds", saved.get("toast_seconds") == 9,
   saved.get("toast_seconds"))
ok("保存写回 workdays", saved.get("workdays") == [1, 2, 3, 4, 5],
   saved.get("workdays"))
ok("保存写回自定义提醒", (saved.get("custom_enabled") is True
                          and saved.get("custom_min") == 50
                          and saved.get("custom_title") == "该做眼保健操了"
                          and saved.get("custom_type") == "normal"),
   (saved.get("custom_enabled"), saved.get("custom_min"),
    saved.get("custom_title"), saved.get("custom_type")))

# ---------- 5. 状态胶囊宽度 ----------
w1 = int(holder.status_canvas.cget("width"))
holder.status_text = "状态：专注中，剩 59 分"
holder._redraw_status()
win.update_idletasks()
w2 = int(holder.status_canvas.cget("width"))
ok("状态文字变短 -> 胶囊变窄", w2 <= w1, (w1, w2))
holder.status_text = "状态：正常计时 · 距下次提醒 199 分 59 秒，这是一个很长的状态文本"
holder._redraw_status()
win.update_idletasks()
w3 = int(holder.status_canvas.cget("width"))
ok("状态文字变长 -> 胶囊变宽", w3 >= w2 and w3 <= 660, (w2, w3))

# ---------- 6. 时间框可键盘输入 ----------
ok("解析 9:30", F.TimeField._parse_text("9:30") == (9, 30))
ok("解析 930", F.TimeField._parse_text("930") == (9, 30))
ok("解析 2130", F.TimeField._parse_text("2130") == (21, 30))
ok("解析空值 -> 不改", F.TimeField._parse_text("") is None)
ok("拒绝 99:99", F.TimeField._parse_text("99:99") is None)
ok("拒绝 12:75", F.TimeField._parse_text("12:75") is None)


def _find(cls, w, out=None):
    out = [] if out is None else out
    for ch in w.winfo_children():
        if isinstance(ch, cls):
            out.append(ch)
        _find(cls, ch, out)
    return out


fields = _find(F.TimeField, holder.pages["more"])
ok("更多设置页有 6 个时间框", len(fields) == 6, len(fields))
tf = fields[0]
tf._begin_edit("h")
win.update_idletasks()
ok("点击进入编辑态", tf._entry is not None)
if tf._entry is not None:
    tf._entry.delete(0, "end")
    tf._entry.insert(0, "2130")
    tf._commit()
    win.update_idletasks()
    ok("输入 2130 -> 21:30", tf.var.get() == "21:30", tf.var.get())
    ok("确认后编辑框销毁", tf._entry is None)
tf._begin_edit("h")
if tf._entry is not None:
    tf._entry.delete(0, "end")
    tf._entry.insert(0, "99:99")
    tf._commit()
    win.update_idletasks()
    ok("非法输入保持原值", tf.var.get() == "21:30", tf.var.get())

win.destroy()
print("\n%s" % ("全部通过" if not bad else "失败: " + ", ".join(bad)))
sys.exit(1 if bad else 0)
