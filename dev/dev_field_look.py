# -*- coding: utf-8 -*-
"""输入框四态对照：静息 / 悬停 / 编辑中 / 禁用。

改完配色后用它确认「淡不淡」：同一行里数字框、时间框、下拉框、文字框
必须看起来是同一套控件，且能一眼看出哪个能填。
"""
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
root.geometry("640x330+120+120")
root.configure(bg="#F5F7FB")

CARD_X, CARD_Y, CARD_W, CARD_H = 24, 20, 592, 290
card = tk.Canvas(root, width=CARD_W, height=CARD_H, bg="#F5F7FB",
                 highlightthickness=0, bd=0)
card.place(x=CARD_X, y=CARD_Y)
card._img = F.ImageTk.PhotoImage(F._round_card_img(CARD_W, CARD_H))
card.create_image(0, 0, anchor="nw", image=card._img)

states = ("静息", "悬停", "编辑中", "禁用")
fields = []
for col, name in enumerate(states):
    x = 26 + col * 146
    card.create_text(x, 16, anchor="nw", text=name, fill=F.MUTED,
                     font=F._font(9))
    v = tk.IntVar(value=10)
    n = F.NumStepper(card, v, 1, 180, suffix=i18n.t("set.minutes"))
    n.place(x=x, y=40)
    t = F.TimeField(card, tk.StringVar(value="13:30"))
    t.place(x=x, y=84)
    d = F.Dropdown(card, tk.StringVar(value="跟随系统"),
                   ["跟随系统", "简体中文"], width=126)
    d.place(x=x, y=128)
    s = F.TextField(card, tk.StringVar(value=""), width=126,
                    placeholder="说一句话")
    s.place(x=x, y=172)
    if name == "悬停":
        for w in (n, t, d, s):
            w._hot = True
            w._paint_bg()
    elif name == "编辑中":
        for w in (n, t, d, s):
            w._focus = True
            w._paint_bg()
            w._draw() if hasattr(w, "_draw") else None
    elif name == "禁用":
        for w in (n, d, s):
            w.set_enabled(False)
    fields.append((n, t, d, s))


def run():
    root.update_idletasks()
    root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    im = ImageGrab.grab(bbox=(x + 10, y + 4, x + CARD_X + CARD_W + 12,
                              y + CARD_Y + CARD_H + 8))
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    ImageDraw.Draw(im).rectangle([0, 0, im.width - 1, im.height - 1],
                                 outline=(205, 213, 224))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "docs", "field-look.png")
    im.save(out)
    print("saved", out, im.size)
    root.quit()


root.after(700, run)
root.mainloop()
root.destroy()
