# -*- coding: utf-8 -*-
"""滚轮回归测试：数字框和箭头区滚轮是否真的生效。

Tk 在 Windows 上把 <MouseWheel> 送给「有焦点」的控件，而不是鼠标底下那个；
所以这里既测「直接给控件发事件」，也测「从根窗口按坐标发事件」，
后者更接近真实鼠标的走法。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk

from hr import i18n, winapi
from hr import fluent as F

winapi.set_dpi_aware()
i18n.set_language("zh")

root = tk.Tk()
root.geometry("420x260+80+80")
root.configure(bg="#F3F6FB")


def pump(s=0.05):
    end = time.time() + s
    while time.time() < end:
        root.update()
        time.sleep(0.005)


var1 = tk.IntVar(value=45)
st = F.NumStepper(root, var1, 1, 180, suffix="分钟")
st.place(x=20, y=20)

var2 = tk.StringVar(value="09:30")
tf = F.TimeField(root, var2)
tf.place(x=20, y=80)

pump(0.4)


def wheel_on(w, delta=120):
    """真实鼠标那种走法：从根窗口按坐标发，让 Tk 自己找最深控件。"""
    x = w.winfo_rootx() - root.winfo_rootx() + w.winfo_width() // 2
    y = w.winfo_rooty() - root.winfo_rooty() + w.winfo_height() // 2
    root.event_generate("<MouseWheel>", delta=delta, x=x, y=y, when="now")
    pump(0.08)


def wheel_direct(w, delta=120):
    w.event_generate("<MouseWheel>", delta=delta, when="now")
    pump(0.08)


ok = True


def check(name, cond, extra=""):
    global ok
    print(("PASS  " if cond else "FAIL  ") + name + ("  " + str(extra) if extra else ""))
    if not cond:
        ok = False


# 1) 焦点在别处（默认在根窗口），鼠标悬停在数字框上滚动
a = var1.get()
wheel_on(st)
check("悬停数字框（焦点不在它身上）滚轮 +1", var1.get() == a + 1, (a, var1.get()))

b = var1.get()
wheel_on(st, -120)
check("悬停数字框滚轮 -1", var1.get() == b - 1, (b, var1.get()))

# 2) 时间框同样条件下对照
c = var2.get()
wheel_on(tf)
check("悬停时间框滚轮也生效（对照）", var2.get() != c, (c, var2.get()))

# 3) 直接给控件发事件（编辑器内部走法）
d = var1.get()
wheel_direct(st)
check("直接发事件时数字框 +1", var1.get() == d + 1, (d, var1.get()))

# 4) 数字框进入编辑后滚轮仍生效，且输入框里的数字同步
st._begin_edit()
pump(0.1)
e = var1.get()
st._wheel(type("E", (), {"delta": 120})())
pump(0.05)
check("编辑状态下滚轮改值", var1.get() == e + 1, (e, var1.get()))
check("编辑状态下输入框同步", st._entry is not None and st._entry.get() == str(var1.get()),
      (st._entry.get() if st._entry is not None else None, var1.get()))
st._commit()
pump(0.05)

root.destroy()
print("\n" + ("全部通过" if ok else "有失败项"))
sys.exit(0 if ok else 1)
