# -*- coding: utf-8 -*-
"""屏幕右上角的无边框提示窗。

三个硬要求如何实现：
  1) 不抢焦点 -> WS_EX_NOACTIVATE + SW_SHOWNOACTIVATE（不是靠 topmost 假装）
  2) 圆角      -> 卡片用 Pillow 画好，四角外涂成「透明色」，系统按颜色抠掉
  3) 悬停暂停  -> 鼠标进窗就停住倒计时，这样几秒才够点按钮

三级提醒（short / long / water）共用同一张卡片和同一套布局，
只靠「图标 + 标题 + 主次按钮」区分等级，不另起一套 UI。

高 DPI 说明：Windows 缩放 125%/150% 时，卡片尺寸按显示器 DPI 放大，
文字必须用「像素」为单位（Tk 字体传负值）才能同步放大，
否则字会显得又小又稀。

宽度说明：中文和英文长度差很多，卡片宽度按实际文字量算出来，
不写死，换语言也不会挤在一起。
"""
import os
import tkinter as tk
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

from . import i18n, winapi

_ICON_CACHE = {}


def _icon(kind, size):
    """加载抠好的图标素材，按目标尺寸高质量缩放并缓存。

    素材来自参考图抠图（透明 PNG），放在 assets/ 下随程序一起打包。
    预先缩放好再 1:1 贴，避免运行时缩放产生抗锯齿毛边。
    """
    key = (kind, size)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    name = {"long": "toast_sport", "short": "toast_rest",
            "water": "toast_water", "custom": "toast_book"}.get(kind, "toast_rest")
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "assets", name + ".png")
    if not os.path.isfile(path):
        path = os.path.join(os.path.dirname(here), "assets", name + ".png")
    try:
        im = Image.open(path).convert("RGBA")
        # 素材四周留白不均匀（铃铛偏上、水杯偏左），直接缩放会显得「没居中」。
        # 先按实际图案范围裁掉空白，再补成正方形，图案本体就正了。
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        w, h = im.size
        side = max(w, h)
        sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        sq.paste(im, ((side - w) // 2, (side - h) // 2), im)
        im = sq.resize((size, size), Image.LANCZOS)
    except Exception:
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    _ICON_CACHE[key] = im
    return im

# ---- 配色：深色极简，一级克制、二级突出、喝水独立 ----
# 亮度取「中灰蓝」而不是纯黑：纯黑在深色壁纸/深色窗口上会整张糊掉看不见，
# 又不至于亮成浅色卡片抢视线。
# 边缘做法：最外 1px 极暗（浅色壁纸上给个边界）+ 1px 略亮的描边（暗背景上
# 才看得出轮廓）+ 卡面渐变。以前顶部还混了一道白高光，实际看着像贴了条白
# 胶带，已经去掉 —— 干净比「有特效」更耐看。
BG = (29, 40, 57)              # 深蓝灰卡片底（按钮底色取同一位置的渐变值）
SHADOW = (9, 13, 20)           # 最外 1px 暗边
BORDER = (58, 74, 100)         # 描边：只比卡面亮一点点
GRAD_TOP = (38, 52, 72)        # 卡面渐变顶
GRAD_BOT = (24, 33, 47)        # 卡面渐变底
TITLE_FG = "#F8FAFC"
SUB_FG = "#A6B5C8"             # 柔和灰蓝副标题（比之前提亮一点，深底上更清楚）
BTN_MAIN_BG = (47, 128, 237)       # 主按钮：蓝
BTN_MAIN_BG_HOVER = (66, 145, 250)
BTN_MAIN_FG = "#FFFFFF"
BTN_SUB_BG = (38, 51, 72)          # 次按钮：低调深色胶囊
BTN_SUB_BG_HOVER = (52, 68, 93)
BTN_SUB_FG = "#B6C2D2"
BTN_SUB_FG_HOVER = "#E8EEF7"
BAR_TRACK = (50, 65, 89)           # 进度条底槽（够暗又不和卡面糊一起）
BAR_C0 = (56, 189, 248)            # 进度条渐变起（亮蓝）
BAR_C1 = (37, 99, 235)             # 进度条渐变止（深蓝）
ICON_PAD = 12                      # 图标左边距
TEXT_PAD = 72                      # 文字起点（图标右侧）

# 图标底色：休息=蓝（低干扰），运动=黄（醒目），喝水=水蓝（独立），自定义=紫
ACCENT = {
    "short": (91, 145, 246),
    "long": (251, 191, 36),
    "water": (56, 189, 248),
    "custom": (139, 92, 246),
}

# 按钮配置：kind -> [(文案 key, 动作, 样式), ...]
# 提示条只做「告知」，不做复杂决策：一律只有一个主按钮「知道了」，
# 点掉立刻消失，卡片也因此能做得更窄，不挡视野。
BUTTONS = {
    "long": [("toast.got_it", "dismiss", "main")],
    "short": [("toast.got_it", "dismiss", "main")],
    "water": [("toast.got_it", "dismiss", "main")],
    "custom": [("toast.got_it", "dismiss", "main")],
}
# 纯信息提示（开机 / 暂停 / 恢复等）也是同一个按钮
INFO_BUTTONS = [("toast.got_it", "dismiss", "main")]

KEY = "#FF00FE"          # 透明色（抠掉圆角外的部分）
KEY_RGB = (255, 0, 254)
BASE_W, BASE_H = 344, 78
MAX_W = 520
TARGET_ALPHA = 1.0       # 淡入淡出到完全不透明，避免背景文字透出来
SLIDE_IN = 22            # 滑入距离（物理像素，再乘 scale）


def _grad_color(y, h):
    """卡片纵向渐变的某一行颜色，按钮/胶囊的圆角补色要用它对齐底色。"""
    t = max(0.0, min(1.0, y / float(max(1, h - 1))))
    return tuple(int(GRAD_TOP[i] + (GRAD_BOT[i] - GRAD_TOP[i]) * t)
                 for i in range(3))


def _capsule(w, h, color, bg, outline=None):
    """按钮胶囊底。角上填卡片当前高度的底色，不能填透明色，否则会抠出四个洞。"""
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2,
                        fill=color, outline=outline, width=1)
    return im


def _icon_sport(d, cx, cy, s, white, lw):
    """运动小人：圆头、张开的双臂双腿，一个迈步的姿势，配两道动感线。

    四肢末端都画成圆头（ellipse），小尺寸下才不会看成一根柴火或沙漏。
    """
    hr = max(2, int(round(3.6 * s)))
    hy = cy - int(round(12 * s))
    d.ellipse([cx - hr, hy, cx + hr, hy + hr * 2], fill=white)
    shoulder_y = cy - int(round(4 * s))
    hip_y = cy + int(round(4 * s))
    # 躯干
    d.line([cx, shoulder_y, cx, hip_y], fill=white, width=lw)
    # 双臂一高一低张开（迈步摆臂），末端圆点收口
    arm_l = (cx - int(round(8 * s)), cy - int(round(8 * s)))
    arm_r = (cx + int(round(8 * s)), cy - int(round(1 * s)))
    d.line([cx, shoulder_y + int(round(1 * s)), arm_l[0], arm_l[1]],
           fill=white, width=lw)
    d.line([cx, shoulder_y + int(round(1 * s)), arm_r[0], arm_r[1]],
           fill=white, width=lw)
    # 两腿一前一后迈开
    foot_l = (cx - int(round(6 * s)), cy + int(round(12 * s)))
    foot_r = (cx + int(round(6 * s)), cy + int(round(12 * s)))
    d.line([cx, hip_y, foot_l[0], foot_l[1]], fill=white, width=lw)
    d.line([cx, hip_y, foot_r[0], foot_r[1]], fill=white, width=lw)
    for p in (arm_l, arm_r, foot_l, foot_r):
        rr = max(1, int(round(1.4 * s)))
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=white)
    # 右上两道动感线
    gx = cx + int(round(11 * s))
    d.line([gx, cy - int(round(9 * s)), gx + int(round(2 * s)),
            cy - int(round(11 * s))], fill=white, width=max(1, int(round(1.6 * s))))
    d.line([gx + int(round(1 * s)), cy - int(round(4 * s)),
            gx + int(round(4 * s)), cy - int(round(5 * s))],
           fill=white, width=max(1, int(round(1.6 * s))))


def _icon_bell(d, cx, cy, s, white, lw):
    """铃铛：半圆钟体 + 梯形下摆 + 铃舌，右侧两道动感线（休息提醒）。"""
    top = cy - int(round(10 * s))
    bot = cy + int(round(8 * s))
    half = int(round(8 * s))
    # 钟体上半圆
    d.pieslice([cx - half, top, cx + half, cy + int(round(2 * s))],
               180, 360, fill=white)
    # 下摆梯形
    d.polygon([(cx - half, cy), (cx + half, cy),
               (cx + half + int(round(2 * s)), bot - int(round(2 * s))),
               (cx - half - int(round(2 * s)), bot - int(round(2 * s)))],
              fill=white)
    # 底沿 + 铃舌
    d.rounded_rectangle([cx - half - int(round(2 * s)), bot - int(round(3 * s)),
                         cx + half + int(round(2 * s)), bot - int(round(1 * s))],
                        radius=int(round(1.5 * s)), fill=white)
    d.ellipse([cx - int(round(2 * s)), bot - int(round(1 * s)),
               cx + int(round(2 * s)), bot + int(round(2 * s))], fill=white)
    # 右侧动感线
    gx = cx + int(round(11 * s))
    d.line([gx, cy - int(round(7 * s)), gx + int(round(2 * s)),
            cy - int(round(9 * s))], fill=white, width=max(1, int(round(1.6 * s))))
    d.line([gx + int(round(1 * s)), cy - int(round(2 * s)),
            gx + int(round(4 * s)), cy - int(round(2 * s))],
           fill=white, width=max(1, int(round(1.6 * s))))


def _icon_glass(d, cx, cy, s, white, accent):
    """水杯 + 水滴：梯形杯身、杯口横条、中间镂空水滴，右上两道动感线。"""
    top = cy - int(round(10 * s))
    bot = cy + int(round(11 * s))
    half_top = int(round(8 * s))
    half_bot = int(round(5 * s))
    # 杯身（上宽下窄）
    d.polygon([(cx - half_top, top + int(round(2 * s))),
               (cx + half_top, top + int(round(2 * s))),
               (cx + half_bot, bot), (cx - half_bot, bot)], fill=white)
    # 杯口
    d.rounded_rectangle([cx - half_top - int(round(2 * s)), top,
                         cx + half_top + int(round(2 * s)), top + int(round(3 * s))],
                        radius=int(round(1.5 * s)), fill=white)
    # 杯中水滴：用徽章底色画，形成镂空感
    dr = int(round(3 * s))
    dy = cy + int(round(3 * s))
    d.polygon([(cx, dy - int(round(6 * s))),
               (cx - dr, dy), (cx + dr, dy)], fill=accent)
    d.ellipse([cx - dr, dy - int(round(1 * s)), cx + dr, dy + int(round(5 * s))],
              fill=accent)
    # 右上动感线
    gx = cx + int(round(11 * s))
    d.line([gx, cy - int(round(8 * s)), gx + int(round(2 * s)),
            cy - int(round(10 * s))], fill=white, width=max(1, int(round(1.6 * s))))
    d.line([gx + int(round(1 * s)), cy - int(round(3 * s)),
            gx + int(round(4 * s)), cy - int(round(4 * s))],
           fill=white, width=max(1, int(round(1.6 * s))))


def _vgrad(w, h, top, bot):
    """纵向渐变图；描边和卡面共用，颜色才接得上。"""
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        t = y / float(max(1, h - 1))
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return im


def _mask(w, h, radius):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1],
                                        radius=max(1, radius), fill=255)
    return m


def _render_card(w, h, radius, accent, scale=1.0, kind="long", bar=True):
    """1:1 直接画硬边，绝不做缩放/抗锯齿。

    原因：抠色透明是按「颜色相等」判断的，抗锯齿会在边缘产生
    半透明过渡像素，那些像素没被抠掉，就会露出一圈粉色毛边。
    """
    im = Image.new("RGB", (w, h), KEY_RGB)
    d = ImageDraw.Draw(im)
    # 最外 1px 暗边：浅色壁纸上给卡片一个边界
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=SHADOW)

    # 描边不再是单一亮色（那会在顶部形成一条扎眼的亮线），
    # 而是「卡面同色系提亮 12%」的渐变，上下都收得住，远看只是轮廓清楚一点。
    rim_top = tuple(min(255, int(c * 1.13) + 4) for c in GRAD_TOP)
    rim_bot = tuple(min(255, int(c * 1.13) + 4) for c in GRAD_BOT)
    im.paste(_vgrad(w - 2, h - 2, rim_top, rim_bot), (1, 1),
             _mask(w - 2, h - 2, radius - 1))

    # 卡面：纵向渐变（顶部略亮、底部略深），比纯色更有质感
    im.paste(_vgrad(w - 4, h - 4, GRAD_TOP, GRAD_BOT), (2, 2),
             _mask(w - 4, h - 4, radius - 2))

    s = scale
    # 独立图标区：参考图抠出的图标素材（自带底色圆与动感线），不再画竖分隔线。
    icon_sz = int(round(46 * s))
    ix = int(round(ICON_PAD * s))
    iy = (h - icon_sz) // 2
    im.paste(_icon(kind, icon_sz), (ix, iy), _icon(kind, icon_sz))

    # 进度条底槽（填充由每层帧单独画，才能跟着倒计时缩短）
    # 增强提醒没有倒计时，底槽也别画，否则像一条空着的进度条
    if bar:
        by = h - int(round(11 * s))
        # 高度取 4 的倍数：Pillow 的 rounded_rectangle 在「高 3、圆角 1」
        # 这种尺寸上会算出负高度直接报错，3px 和 4px 肉眼也没区别
        bh = max(4, int(round(4 * s)))
        d.rounded_rectangle([int(round(14 * s)), by, w - int(round(14 * s)), by + bh],
                            radius=bh // 2, fill=BAR_TRACK)
    return im


class ToastManager(object):
    def __init__(self, root, cfg_getter, on_move=None):
        self.root = root
        self.cfg = cfg_getter
        self.on_move = on_move      # 拖动结束后回调，用来记住自定义位置
        self.current = None

    def show(self, title, sub, kind="short", seconds=None, on_snooze=None,
             sticky=False):
        """sticky=True 的「增强提醒」不会自己消失，必须点一下才关。"""
        # 先关掉上一条：任何时刻屏幕上最多一张提醒，避免连续弹好几个。
        self.close()
        cfg = self.cfg()
        if seconds is None:
            seconds = cfg.get("toast_seconds", 8)
        self.current = Toast(self.root, title, sub, kind, float(seconds), on_snooze,
                             position=cfg.get("toast_position", "topright"),
                             hover_pause=cfg.get("hover_pause", True),
                             sticky=sticky,
                             pos_xy=(cfg.get("toast_x", -1),
                                     cfg.get("toast_y", -1)),
                             on_move=self.on_move,
                             on_close=self._on_closed)

    def _on_closed(self, toast):
        """自动消失 / 点掉之后要把引用清掉，否则一直攥着一个死窗口。"""
        if self.current is toast:
            self.current = None

    def close(self):
        t = self.current
        self.current = None
        if t is not None:
            try:
                t.destroy()
            except Exception:
                pass


class Toast(object):
    def __init__(self, root, title, sub, kind, seconds, on_snooze,
                 position="topright", hover_pause=True, sticky=False,
                 pos_xy=(-1, -1), on_move=None, on_close=None):
        self.root = root
        self.kind = kind
        self.hover_pause = hover_pause
        self.sticky = sticky       # 增强提醒：不自动消失、不走进度条
        self.alive = True
        self.on_close = on_close   # 关掉后通知 Manager 清引用
        self.hover = False
        self.total = max(1.0, seconds)
        self.remain = self.total
        self.on_snooze = on_snooze
        self._after = []
        self._ticks = 0
        self.scale = max(1.0, winapi.dpi_scale())
        # 自定义位置：可以在桌面上随意拖动，松手 3 秒后记下来
        self.draggable = (position == "custom")
        self.on_move = on_move
        self._drag = False
        self._btn_boxes = []

        fam = i18n.font()
        t_px = max(11, int(round(16 * self.scale)))   # 标题加粗放大，层级清楚
        s_px = max(9, int(round(11 * self.scale)))
        f_title = (fam, -t_px, "bold")
        f_sub = (fam, -s_px)
        f_btn = (fam, -max(10, int(round(11 * self.scale))))

        # 有稍后回调 -> 按等级显示主次按钮；否则是纯信息提示，只给「知道了」。
        spec = BUTTONS.get(kind, BUTTONS["short"]) if on_snooze else INFO_BUTTONS
        btn_labels = [i18n.t(key) for key, _act, _style in spec]

        self.w = self._fit_width(fam, t_px, s_px, f_btn, title, sub, btn_labels)
        self.h = int(BASE_H * self.scale)
        self.radius = int(14 * self.scale)

        prev_fg = winapi.foreground()      # 记住现在谁在前台，一会儿还给它
        win = tk.Toplevel(root)
        win.withdraw()
        win.overrideredirect(True)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass
        try:
            win.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        win.attributes("-alpha", 0.0)
        win.configure(bg=KEY)

        self.canvas = tk.Canvas(win, width=self.w, height=self.h, bg=KEY,
                                highlightthickness=0, bd=0)
        self.canvas.pack()

        accent = ACCENT.get(kind, ACCENT["short"])
        self._bg = ImageTk.PhotoImage(
            _render_card(self.w, self.h, self.radius, accent, self.scale, kind,
                         bar=not sticky))
        self.canvas.create_image(0, 0, anchor="nw", image=self._bg)

        pad = int(TEXT_PAD * self.scale)
        self.canvas.create_text(pad, int(11 * self.scale), anchor="nw", text=title,
                                fill=TITLE_FG, font=f_title)
        self.canvas.create_text(pad, int(37 * self.scale), anchor="nw", text=sub,
                                fill=SUB_FG, font=f_sub)

        # 进度条：每帧重画一条带圆角的渐变，宽度随剩余时间缩短。
        # 增强提醒不会自己消失，画进度条反而误导，所以干脆不画。
        s = self.scale
        self.bar = None
        if not sticky:
            self.bar_x0 = int(round(14 * s))
            self.bar_x1 = self.w - int(round(14 * s))
            self.bar_y = self.h - int(round(11 * s))
            self.bar_h = max(2, int(round(3 * s)))
            self._bar_photo = self._bar_image(self.bar_x1 - self.bar_x0)
            self.bar = self.canvas.create_image(self.bar_x0, self.bar_y,
                                                anchor="nw", image=self._bar_photo)

        # 按钮：主按钮蓝胶囊，次按钮低调胶囊，都从右往左排布。
        # 尺寸是小一号的（高 26 / 左右各留 20）：「知道了」三个字不需要一个
        # 跟卡片一样厚的按钮，小一点才像系统通知里的动作按钮。
        self._buttons = []
        by = self.h // 2
        cap_h = int(26 * s)
        gap = int(8 * s)
        margin = int(14 * s)
        btn_bg = _grad_color(by, self.h)
        widths = []
        try:
            fb = tkfont.Font(root=self.root, family=fam,
                             size=-max(10, int(round(11 * s))))
        except Exception:
            fb = None
        for label in btn_labels:
            tw = fb.measure(label) if fb else int(48 * s)
            widths.append(max(int(60 * s), tw + int(20 * s)))
        total_w = sum(widths) + gap * (len(widths) - 1)
        bx = self.w - margin - total_w
        for (key, action, style), label, bw in zip(spec, btn_labels, widths):
            normal = BTN_MAIN_BG if style == "main" else BTN_SUB_BG
            hot = BTN_MAIN_BG_HOVER if style == "main" else BTN_SUB_BG_HOVER
            fg = BTN_MAIN_FG if style == "main" else BTN_SUB_FG
            fg_hot = BTN_MAIN_FG if style == "main" else BTN_SUB_FG_HOVER
            outline = None if style == "main" else BORDER
            img_n = ImageTk.PhotoImage(_capsule(bw, cap_h, normal, btn_bg, outline))
            img_h = ImageTk.PhotoImage(_capsule(bw, cap_h, hot, btn_bg, outline))
            img_id = self.canvas.create_image(bx, by - cap_h // 2, anchor="nw",
                                              image=img_n)
            txt_id = self.canvas.create_text(bx + bw // 2, by, text=label,
                                             fill=fg, font=f_btn)
            self._btn_boxes.append((bx, by - cap_h // 2,
                                    bx + bw, by + cap_h // 2))
            self._buttons.append((img_id, txt_id, img_n, img_h, fg, fg_hot, action))
            for tag in (img_id, txt_id):
                self.canvas.tag_bind(tag, "<Enter>",
                                     lambda e, ii=img_id, ti=txt_id, ih=img_h, fh=fg_hot:
                                     (self.canvas.itemconfigure(ii, image=ih),
                                      self.canvas.itemconfigure(ti, fill=fh)))
                self.canvas.tag_bind(tag, "<Leave>",
                                     lambda e, ii=img_id, ti=txt_id, inn=img_n, fn=fg:
                                     (self.canvas.itemconfigure(ii, image=inn),
                                      self.canvas.itemconfigure(ti, fill=fn)))
                self.canvas.tag_bind(tag, "<Button-1>",
                                     lambda e, a=action: self._act(a))
            bx += bw + gap

        self.canvas.bind("<Enter>", lambda e: setattr(self, "hover", True))
        self.canvas.bind("<Leave>", lambda e: setattr(self, "hover", False))
        if self.draggable:
            # 自定义位置：按住卡片空白处就能拖，按钮区域不参与拖动
            self.canvas.bind("<ButtonPress-1>", self._drag_start)
            self.canvas.bind("<B1-Motion>", self._drag_move)
            self.canvas.bind("<ButtonRelease-1>", self._drag_end)
            self.canvas.bind("<Motion>", self._drag_cursor)

        # 定位：默认右上；右下可选；自定义则回到上次拖到的位置
        margin = int(16 * s)
        if self.draggable and pos_xy and pos_xy[0] >= 0 and pos_xy[1] >= 0:
            self.final_x, self.final_y = winapi.clamp_to_screen(
                int(pos_xy[0]), int(pos_xy[1]), self.w, self.h)
        else:
            left, top, right, bottom = winapi.workarea_at_cursor()
            self.final_x = right - self.w - margin
            if not self.draggable and position == "bottomright":
                self.final_y = bottom - self.h - margin
            else:
                self.final_y = top + margin
        self.slide_px = int(SLIDE_IN * s)
        win.geometry("%dx%d+%d+%d" % (self.w, self.h,
                                      self.final_x + self.slide_px, self.final_y))
        win.update_idletasks()

        self.win = win
        hwnd = winapi.toplevel_hwnd(win)
        self.hwnd = hwnd
        winapi.make_no_activate(hwnd)   # 映射前先加样式，才不会闪一下抢走焦点
        win.deiconify()
        winapi.make_no_activate(hwnd)
        winapi.show_no_activate(hwnd)
        win.update_idletasks()
        winapi.restore_foreground(prev_fg)

        self._fade_in()
        if not sticky:
            self._tick()

    # ---------- 内部 ----------
    def _fit_width(self, fam, t_px, s_px, f_btn, title, sub, btn_labels):
        """按真实文字宽度算卡片宽度：中文窄、英文长，写死就会挤或留白太多。"""
        s = self.scale
        try:
            ft = tkfont.Font(root=self.root, family=fam, size=-t_px, weight="bold")
            fs = tkfont.Font(root=self.root, family=fam, size=-s_px)
            text_w = max(ft.measure(title), fs.measure(sub))
            btn_w = sum(max(int(60 * s), fs.measure(label) + int(20 * s))
                        for label in btn_labels)
        except Exception:
            text_w, btn_w = int(240 * s), int(150 * s)
        btn_w += int(8 * s) * max(0, len(btn_labels) - 1)
        need = int(TEXT_PAD * s) + text_w + int(20 * s) + btn_w + int(16 * s)
        return int(max(BASE_W * s, min(need, MAX_W * s)))

    def _bar_image(self, filled_w):
        """一段圆角渐变填充条；背景用卡片该高度的底色，叠在底槽上不会漏边。"""
        w = max(1, int(filled_w))
        h = self.bar_h
        im = Image.new("RGB", (w, h), _grad_color(self.bar_y, self.h))
        grad = Image.new("RGB", (w, h))
        dp = grad.load()
        for x in range(w):
            t = x / float(max(1, w - 1))
            c = tuple(int(BAR_C0[i] + (BAR_C1[i] - BAR_C0[i]) * t) for i in range(3))
            for y in range(h):
                dp[x, y] = c
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, w - 1, h - 1], radius=h // 2, fill=255)
        im.paste(grad, (0, 0), mask)
        return ImageTk.PhotoImage(im)

    def _act(self, action):
        if action == "snooze":
            self._snooze()
        else:
            self.destroy()

    # ---------- 拖动（自定义位置） ----------
    def _over_button(self, x, y):
        for x0, y0, x1, y1 in self._btn_boxes:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return True
        return False

    def _drag_cursor(self, e):
        try:
            self.canvas.configure(cursor="" if self._over_button(e.x, e.y)
                                  else "fleur")
        except tk.TclError:
            pass

    def _drag_start(self, e):
        if self._over_button(e.x, e.y):
            return
        self._drag = True
        # 拖的时候倒计时必须先停住，否则松手前卡片就自己消失了
        self._drag_dx = e.x_root - self.win.winfo_x()
        self._drag_dy = e.y_root - self.win.winfo_y()
        self._drag_from = (self.final_x, self.final_y)
        # 滑入动画还在跑的话会一直改 geometry，和拖动打架；
        # 一旦开始拖就把滑入距离归零，动画只保留淡入淡出。
        self.slide_px = 0

    def _drag_move(self, e):
        if not self._drag:
            return
        x = e.x_root - self._drag_dx
        y = e.y_root - self._drag_dy
        self.final_x, self.final_y = x, y
        try:
            self.win.geometry("%dx%d+%d+%d" % (self.w, self.h, x, y))
        except tk.TclError:
            pass

    def _drag_end(self, e):
        if not self._drag:
            return
        self._drag = False
        # 用记录下来的目标位置，不用 winfo_x：geometry() 是异步生效的，
        # 松手那一瞬间 winfo 还可能是旧值，存下去就会存成拖动前的位置。
        x, y = self.final_x, self.final_y
        if (x, y) == getattr(self, "_drag_from", (x, y)):
            return          # 只是点了一下、没真的挪，不必写盘
        # 松手后别急着写盘：用户可能还要再挪一下。停 3 秒没再动才记下来。
        if self.on_move:
            try:
                self.root.after(3000, lambda: self._save_pos(x, y))
            except tk.TclError:
                pass

    def _save_pos(self, x, y):
        if not self.on_move:
            return
        try:
            # 带上卡片尺寸，调用方才能把它完整夹回屏幕内
            self.on_move(int(x), int(y), self.w, self.h)
        except Exception:
            pass

    def _snooze(self):
        cb = self.on_snooze
        kind = self.kind
        self.destroy()
        if cb:
            try:
                cb(kind)
            except TypeError:
                cb()

    def _schedule(self, ms, fn):
        if not self.alive:
            return
        try:
            self._after.append(self.win.after(ms, fn))
        except tk.TclError:
            pass

    def _fade_in(self, step=0, steps=8):
        if not self.alive:
            return
        frac = step / float(steps)
        try:
            self.win.attributes("-alpha", TARGET_ALPHA * frac)
            # 从右侧轻微滑入，配合淡入；不改最终落点。
            x = self.final_x + int(self.slide_px * (1 - frac))
            self.win.geometry("%dx%d+%d+%d" % (self.w, self.h, x, self.final_y))
        except tk.TclError:
            pass
        if step < steps:
            self._schedule(18, lambda: self._fade_in(step + 1, steps))
        elif self.sticky:
            self._schedule(200, self._keep_top)
        else:
            self._schedule(100, self._tick_countdown)

    def _keep_top(self):
        """增强提醒：不倒数，只负责别被别人压下去，等用户来点「知道了」。"""
        if not self.alive:
            return
        try:
            winapi.show_no_activate(self.hwnd)
        except Exception:
            pass
        self._schedule(400, self._keep_top)

    def _tick(self):
        """倒计时驱动：每 100ms 走一步，悬停时停住。"""
        self._schedule(100, self._tick_countdown)

    def _tick_countdown(self):
        if not self.alive:
            return
        if self.bar is None:        # 增强提醒没有进度条，也不该被倒数
            return
        if not ((self.hover or self._drag) and self.hover_pause):
            self.remain -= 0.1
        # 有些全屏软件（监控/播放器）自己也置顶，会反复把自己压上来，
        # 所以提醒窗存活期间每隔约 400ms 重新抢一次最上层，直到它消失。
        self._ticks += 1
        if self._ticks % 4 == 0:
            winapi.show_no_activate(self.hwnd)
        frac = max(0.0, min(1.0, self.remain / self.total))
        filled = int((self.bar_x1 - self.bar_x0) * frac)
        try:
            self._bar_photo = self._bar_image(filled)
            self.canvas.itemconfigure(self.bar, image=self._bar_photo)
        except tk.TclError:
            return
        if self.remain <= 0:
            self._fade_out()
        else:
            self._schedule(100, self._tick_countdown)

    def _fade_out(self, step=6):
        if not self.alive:
            return
        try:
            self.win.attributes("-alpha", TARGET_ALPHA * (step / 6.0))
            # 退出时轻轻往右滑一点，平滑收起
            x = self.final_x + int(self.slide_px * (1 - step / 6.0))
            self.win.geometry("%dx%d+%d+%d" % (self.w, self.h, x, self.final_y))
        except tk.TclError:
            pass
        if step > 0:
            self._schedule(16, lambda: self._fade_out(step - 1))
        else:
            self.destroy()

    def destroy(self):
        self.alive = False
        for aid in self._after:
            try:
                self.win.after_cancel(aid)
            except Exception:
                pass
        self._after = []
        try:
            self.win.destroy()
        except Exception:
            pass
        cb = self.on_close
        self.on_close = None
        if cb:
            try:
                cb(self)
            except Exception:
                pass
