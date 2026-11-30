# -*- coding: utf-8 -*-
"""自定义位置：拖动 -> 3 秒后回调保存；位置越界会被夹回屏幕。

不需要真的按住鼠标，直接构造鼠标事件调私有方法。
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hr import i18n, winapi
from hr.toast import Toast

i18n.set_language("zh")
winapi.set_dpi_aware()
root = tk.Tk()
root.withdraw()

FAILED = []
saved = []


def check(name, cond, extra=""):
    print(("  OK   " if cond else "  FAIL ") + name + (("  -> " + str(extra)) if not cond else ""))
    if not cond:
        FAILED.append(name)


class Ev(object):
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.x_root, self.y_root = x, y


def mk(pos, xy=(-1, -1), sink=None):
    sink = saved if sink is None else sink
    return Toast(root, "测试标题", "测试副标题", "short", 60.0, None,
                 position=pos, hover_pause=False, pos_xy=xy,
                 on_move=lambda *a: sink.append(a))


# 1) 右上角：不可拖动
t = mk("topright")
check("右上角不可拖动", t.draggable is False)
left, top, right, bottom = winapi.workarea_at_cursor()
check("右上角贴右边", t.final_x == right - t.w - 16, t.final_x)
t.destroy()

# 2) 自定义但没拖过：先落在右上角
early = []
t = mk("custom", sink=early)
check("自定义未拖过 = 右上角", t.final_x == right - t.w - 16 and t.final_y == top + 16,
      (t.final_x, t.final_y))
# 从卡片左侧空白处按住（避开按钮），往右下拖 100px
x0, y0 = t.win.winfo_x(), t.win.winfo_y()
t._drag_start(Ev(x0 + 40, y0 + 20))
check("空白处可以起拖", t._drag is True)
t._drag_move(Ev(x0 + 140, y0 + 120))
check("拖动中记下目标位置", (t.final_x, t.final_y) == (x0 + 100, y0 + 100),
      (t.final_x, t.final_y))
t._drag_end(Ev(x0 + 140, y0 + 120))
check("松手后结束拖动", t._drag is False)
root.update()
check("窗口真的挪过去了",
      (t.win.winfo_x(), t.win.winfo_y()) == (x0 + 100, y0 + 100),
      (t.win.winfo_x(), t.win.winfo_y(), x0 + 100, y0 + 100))

# 3) 按钮区域不能起拖
bx0, by0, bx1, by1 = t._btn_boxes[0]
t._drag = False
t._drag_start(Ev(bx0 + 2, by0 + 2))
check("按在按钮上不起拖", t._drag is False)
t.destroy()

# 4) 保存回调：3 秒后触发一次，并带卡片尺寸
saved[:] = []
t = mk("custom", sink=saved)


def shoot():
    x, y = t.win.winfo_x(), t.win.winfo_y()
    t._drag_start(Ev(x + 40, y + 20))
    t._drag_move(Ev(x + 90, y + 70))
    t._drag_end(Ev(x + 90, y + 70))
    check("拖动后应先不保存", saved == [], saved)


def after3():
    check("3 秒后回调一次", len(saved) == 1, saved)
    if saved:
        x, y, w, h = saved[0]
        check("回调带卡片尺寸", w == t.w and h == t.h, (w, h, t.w, t.h))
        check("回调坐标在屏幕内",
              winapi.workarea_at(x, y)[0] <= x and winapi.workarea_at(x, y)[1] <= y)
    t.destroy()
    root.quit()


# 5) 越界位置会被夹回屏幕
t2 = mk("custom", (99999, 99999))
check("越界位置被夹回", t2.final_x < 99999 and t2.final_y < 99999,
      (t2.final_x, t2.final_y))
t2.destroy()

root.after(200, shoot)
root.after(3600, after3)
root.mainloop()
print("\n全部通过" if not FAILED else "\n失败：%s" % FAILED)
sys.exit(1 if FAILED else 0)
