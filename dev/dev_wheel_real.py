# -*- coding: utf-8 -*-
"""用真实鼠标事件（SetCursorPos + mouse_event 滚轮）验证滚轮到底送到了谁手里。"""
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
root.geometry("460x300+120+120")
root.configure(bg="#F3F6FB")
root.attributes("-topmost", True)

var1 = tk.IntVar(value=45)
st = F.NumStepper(root, var1, 1, 180, suffix="分钟")
st.place(x=20, y=20)

var2 = tk.StringVar(value="09:30")
tf = F.TimeField(root, var2)
tf.place(x=20, y=80)

# 一个普通按钮，用来把焦点挪走
tk.Button(root, text="空白按钮").place(x=20, y=150)

root.update()
root.lift()
root.focus_force()
time.sleep(0.4)


def pump(s=0.2):
    end = time.time() + s
    while time.time() < end:
        root.update()
        time.sleep(0.005)


def wheel_at(w, ticks=1):
    x = w.winfo_rootx() + w.winfo_width() // 2
    y = w.winfo_rooty() + w.winfo_height() // 2
    user32.SetCursorPos(int(x), int(y))
    pump(0.15)
    for _ in range(abs(ticks)):
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, 120 if ticks > 0 else -120, 0)
        pump(0.08)
    pump(0.15)


ok = True


def check(name, cond, extra=""):
    global ok
    print(("PASS  " if cond else "FAIL  ") + name + ("  " + str(extra) if extra else ""))
    if not cond:
        ok = False


a = var1.get()
wheel_at(st, 1)
print("数字框: %s -> %s" % (a, var1.get()))
check("真实鼠标悬停数字框滚轮生效", var1.get() == a + 1, (a, var1.get()))

c = var2.get()
wheel_at(tf, 1)
print("时间框: %s -> %s" % (c, var2.get()))
check("真实鼠标悬停时间框滚轮生效（对照）", var2.get() != c, (c, var2.get()))

print("当前焦点控件:", root.focus_get())
root.destroy()
print("\n" + ("全部通过" if ok else "有失败项"))
