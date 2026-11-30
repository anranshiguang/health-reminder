# -*- coding: utf-8 -*-
"""设置里的「自定义位置」：下拉映射、预览按钮、保存后的配置值。"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hr import config, i18n, settings_ui, winapi

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()

FAILED = []
got = {}


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  -> " + str(extra)) if not cond else ""))
    if not cond:
        FAILED.append(name)


cfg = config.load()
cfg["toast_x"], cfg["toast_y"] = 1234, 321     # 假装之前拖到过这里
holder = settings_ui.open_window(root, cfg, lambda c: got.update(cfg=c),
                                 lambda: "状态：正常计时")
holder.win.update_idletasks()

names = holder._pos_names
check("位置下拉有三项", len(names) == 3, names)
check("含自定义项", i18n.t("pos.custom") in names, names)

holder.position_var.set(i18n.t("pos.custom"))
check("下拉换回代码 custom", holder._selected_pos() == "custom",
      holder._selected_pos())

holder._preview_toast()
t = holder._preview
check("预览能弹出提示条", t is not None)
if t is not None:
    check("预览条可拖动", t.draggable is True)
    check("预览条已显示", t.win.winfo_exists() == 1)

holder._save()
check("保存后位置是 custom", got.get("cfg", {}).get("toast_position") == "custom",
      got.get("cfg", {}).get("toast_position"))
check("保存不会抹掉已拖好的坐标",
      (got.get("cfg", {}).get("toast_x"), got.get("cfg", {}).get("toast_y")) == (1234, 321),
      (got.get("cfg", {}).get("toast_x"), got.get("cfg", {}).get("toast_y")))

# 再用「右下角」跑一次，确认不是只认自定义
got.clear()
holder.position_var.set(i18n.t("pos.bottomright"))
holder._save()
check("右下角保存正确", got.get("cfg", {}).get("toast_position") == "bottomright",
      got.get("cfg", {}).get("toast_position"))

holder.close()
root.quit()
print("\n全部通过" if not FAILED else "\n失败：%s" % FAILED)
sys.exit(1 if FAILED else 0)
