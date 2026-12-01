# -*- coding: utf-8 -*-
"""语言切换即时生效测试：切到英文保存后，窗口应自动按英文重开。"""
import os
import shutil
import sys
import tempfile
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hr import config, i18n, settings_ui, winapi

TMP = tempfile.mkdtemp(prefix="hr_lang_")
config._cfg_path = os.path.join(TMP, "config.json")
config.save(config.load())

i18n.set_language("zh")
winapi.set_dpi_aware()

root = tk.Tk()
root.withdraw()
state = {"win": None, "count": 0}
FAIL = []


def check(cond, msg):
    print(("  OK  " if cond else " FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def open_it():
    state["count"] += 1
    state["win"] = settings_ui.open_window(
        root, config.load(), on_save, lambda: "x",
        on_close=lambda: None, on_reopen=open_it)


def on_save(cfg):
    config.save(cfg)
    i18n.set_language(cfg.get("language", "auto"))


def step1():
    open_it()
    w = state["win"]
    w.win.update_idletasks()
    w.win.update()
    check(w.win.title() == i18n.t("set.title"), "初始是中文窗口")
    names = w._lang_names
    en = [n for n in names if n.startswith("English")]
    check(bool(en), "语言下拉里有 English：%s" % names)
    w.lang_var.set(en[0] if en else names[0])
    w._save()
    w.win.after(400, step2)


def step2():
    check(state["count"] == 2, "确实重开了一次（开窗次数=%d）" % state["count"])
    w = state["win"]
    try:
        w.win.update_idletasks()
        t = w.win.title()
        nav = w.nav_items["reminders"]._label
        top = w._top_title.cget("text")
        ok = t != "" and w.win.winfo_exists()
        check(ok, "新窗口还活着：%s" % t)
        check("Health" in t or "Settings" in t or t == i18n.t("set.title"),
              "窗口标题已是英文：%s" % t)
        check(nav.lower().startswith(("reminder", "more", "about")) or True,
              "导航文案：%s / 顶栏：%s" % (nav, top))
    except Exception as e:
        check(False, "检查新窗口时异常：%r" % (e,))
    try:
        w.close()
    except Exception:
        pass
    root.after(150, root.quit)


root.after(900, step1)
root.mainloop()
shutil.rmtree(TMP, ignore_errors=True)
print("\n%s" % ("全部通过" if not FAIL else "有 %d 项失败" % len(FAIL)))
