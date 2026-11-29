# -*- coding: utf-8 -*-
"""健康提醒 —— 入口。

运行：
    pythonw main.py            # 正常后台运行（无控制台窗口）
    python main.py --demo      # 预览提示窗（调试用）
    python main.py --version   # 看版本号
    python main.py --lang=en   # 临时强制英文界面（调试用）
"""
import sys


def _toast_once(title, sub, seconds=3.2):
    """单独弹一个提示窗给用户看（重复启动时用）。"""
    import tkinter as tk

    from hr import config
    from hr.toast import ToastManager

    root = tk.Tk()
    root.withdraw()
    tm = ToastManager(root, lambda: config.load())
    tm.show(title, sub, "short", seconds, None)
    root.after(int(seconds * 1000) + 400, root.quit)
    try:
        root.mainloop()
    except Exception:
        pass


def _dup_toast():
    from hr import i18n
    _toast_once(i18n.t("dup.title"), i18n.t("dup.sub"))


def _demo():
    import tkinter as tk

    from hr import config, i18n, winapi
    from hr.toast import ToastManager

    winapi.set_dpi_aware()
    root = tk.Tk()
    root.withdraw()
    tm = ToastManager(root, lambda: config.load())
    tm.show(i18n.t("app.long_title"), i18n.t("app.long_sub", i18n.actions()[0]),
            "long", 8, None)
    root.mainloop()


def _apply_language(args):
    """语言优先级：命令行 --lang=xx > 配置文件 language > 跟随系统。"""
    from hr import config, i18n

    for a in args:
        if a.startswith("--lang="):
            v = a.split("=", 1)[1].strip()
            if v in ("auto", "zh", "en"):
                i18n.set_language(v)
                return
    i18n.set_language(config.load().get("language", "auto"))


def main():
    from hr import __version__, i18n, log, winapi
    log.setup(__version__)

    args = sys.argv[1:]
    _apply_language(args)

    if "--version" in args or "-v" in args:
        print(i18n.t("cli.version", __version__))
        return
    if "--demo" in args:
        _demo()
        return
    if "--make-icon" in args:
        from hr.icon import save_ico
        try:
            save_ico(args[args.index("--make-icon") + 1])
            print(i18n.t("cli.icon_saved"))
        except (IndexError, ValueError):
            print(i18n.t("cli.icon_usage"))
        return

    winapi.set_dpi_aware()

    if not winapi.acquire_single_instance():
        _dup_toast()
        return

    from hr.app import App
    App(args).run()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        try:
            from hr import log
            log.write("启动失败\n%s" % traceback.format_exc())
        except Exception:
            pass
        raise
