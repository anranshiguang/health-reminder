# -*- coding: utf-8 -*-
"""Windows 原生能力封装：全部用 ctypes，不依赖 pywin32。

关键点：
  * 64 位下句柄是 64 位整数，必须显式声明 restype，
    否则 ctypes 默认按 int(32 位) 返回，句柄会被截断，出现玄学崩溃。
  * 高 DPI 必须按「显示器」分别取缩放，不能用系统全局 DPI，
    否则 Win11 上笔记本 + 外接屏（缩放不同）时提示窗会大小错乱。
"""
import ctypes
import os
import subprocess
import sys
from ctypes import wintypes as wt

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)
try:
    shcore = ctypes.WinDLL("shcore", use_last_error=True)
except OSError:      # Windows 8 以前没有 shcore
    shcore = None

GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000

HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
SW_SHOWNOACTIVATE = 4

MONITOR_DEFAULTTONEAREST = 2
MDT_EFFECTIVE_DPI = 0
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
ERROR_ALREADY_EXISTS = 183

# SHQueryUserNotificationState 的返回值
QUNS_QUIET_TIME = 6          # 系统「勿扰 / 专注助手」开启

# ---------------- 函数签名 ----------------
user32.GetForegroundWindow.restype = wt.HWND
user32.GetParent.argtypes = [wt.HWND]
user32.GetParent.restype = wt.HWND
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
user32.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]
user32.MonitorFromPoint.restype = wt.HANDLE
user32.GetMonitorInfoW.argtypes = [wt.HANDLE, ctypes.c_void_p]
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HANDLE
user32.ReleaseDC.argtypes = [wt.HWND, wt.HANDLE]
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = wt.LONG
user32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, wt.LONG]
user32.SetWindowLongW.restype = wt.LONG
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wt.UINT]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.OpenInputDesktop.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
user32.OpenInputDesktop.restype = wt.HANDLE
user32.CloseDesktop.argtypes = [wt.HANDLE]
gdi32.GetDeviceCaps.argtypes = [wt.HANDLE, ctypes.c_int]
kernel32.GetTickCount.restype = wt.DWORD
kernel32.GetTickCount64.restype = ctypes.c_ulonglong
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
kernel32.CreateMutexW.restype = wt.HANDLE
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR,
                                                ctypes.POINTER(wt.DWORD)]

try:      # Win10 1607+，高分屏按进程级别设置
    user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    user32.SetProcessDpiAwarenessContext.restype = wt.BOOL
except Exception:
    pass
try:
    user32.GetDpiForWindow.argtypes = [wt.HWND]
    user32.GetDpiForWindow.restype = wt.UINT
except Exception:
    pass
if shcore is not None:
    shcore.GetDpiForMonitor.argtypes = [wt.HANDLE, ctypes.c_int,
                                        ctypes.POINTER(wt.UINT), ctypes.POINTER(wt.UINT)]
    shcore.GetDpiForMonitor.restype = ctypes.c_long
shell32.SHQueryUserNotificationState.argtypes = [ctypes.POINTER(ctypes.c_int)]
shell32.SHQueryUserNotificationState.restype = ctypes.c_long


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD),
                ("rcMonitor", wt.RECT),
                ("rcWork", wt.RECT),
                ("dwFlags", wt.DWORD)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


# ---------------- DPI ----------------
def set_dpi_aware():
    """让系统按真实分辨率给我们坐标，避免高分屏下弹窗被拉伸模糊。"""
    try:
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except Exception:
        pass
    if shcore is not None:
        try:
            shcore.SetProcessDpiAwareness(2)
            return
        except Exception:
            pass
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


def _monitor_at(x, y):
    pt = wt.POINT(int(x), int(y))
    return user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)


def _cursor_monitor():
    pt = wt.POINT()
    if not user32.GetCursorPos(ctypes.byref(pt)):
        return None
    return _monitor_at(pt.x, pt.y)


def _dpi_of_monitor(hmon):
    """按显示器取真实 DPI（Win8.1+ 的 GetDpiForMonitor）。"""
    if hmon and shcore is not None:
        dx = wt.UINT()
        dy = wt.UINT()
        try:
            if shcore.GetDpiForMonitor(hmon, MDT_EFFECTIVE_DPI,
                                       ctypes.byref(dx), ctypes.byref(dy)) == 0 and dx.value:
                return dx.value
        except Exception:
            pass
    dc = user32.GetDC(None)
    dpi = gdi32.GetDeviceCaps(dc, 88)  # LOGPIXELSX
    user32.ReleaseDC(None, dc)
    return dpi or 96


def dpi_scale():
    """鼠标所在显示器的缩放比例（1.0 = 100%）。"""
    try:
        return _dpi_of_monitor(_cursor_monitor()) / 96.0
    except Exception:
        return 1.0


def dpi_scale_of_window(hwnd):
    """指定窗口所在显示器的缩放比例；取不到就退回系统值。"""
    try:
        if hwnd:
            dpi = user32.GetDpiForWindow(hwnd)
            if dpi:
                return dpi / 96.0
    except Exception:
        pass
    return dpi_scale()


# ---------------- 屏幕 ----------------
def workarea_at(x, y):
    """指定坐标所在显示器的可用区域（已扣掉任务栏），返回 (left, top, right, bottom)。"""
    hmon = _monitor_at(x, y)
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(mi)
    if not hmon or not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        return (0, 0, 1920, 1080)
    r = mi.rcWork
    return (r.left, r.top, r.right, r.bottom)


def workarea_at_cursor():
    """鼠标所在显示器的可用区域（已扣掉任务栏），返回 (left, top, right, bottom)。"""
    pt = wt.POINT()
    if not user32.GetCursorPos(ctypes.byref(pt)):
        return (0, 0, 1920, 1080)
    return workarea_at(pt.x, pt.y)


def clamp_to_screen(x, y, w, h):
    """把窗口位置夹进它所在那块屏幕，避免自定义位置在换分辨率后跑到屏幕外。"""
    left, top, right, bottom = workarea_at(x + w // 2, y + h // 2)
    x = max(left, min(int(x), right - w))
    y = max(top, min(int(y), bottom - h))
    return x, y


# ---------------- 空闲 / 锁屏 ----------------
def idle_seconds():
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(lii)
    if not user32.GetLastInputInfo(ctypes.byref(lii)):
        return 0.0
    # GetTickCount64 不会 49.7 天回绕；LastInputInfo 仍是 32 位，取低 32 位相减
    now = kernel32.GetTickCount64() & 0xFFFFFFFF
    delta = (now - lii.dwTime) & 0xFFFFFFFF
    return delta / 1000.0


def is_locked():
    """能打开输入桌面说明没锁屏；打不开就是锁屏/切换用户/UAC 界面。"""
    hdesk = user32.OpenInputDesktop(0, False, 0x0100)  # DESKTOP_SWITCHDESKTOP
    if not hdesk:
        return True
    user32.CloseDesktop(hdesk)
    return False


def system_dnd():
    """系统「专注助手 / 勿扰」是否开启（Win10 1803+ / Win11 都支持）。

    只在设置里勾选「尊重系统勿扰」时才会用到。取不到一律当作没开启，
    宁可多提醒一次，也不要自作主张地把提醒吞掉。
    """
    try:
        state = ctypes.c_int(0)
        if shell32.SHQueryUserNotificationState(ctypes.byref(state)) != 0:
            return False
        return state.value == QUNS_QUIET_TIME
    except Exception:
        return False


# ---------------- 无焦点窗口 ----------------
def toplevel_hwnd(win):
    """tkinter 的 Toplevel 外面还有一层 wrapper，取真正的顶层窗口句柄。"""
    try:
        child = win.winfo_id()
    except Exception:
        return 0
    parent = user32.GetParent(child)
    return parent or child


def make_no_activate(hwnd):
    """WS_EX_NOACTIVATE：鼠标点它也不会把焦点从你正在做的事上抢走。"""
    if not hwnd:
        return
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                          (ex | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW)


def show_no_activate(hwnd):
    if not hwnd:
        return
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)


def foreground():
    return user32.GetForegroundWindow()


def restore_foreground(prev):
    """Tk 映射窗口时还是会顺手把自己置前，这里把焦点还给原来的窗口。

    只有在「我们刚刚抢到前台权限」的瞬间才允许还原，所以不会被系统拦。
    """
    if not prev:
        return
    try:
        if user32.GetForegroundWindow() != prev:
            user32.SetForegroundWindow(prev)
    except Exception:
        pass


# ---------------- 单实例 ----------------
_mutex = None


def acquire_single_instance(name="HealthReminder.SingleInstance.v1"):
    """返回 True=我是唯一实例；False=已有实例在跑。"""
    global _mutex
    ctypes.set_last_error(0)
    h = kernel32.CreateMutexW(None, True, name)
    err = ctypes.get_last_error()
    if not h:
        return True
    if err == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(h)
        return False
    _mutex = h  # 句柄要留着，不然互斥体就释放了
    return True


# ---------------- 开机自启 ----------------
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "HealthReminder"


def launch_command():
    if getattr(sys, "frozen", False):
        return '"%s" --startup' % os.path.abspath(sys.executable)
    exe = os.path.abspath(sys.executable)
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(pyw):
        exe = pyw
    script = os.path.abspath(sys.argv[0])
    return '"%s" "%s" --startup' % (exe, script)


def autostart_enabled():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_REG_NAME)
        return True
    except Exception:
        return False


def set_autostart(enable):
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enable:
                winreg.SetValueEx(k, APP_REG_NAME, 0, winreg.REG_SZ, launch_command())
            else:
                try:
                    winreg.DeleteValue(k, APP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


# ---------------- 打开文件所在位置 ----------------
def reveal(path):
    """在资源管理器里选中这个文件；失败就打开它所在目录。"""
    try:
        path = os.path.abspath(path)
        if os.path.isdir(path):
            os.startfile(path)
        elif os.path.exists(path):
            subprocess.Popen('explorer /select,"%s"' % path)
        else:
            parent = os.path.dirname(path)
            if os.path.isdir(parent):
                os.startfile(parent)
            else:
                return False
        return True
    except Exception:
        return False
