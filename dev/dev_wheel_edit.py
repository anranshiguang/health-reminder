# -*- coding: utf-8 -*-
"""回归：点开数字框（进入输入态）之后，滚轮还能不能调值。

用户报的就是这个场景：点一下数字想手打，改主意用滚轮，结果一点反应都没有。
原因是输入框是 Canvas 的子控件，事件不冒泡到父画布。
"""
import ctypes
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk

from hr import i18n, winapi
from hr import fluent as F

winapi.set_dpi_aware()
i18n.set_language("zh")

user32 = ctypes.windll.user32
MOUSEEVENTF_WHEEL = 0x0800

root = tk.Tk()
root.geometry("380x200+140+140")
root.configure(bg="#F3F6FB")
root.attributes("-topmost", True)

var = tk.IntVar(value=45)
st = F.NumStepper(root, var, 1, 180, suffix="分钟")
st.place(x=20, y=20)
root.update()
root.lift()
root.focus_force()
time.sleep(0.6)


def pump(s=0.2):
    end = time.time() + s
    while time.time() < end:
        root.update()
        time.sleep(0.005)


def wheel_over(w, ticks=1, fx=0.35):
    x = w.winfo_rootx() + int(w.winfo_width() * fx)
    y = w.winfo_rooty() + w.winfo_height() // 2
    user32.SetCursorPos(int(x), int(y))
    pump(0.12)
    user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, 120 * ticks, 0)
    pump(0.15)


ok = True


def check(name, cond, extra=""):
    global ok
    print(("PASS  " if cond else "FAIL  ") + name + ("  " + str(extra) if extra else ""))
    if not cond:
        ok = False


# 预热：先把鼠标挪到空白处再挪回来，确保窗口已经激活
user32.SetCursorPos(300, 300)
pump(0.3)

# 1) 未点开：滚轮生效
a = var.get()
wheel_over(st)
check("未点开时滚轮 +1", var.get() == a + 1, (a, var.get()))

# 2) 点开数字区（进入输入态），再用滚轮
x = st.winfo_rootx() + 30
y = st.winfo_rooty() + st.winfo_height() // 2
user32.SetCursorPos(int(x), int(y))
pump(0.1)
pump(0.05)
st.event_generate("<Button-1>", x=30, y=st.winfo_height() // 2, when="now")
pump(0.2)
print("输入态:", st._entry is not None)
check("点数字区进入输入态", st._entry is not None)

b = var.get()
wheel_over(st, 1)
check("输入态下滚轮仍能 +1", var.get() == b + 1, (b, var.get()))
check("输入框文字同步", st._entry is not None and st._entry.get() == str(var.get()),
      (st._entry.get() if st._entry else None, var.get()))

# 3) 输入态下滚轮 -1，越界夹紧
for _ in range(3):
    wheel_over(st, -1)
check("连续下滚不会掉到 0 以下", var.get() >= 1, var.get())

# 4) Ctrl + 滚轮 一次 5
var.set(20)
pump(0.1)
st._commit()
pump(0.1)
c = var.get()
keybd = ctypes.windll.user32
VK_CONTROL = 0x11
keybd.keybd_event(VK_CONTROL, 0, 0, 0)
wheel_over(st, 1)
keybd.keybd_event(VK_CONTROL, 0, 2, 0)
pump(0.1)
check("Ctrl + 滚轮一次 5 格", var.get() == c + 5, (c, var.get()))

# 5) 箭头区滚轮也生效
d = var.get()
wheel_over(st, 1, fx=0.93)
check("把鼠标放箭头上滚也生效", var.get() == d + 1, (d, var.get()))

root.destroy()
print("\n" + ("全部通过" if ok else "有失败项"))
sys.exit(0 if ok else 1)
