# -*- coding: utf-8 -*-
"""极简日志：只记异常，避免文件无限膨胀。

超过 256KB 就把旧文件改名成 .1（只留一代），不会无限增长也不会一次丢光。
"""
import os
import sys
import time
import traceback

from . import config

_MAX_BYTES = 256 * 1024
_path = None


def log_path():
    global _path
    if _path is not None:
        return _path
    try:
        p = os.path.join(config.data_dir(), "health_reminder.log")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        _path = p
    except Exception:
        _path = ""
    return _path


def write(msg):
    p = log_path()
    if not p:
        return
    try:
        if os.path.exists(p) and os.path.getsize(p) > _MAX_BYTES:
            old = p + ".1"
            try:
                os.remove(old)
            except Exception:
                pass
            os.replace(p, old)
        with open(p, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


class _Writer(object):
    """打包成 --noconsole 后 stdout/stderr 是 None，写这里兜底。"""

    def write(self, s):
        s = (s or "").rstrip()
        if s:
            write(s)

    def flush(self):
        pass

    def isatty(self):
        return False


def setup(version=""):
    def hook(exc_type, exc, tb):
        write("".join(traceback.format_exception(exc_type, exc, tb)))

    sys.excepthook = hook
    if sys.stdout is None:
        sys.stdout = _Writer()
    if sys.stderr is None:
        sys.stderr = _Writer()
    write("--- 启动 v%s / Python %s / %s ---"
          % (version or "?", sys.version.split()[0], sys.platform))
