# -*- coding: utf-8 -*-
"""托盘图标：把左右键都交给自绘菜单。

为什么需要这层：pystray 的 win32 后端在右键时直接调用 TrackPopupMenuEx
弹系统菜单。那个菜单是 Windows 画的，Win10 上永远是直角灰底，样式完全
没有修改余地。所以这里派生一个子类，把两个鼠标消息拦下来改成回调，
上层再用 Tk 画自己的圆角卡片（见 hr/menu.py）。

兜底：万一哪天 pystray 改了内部方法名，import 或判断失败，就退回原生
菜单 —— 难看，但一定能用。
"""
try:
    from pystray import _win32 as _w32
except Exception:                                    # pragma: no cover
    _w32 = None

try:
    import pystray
except Exception:                                    # pragma: no cover
    pystray = None


def _supported():
    return (_w32 is not None and hasattr(_w32, "win32")
            and hasattr(_w32.Icon, "_on_notify"))


if _supported():
    _MOUSE = (_w32.win32.WM_LBUTTONUP, _w32.win32.WM_RBUTTONUP)

    class TrayIcon(_w32.Icon):
        def __init__(self, *args, **kwargs):
            self.on_popup = kwargs.pop("on_popup", None)
            _w32.Icon.__init__(self, *args, **kwargs)

        def _on_notify(self, wparam, lparam):
            if self.on_popup is not None and lparam in _MOUSE:
                # 这里跑在托盘的消息线程里，绝对不能碰 tkinter；
                # 上层只负责往队列里塞一个「请弹菜单」，由主线程去画。
                self.on_popup()
                return
            return _w32.Icon._on_notify(self, wparam, lparam)


def make_icon(name, image, title, menu, on_popup):
    """返回一个 pystray 兼容的 Icon。拿不到自绘能力时退回原生菜单。"""
    if _supported():
        try:
            return TrayIcon(name, image, title, menu, on_popup=on_popup)
        except Exception:
            pass
    return pystray.Icon(name, image, title, menu=menu)
