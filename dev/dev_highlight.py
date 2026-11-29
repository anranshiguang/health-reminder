# -*- coding: utf-8 -*-
"""验证「点击控件 -> 该行标签放大变绿，3 秒后复原」跨卡片一致。"""
import sys
import tkinter as tk

sys.path.insert(0, ".")
from hr import i18n, settings_ui as s

i18n.set_language("zh")
s._prep_font()
root = tk.Tk()
root.withdraw()

# 两张卡片，模拟不同分组
cards = []
for title in ("提醒节奏", "生效时间"):
    holder = s._card(root, title)
    cards.append(holder)

c0, c1 = cards
rows0 = [c0.row("每隔"), c0.row("喝水提醒", tk.BooleanVar(value=True))]
rows1 = [c1.row("生效时段"), c1.row("空闲超过")]
for c in cards:
    c.hint("说明文字")

ok = 0


def check(name, cond, extra=""):
    global ok
    print("  %-4s %s %s" % ("OK" if cond else "FAIL", name, extra))
    if cond:
        ok += 1


# 每张卡片都高亮自己的第一行
for c in cards:
    first = sorted(c.row_labels)[0]
    c.highlight(first)
    lbl, font, fg = c.row_labels[first]
    check("高亮后变绿", lbl.cget("fg") == "#16A34A", lbl.cget("fg"))
    check("高亮后放大", "11" in str(lbl.cget("font")), lbl.cget("font"))

# 同一张卡片切换到第二行，第一行必须复原
first = sorted(c0.row_labels)[0]
second = sorted(c0.row_labels)[1]
lbl0, font0, fg0 = c0.row_labels[first]
lbl1 = c0.row_labels[second][0]
c0.highlight(second)
check("切换后旧行复原", lbl0.cget("fg") == fg0, lbl0.cget("fg"))
check("切换后新行变绿", lbl1.cget("fg") == "#16A34A", lbl1.cget("fg"))

# 3 秒超时（直接调回调，不等真实时间）
c0._unhighlight()
check("超时后复原", lbl1.cget("fg") != "#16A34A", lbl1.cget("fg"))

print("\n%d 项通过" % ok)
if ok != 7:
    raise SystemExit(1)
