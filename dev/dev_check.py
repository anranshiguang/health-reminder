# -*- coding: utf-8 -*-
"""开发期自检脚本（不参与打包）。"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hr import config, i18n, settings_ui, winapi   # noqa: E402
from hr.toast import ToastManager            # noqa: E402

mode = sys.argv[1] if len(sys.argv) > 1 else "toast"
i18n.set_language(sys.argv[2] if len(sys.argv) > 2
                  else config.load().get("language", "auto"))
winapi.set_dpi_aware()

root = tk.Tk()
root.withdraw()
try:
    root.tk.call("tk", "scaling", max(1.0, winapi.dpi_scale() * 96.0 / 72.0))
except Exception:
    pass

if mode == "toast":
    fg = winapi.user32.GetForegroundWindow()
    tm = ToastManager(root, lambda: config.load())
    tm.show(i18n.t("app.long_title"), i18n.t("app.long_sub", i18n.actions()[0]),
            "long", 15, None)

    def check():
        fg2 = winapi.user32.GetForegroundWindow()
        print("DPI=%.2f 前台窗口 before=%s after=%s 未抢焦点=%s"
              % (winapi.dpi_scale(), fg, fg2, fg == fg2))

    root.after(1500, check)
    root.after(15000, root.quit)

elif mode == "settings":
    settings_ui.open_window(root, config.load(), lambda c: print("save:", c),
                            lambda: i18n.t("status.normal", i18n.t("reason.normal"), 6, 12))
    root.after(9000, root.quit)

elif mode == "about":
    w = settings_ui.open_about(root, None, lambda: print("config"), lambda: print("quit"))
    w.win.geometry("+60+60")   # 挪到左上角，截图时不被别的窗口挡住
    root.after(9000, root.quit)

root.mainloop()
