# -*- coding: utf-8 -*-
"""时间框三种状态对比：未选中 / 选中小时 / 选中分钟。"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageGrab

from hr import i18n, winapi
from hr import fluent as F

i18n.set_language("zh")
winapi.set_dpi_aware()

root = tk.Tk()
root.title("time")
root.geometry("360x180+120+120")
root.configure(bg=F.BG)

rows = []
for i, (label, part) in enumerate((("未选中", None), ("选中小时", "h"),
                                  ("选中分钟", "m"))):
    y = 20 + i * 52
    tk.Label(root, text=label, bg=F.BG, fg="#475569",
             font=F._font(9)).place(x=20, y=y + 8)
    v = tk.StringVar(value="13:30")
    f = F.TimeField(root, v)
    f.part = part
    f._draw()
    f.place(x=110, y=y)
    rows.append(f)


def run():
    root.update_idletasks()
    root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    im = ImageGrab.grab(bbox=(x, y, x + 340, y + 176))
    zoom = 3
    im = im.resize((im.width * zoom, im.height * zoom), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width - 1, im.height - 1], outline=(200, 208, 220))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "docs", "time-look.png")
    im.save(out)
    print("saved", out, im.size)
    root.quit()


root.after(600, run)
root.mainloop()
root.destroy()
