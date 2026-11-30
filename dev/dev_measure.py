# -*- coding: utf-8 -*-
"""量一下每页内容实际多高、可用多高，防止卡片被底部裁掉。"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from hr import config, i18n, settings_ui, winapi

i18n.set_language(sys.argv[1] if len(sys.argv) > 1 else "zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()
holder = settings_ui.open_window(root, config.load(), lambda c: None,
                                 lambda: "状态：正常计时 · 距下次提醒 6 分 12 秒")
win = holder.win


def measure():
    win.update_idletasks()
    avail = holder.content.winfo_height()
    print("content height available:", avail)
    for key, page in holder.pages.items():
        for k, p2 in holder.pages.items():
            p2.pack_forget()
        page.pack(fill="both", expand=True)
        page.update_idletasks()
        total = 0
        for ch in page.winfo_children():
            total += ch.winfo_reqheight()
        used = page.winfo_reqheight()
        print("  %-10s req=%4d  sum_children=%4d  spare=%4d"
              % (key, used, total, avail - used))
    root.quit()


win.after(900, measure)
root.mainloop()
