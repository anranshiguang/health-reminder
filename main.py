# -*- coding: utf-8 -*-
"""健康提醒 —— 入口。

运行：
    pythonw main.py          # 正常后台运行（无控制台窗口）
    python main.py --demo    # 预览提示窗（调试用）
    python main.py --version # 看版本号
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
    _toast_once("已经在运行啦", "看右下角托盘图标，右键有菜单")


def _demo():
    import tkinter as tk

    from hr import config, winapi
    from hr.toast import ToastManager

    winapi.set_dpi_aware()
    root = tk.Tk()
    root.withdraw()
    tm = ToastManager(root, lambda: config.load())
    tm.show("该起来运动一下了", "肩颈拉伸 30 秒 · 起来活动 1 分钟", "long", 6, None)
    root.mainloop()


def main():
    from hr import __version__, log, winapi
    log.setup(__version__)

    args = sys.argv[1:]
    if "--version" in args or "-v" in args:
        print("健康提醒 v%s" % __version__)
        return
    if "--demo" in args:
        _demo()
        return
    if "--make-icon" in args:
        from hr.icon import save_ico
        try:
            save_ico(args[args.index("--make-icon") + 1])
            print("图标已生成")
        except (IndexError, ValueError):
            print("用法：main.py --make-icon 输出路径.ico")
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
