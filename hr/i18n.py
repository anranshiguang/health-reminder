# -*- coding: utf-8 -*-
"""界面文案多语言。

设计：
  * 默认「跟随系统」——中文 Windows 显示中文，其他语言一律英文。
    这样第一次打开不需要问用户「你要什么语言」，少一次打扰。
  * 用户可以在设置里手动指定中文 / English，选完立即生效。
  * 所有界面文字都走 t("key")，代码里不允许再出现硬编码中文。
"""
import locale

AUTO, ZH, EN = "auto", "zh", "en"
CHOICES = (AUTO, ZH, EN)

ZH_TABLE = {
    # ---- 提醒弹窗 ----
    "toast.skip": "跳过",
    "toast.snooze": "稍后 5 分钟",
    "toast.got_it": "知道了",
    "toast.later": "稍后",
    "app.short_title": "休息一下吧",
    "app.short_sub": "已经坐了 10 分钟，起来活动活动～",
    "app.snooze_sub": "5 分钟到了，真的起来动一下吧",
    "app.long_title": "该起来运动一下了",
    "app.long_sub": "站起来接杯水 · 起来活动 1 分钟",
    "app.water_title": "记得喝水哦",
    "app.water_sub": "每小时喝水，保持身体健康",
    "app.custom_title": "该休息一下了",
    "app.custom_sub": "站起来走走，喝口水吧",
    "app.long_sub_min": "站起来活动 %d 分钟",

    # ---- 设置窗口：导航与卡片 ----
    "nav.reminders": "提醒设置",
    "nav.more": "更多设置",
    "nav.about": "关于我们",
    "set.subtitle": "健康提醒 · 设置",
    "card.rest": "休息提醒",
    "card.rest.desc": "长时间久坐，记得起来活动一下",
    "card.sport": "运动提醒",
    "card.sport.desc": "每隔一段时间，建议起来活动一下",
    "card.water": "喝水提醒",
    "card.water.desc": "定时喝水，保持身体健康",
    "card.custom": "自定义提醒",
    "card.custom.desc": "写一句自己的话，按你的节奏提醒你",
    "set.custom_title": "提醒标题",
    "set.custom_body": "提醒内容",
    "set.custom_title_ph": "例如：站起来走一走",
    "set.custom_body_ph": "想对自己说的话，会显示在提示条上",
    "set.custom_type": "提醒类型",
    "type.normal": "普通提醒（10 秒后消失）",
    "type.strong": "增强提醒（点确认才关闭）",
    "set.enabled": "开启提醒",
    "set.interval": "提醒间隔",
    "set.minutes": "分钟",
    "set.method": "提醒方式",
    "set.activity": "活动时长",
    "set.notify": "通知样式",
    "set.status_label": "状态",
    "set.duration": "提示窗停留",
    "set.seconds": "秒",
    "set.volume": "音量",
    "set.sound_enable": "播放提示音",
    "set.sound_choice": "音色",
    "snd.chime": "清脆提示音",
    "snd.bell": "柔和铃声",
    "snd.soft": "轻柔叮咚",
    "snd.tick": "轻点声",
    "set.hover_pause": "鼠标悬停时暂停倒计时",
    "set.position": "提示窗位置",
    "pos.topright": "右上角",
    "pos.bottomright": "右下角",
    "pos.custom": "自定义（可拖动）",
    "set.advanced": "高级设置",
    "set.advanced_desc": "开机自启、专注助手检测和界面语言",
    "set.other": "其他",
    "set.config_folder": "配置文件夹",
    "set.config_folder_desc": "设置和日志都保存在这个文件夹里",
    "btn.open": "打开",
    "btn.preview": "预览",
    "set.active_period": "生效时段",
    "set.active_dnd": "生效时段与免打扰",
    "set.period_label": "提醒时段",
    "set.dnd_period": "免打扰时间",
    "set.lunch_dnd": "午休免打扰",
    "set.night_dnd": "夜间免打扰",
    "set.workdays": "工作日",
    "set.idle_detect": "空闲检测",
    "set.idle_detect_desc": "人离开电脑超过这么久，久坐计时就重新算",
    "set.system": "系统集成",
    "set.autostart": "开机自动启动",
    "set.autostart_desc": "开机后自动运行健康提醒",
    "set.dnd": "Windows 专注助手检测",
    "set.dnd_short": "专注助手检测",
    "msg.saved": "设置已保存",
    "msg.reset_confirm": "确定要恢复默认设置吗？\n你当前的设置会被覆盖。",

    # ---- 计时状态（托盘 tooltip / 设置窗口顶部） ----
    "reason.paused": "已暂停",
    "reason.starting": "刚启动，稍后开始",
    "reason.locked": "锁屏中",
    "reason.offhours": "非生效时段",
    "reason.lunch": "午休免打扰",
    "reason.away": "离开座位",
    "reason.dnd": "系统勿扰中",
    "reason.focus": "专注中",
    "reason.normal": "正常计时",

    # ---- 托盘菜单 ----
    "menu.test": "立即测试提醒",
    "menu.pause": "暂停提醒",
    "menu.resume": "恢复提醒",
    "menu.focus": "专注 1 小时（不打扰）",
    "menu.focus_left": "结束专注（剩 %d 分）",
    "menu.autostart": "开机自启",
    "menu.settings": "设置…",
    "menu.config_folder": "打开配置文件位置",
    "menu.about": "关于",
    "menu.quit": "退出",

    # ---- 托盘悬停提示 ----
    "tip.paused": "健康提醒 · 已暂停",
    "tip.focus": "健康提醒 · 专注中，剩 %d 分",
    # 托盘菜单顶部那行「状态胶囊」：不带「健康提醒 ·」前缀。
    # 菜单本身就在这个程序里，重复一遍名字只会把这行撑长、把卡片撑宽。
    "mstat.paused": "已暂停",
    "mstat.focus": "专注中",
    "mstat.soon": "稍后开始计时",
    "mstat.in_min": "%d 分钟后",
    "mstat.left": "还剩 %d 分",
    "tip.soon": "健康提醒 · 稍后开始计时",
    "tip.reason": "健康提醒 · %s",
    "tip.next": "距下次提醒 %d 分 %d 秒",
    "tip.until_active": "距下次提醒 %d 小时（%s）",
    "tip.until_active_min": "距下次提醒 %d 分钟（%s）",
    "tip.today_at": "今天 %s",
    "tip.tomorrow_at": "明天 %s",
    "tip.weekday_at": "周%s %s",
    "tip.lunch_until": "午休中，%s 继续",

    # ---- 设置窗口里的状态行 ----
    "status.paused": "状态：已暂停提醒（托盘菜单里可以恢复）",
    "status.focus": "状态：专注中，剩 %d 分",
    "status.idle": "状态：%s，暂不计时",
    "status.normal": "状态：%s · 距下次提醒 %d 分 %d 秒",

    # ---- 各种小提示（都是同一个弹窗） ----
    "info.startup_title": "已随开机启动",
    "info.startup_sub": "30 秒后开始计时",
    "info.firstrun_title": "已经开始计时啦",
    "info.firstrun_sub": "图标在右下角托盘，右键有菜单",
    "info.paused_title": "已暂停提醒",
    "info.paused_sub": "托盘右键可以随时恢复",
    "info.resumed_title": "已恢复提醒",
    "info.resumed_sub": "继续帮你盯着坐姿",
    "info.focus_end_title": "专注结束",
    "info.focus_end_sub": "恢复正常提醒",
    "info.focus_start_title": "专注 1 小时",
    "info.focus_start_sub": "这 1 小时不打扰你，结束后提醒一次",
    "info.autostart_fail_title": "设置失败",
    "info.autostart_fail_sub": "写注册表被拒绝了",
    "info.autostart_on_title": "开机自启已开启",
    "info.autostart_on_sub": "下次开机生效（延迟 30 秒启动）",
    "info.autostart_off_title": "开机自启已关闭",
    "info.autostart_off_sub": "重启后不再自动运行",
    "info.save_fail_title": "配置没保存上",
    "info.save_fail_sub": "文件夹可能是只读的",
    "info.lang_title": "界面语言已切换",
    "info.lang_sub": "重新打开设置就能看到",
    "dup.title": "已经在运行啦",
    "dup.sub": "看右下角托盘图标，右键有菜单",

    # ---- 设置窗口 ----
    "set.title": "健康提醒 · 设置",
    "set.status_dash": "—",
    "group.rhythm": " 提醒节奏 ",
    "set.every": "每隔",
    "set.min_short": "分钟提醒「动一下」",
    "set.min_long": "分钟提醒起来活动",
    "set.rhythm_hint": "长间隔请填短间隔的整数倍（如 10 / 30）",
    "set.rhythm_note": "长间隔需为短间隔的整数倍",
    "set.water": "喝水提醒",
    "set.water_min": "分钟喝一次水",
    "group.toast": " 提示窗 ",
    "set.stay": "停留",
    "set.seconds_auto": "秒后自动消失",
    "set.toast_hint": "鼠标移到提示窗上倒计时会暂停，方便点「稍后」",
    "set.sound": "提醒时播放轻微提示音",
    "group.hours": " 生效时间 ",
    "set.active_range": "生效时段",
    "set.to": "至",
    "set.lunch": "午休免打扰",
    "set.workdays": "工作日",
    "set.hours_hint": "时段写成 09:00–18:00；填 22:00–06:00 表示跨夜",
    "set.hours_note": "09:00–18:00，跨夜写 22:00–06:00",
    "group.sitting": " 久坐判定 ",
    "set.idle": "空闲超过",
    "set.idle_min": "分钟不计入久坐时间",
    "set.idle_hint": "离开座位、锁屏、休眠时都不计时，回来重新累计",
    "group.system": " 系统集成 ",
    "set.dnd": "系统开启「勿扰 / 专注助手」时不弹提醒",
    "set.dnd_hint": "Win10 1803 及以上、Win11 都支持；默认关闭（全屏也照弹）",
    "group.lang": " 界面语言 ",
    "set.lang_label": "语言 Language",
    "set.enable_hint": "先打开开关 →",
    "lang.auto": "跟随系统",
    "lang.zh": "中文",
    "lang.en": "English",
    "set.lang_hint": "选完立即生效；设置窗口重开一次就能看到新语言",
    "btn.reset": "恢复默认",
    "btn.save": "保存",
    "btn.cancel": "取消",

    # ---- 校验提示 ----
    "msg.title": "填得不太对",
    "msg.num": "「%s」请填数字",
    "msg.range": "「%s」需在 %d ~ %d 之间",
    "msg.no_workday": "至少要选一个工作日",
    "msg.hhmm": "「%s」请用 09:00 这种格式",
    "msg.same_time": "生效开始和结束不能是同一时刻",
    "msg.multiple": "长提醒间隔要是短提醒间隔的整数倍\n比如短 10 分钟 / 长 30 分钟",
    "field.water": "喝水间隔",
    "field.custom": "自定义提醒间隔",
    "field.short": "短提醒间隔",
    "field.long": "长提醒间隔",
    "field.toast": "弹窗停留",
    "field.idle": "空闲判定",
    "field.active_start": "生效开始",
    "field.active_end": "生效结束",
    "field.lunch_start": "午休开始",
    "field.lunch_end": "午休结束",

    # ---- 关于 ----
    "about.title": "关于 健康提醒",
    "about.name": "健康提醒",
    "about.version": "版本 %s",
    "about.desc": "一个安静的久坐提醒小工具。\n无账号、不联网、不收集任何数据。\n配置和日志只存在本机。",
    "about.care": "嘿，亲爱的你，屏幕盯太久啦\n\n现在，请把双手从键盘上拿开，做个深呼吸，站起来伸个大大的懒腰。再喝上一口温热的水，就完美了。",
    "about.repo": "开源地址",
    "btn.config_folder": "配置文件夹",
    "btn.quit": "退出程序",
    "btn.close": "关闭",

    # ---- 命令行 ----
    "cli.version": "健康提醒 v%s",
    "cli.icon_saved": "图标已生成",
    "cli.icon_usage": "用法：main.py --make-icon 输出路径.ico",

    # ---- 星期 ----
    "day.1": "一", "day.2": "二", "day.3": "三", "day.4": "四",
    "day.5": "五", "day.6": "六", "day.7": "日",
}

EN_TABLE = {
    "toast.skip": "Skip",
    "toast.snooze": "Snooze 5 min",
    "toast.got_it": "Got it",
    "toast.later": "Later",
    "app.short_title": "Take a short break",
    "app.short_sub": "You've been sitting for 10 minutes — get up and move a bit",
    "app.snooze_sub": "Your 5 minutes are up — really get up and move",
    "app.long_title": "Time to get up and move",
    "app.long_sub": "Stand up, grab a glass of water · Move around for a minute",
    "app.water_title": "Time for some water",
    "app.water_sub": "A glass of water every hour keeps you healthy",
    "app.custom_title": "Time for a short break",
    "app.custom_sub": "Stand up, walk a little, have some water",
    "app.long_sub_min": "Stand up and move for %d min",

    "nav.reminders": "Reminders",
    "nav.more": "More",
    "nav.about": "About",
    "set.subtitle": "Health Reminder · Settings",
    "card.rest": "Break reminder",
    "card.rest.desc": "Sitting too long? Time to get up and move",
    "card.sport": "Move reminder",
    "card.sport.desc": "Every so often, get up and stretch a bit",
    "card.water": "Water reminder",
    "card.water.desc": "Drink water regularly to stay healthy",
    "card.custom": "Custom reminder",
    "card.custom.desc": "Write your own message, on your own rhythm",
    "set.custom_title": "Title",
    "set.custom_body": "Message",
    "set.custom_title_ph": "e.g. Get up and walk",
    "set.custom_body_ph": "Your own words — shown on the reminder card",
    "set.custom_type": "Type",
    "type.normal": "Normal (fades in 10s)",
    "type.strong": "Sticky (needs a click)",
    "set.enabled": "Enable reminder",
    "set.interval": "Interval",
    "set.minutes": "min",
    "set.method": "Activity",
    "set.activity": "Duration",
    "set.notify": "Notifications",
    "set.advanced": "Advanced",
    "set.status_label": "Status",
    "set.duration": "Show for",
    "set.seconds": "sec",
    "set.volume": "Volume",
    "set.sound_enable": "Play sound",
    "set.sound_choice": "Sound",
    "snd.chime": "Chime",
    "snd.bell": "Soft bell",
    "snd.soft": "Gentle ding",
    "snd.tick": "Light tick",
    "set.hover_pause": "Pause countdown on hover",
    "set.position": "Popup position",
    "pos.topright": "Top right",
    "pos.bottomright": "Bottom right",
    "pos.custom": "Custom (drag it)",
    "set.advanced_desc": "Start with Windows, Focus Assist and language",
    "set.other": "Other",
    "set.config_folder": "Config folder",
    "set.config_folder_desc": "Settings and logs live in this folder",
    "btn.open": "Open",
    "btn.preview": "Preview",
    "set.active_period": "Active hours",
    "set.active_dnd": "Active hours & quiet time",
    "set.period_label": "Hours",
    "set.dnd_period": "Do not disturb",
    "set.lunch_dnd": "Lunch break",
    "set.night_dnd": "Night hours",
    "set.workdays": "Workdays",
    "set.idle_detect": "Idle detection",
    "set.idle_detect_desc": "Away longer than this: sitting time restarts",
    "set.system": "System",
    "set.autostart": "Start with Windows",
    "set.autostart_desc": "Run automatically at startup",
    "set.dnd": "Detect Windows Focus Assist",
    "set.dnd_short": "Focus Assist",
    "msg.saved": "Settings saved",
    "msg.reset_confirm": "Restore default settings?\nYour current settings will be overwritten.",

    "reason.paused": "Paused",
    "reason.starting": "Starting soon",
    "reason.locked": "Screen locked",
    "reason.offhours": "Outside active hours",
    "reason.lunch": "Lunch break",
    "reason.away": "Away from desk",
    "reason.dnd": "Do Not Disturb",
    "reason.focus": "Focus mode",
    "reason.normal": "Counting",

    "menu.test": "Test the reminder",
    "menu.pause": "Pause reminders",
    "menu.resume": "Resume reminders",
    "menu.focus": "Focus for 1 hour",
    "menu.focus_left": "End focus (%d min left)",
    "menu.autostart": "Start with Windows",
    "menu.settings": "Settings…",
    "menu.config_folder": "Open config folder",
    "menu.about": "About",
    "menu.quit": "Quit",

    "tip.paused": "Health Reminder — paused",
    "tip.focus": "Health Reminder — focus, %d min left",
    "mstat.paused": "Paused",
    "mstat.focus": "Focus mode",
    "mstat.soon": "Starting soon",
    "mstat.in_min": "in %d min",
    "mstat.left": "%d min left",
    "tip.soon": "Health Reminder — starting soon",
    "tip.reason": "Health Reminder — %s",
    "tip.next": "Next reminder in %d min %d s",
    "tip.until_active": "Next reminder in %d h (%s)",
    "tip.until_active_min": "Next reminder in %d min (%s)",
    "tip.today_at": "today %s",
    "tip.tomorrow_at": "tomorrow %s",
    "tip.weekday_at": "%s %s",
    "tip.lunch_until": "Lunch break, back at %s",

    "status.paused": "Status: paused (resume from the tray menu)",
    "status.focus": "Status: focus mode, %d min left",
    "status.idle": "Status: %s · not counting",
    "status.normal": "Status: %s · next in %d min %d s",

    "info.startup_title": "Started with Windows",
    "info.startup_sub": "Counting starts in 30 seconds",
    "info.firstrun_title": "Counting has started",
    "info.firstrun_sub": "Icon is in the bottom-right tray — right-click for the menu",
    "info.paused_title": "Reminders paused",
    "info.paused_sub": "Right-click the tray icon to resume",
    "info.resumed_title": "Reminders resumed",
    "info.resumed_sub": "Back to watching your posture",
    "info.focus_end_title": "Focus ended",
    "info.focus_end_sub": "Normal reminders are back",
    "info.focus_start_title": "Focus for 1 hour",
    "info.focus_start_sub": "Quiet for an hour — one reminder when it ends",
    "info.autostart_fail_title": "Couldn't change it",
    "info.autostart_fail_sub": "Access to the registry was denied",
    "info.autostart_on_title": "Start with Windows: on",
    "info.autostart_on_sub": "Takes effect at the next boot (30s delay)",
    "info.autostart_off_title": "Start with Windows: off",
    "info.autostart_off_sub": "It won't auto-start after a reboot",
    "info.save_fail_title": "Settings weren't saved",
    "info.save_fail_sub": "The folder may be read-only",
    "info.lang_title": "Language changed",
    "info.lang_sub": "Reopen Settings to see it in the new language",
    "dup.title": "Already running",
    "dup.sub": "Look for the tray icon in the bottom-right corner",

    "set.title": "Health Reminder · Settings",
    "set.status_dash": "—",
    "group.rhythm": " Reminders ",
    "set.every": "Every",
    "set.min_short": " min: nudge me to move",
    "set.min_long": " min: stand up and move",
    "set.rhythm_hint": "Keep the long interval a multiple of the short one (e.g. 10 and 30)",
    "set.rhythm_note": "Long = multiple of short",
    "set.water": "Water reminder",
    "set.water_min": " min between drinks",
    "group.toast": " Popup ",
    "set.stay": "Show for",
    "set.seconds_auto": " s, then fade out",
    "set.toast_hint": "Hover over the popup to pause the countdown, so you can hit Snooze",
    "set.sound": "Play a soft sound",
    "group.hours": " Active hours ",
    "set.active_range": "Active hours",
    "set.to": "to",
    "set.lunch": "Skip lunch",
    "set.workdays": "Workdays",
    "set.hours_hint": "Write times as 09:00–18:00; 22:00–06:00 runs overnight",
    "set.hours_note": "09:00–18:00, overnight e.g. 22:00–06:00",
    "group.sitting": " Idle detection ",
    "set.idle": "Idle for more than",
    "set.idle_min": " min: stop counting",
    "set.idle_hint": "No counting while you're away, locked or asleep — it restarts when you're back",
    "group.system": " System ",
    "set.dnd": "Stay quiet while Windows Do Not Disturb is on",
    "set.dnd_hint": "Works on Win10 1803+ and Win11. Off by default — full-screen apps still get reminders",
    "group.lang": " Language ",
    "set.lang_label": "Language",
    "set.enable_hint": "Turn this on first →",
    "lang.auto": "Follow system",
    "lang.zh": "中文",
    "lang.en": "English",
    "set.lang_hint": "Applied right away; reopen Settings to see it",
    "btn.reset": "Defaults",
    "btn.save": "Save",
    "btn.cancel": "Cancel",

    "msg.title": "Please check these",
    "msg.num": "%s must be a number",
    "msg.range": "%s must be between %d and %d",
    "msg.no_workday": "Pick at least one workday",
    "msg.hhmm": "%s must look like 09:00",
    "msg.same_time": "Start and end can't be the same time",
    "msg.multiple": "The long interval must be a multiple of the short one\ne.g. short 10 min, long 30 min",
    "field.water": "Water interval",
    "field.custom": "Custom interval",
    "field.short": "Short interval",
    "field.long": "Long interval",
    "field.toast": "Popup duration",
    "field.idle": "Idle threshold",
    "field.active_start": "Active start",
    "field.active_end": "Active end",
    "field.lunch_start": "Lunch start",
    "field.lunch_end": "Lunch end",

    "about.title": "About Health Reminder",
    "about.name": "Health Reminder",
    "about.version": "Version %s",
    "about.desc": "A quiet break reminder for Windows.\nNo account, no network, no tracking.\nSettings and logs stay on this machine.",
    "about.care": "Hey, you — your eyes have been on this screen far too long.\n\nNow take your hands off the keyboard, take a deep breath, stand up and stretch. Then sip some warm water. Perfect.",
    "about.repo": "Source code",
    "btn.config_folder": "Config folder",
    "btn.quit": "Quit",
    "btn.close": "Close",

    "cli.version": "Health Reminder v%s",
    "cli.icon_saved": "Icon written",
    "cli.icon_usage": "Usage: main.py --make-icon out.ico",

    "day.1": "Mon", "day.2": "Tue", "day.3": "Wed", "day.4": "Thu",
    "day.5": "Fri", "day.6": "Sat", "day.7": "Sun",
}

# 提醒动作库：长提醒时随机挑一个
ACTIONS = {
    "zh": ["肩颈拉伸 30 秒", "站起来接杯水", "靠墙站 1 分钟", "手腕放松转一转",
           "远眺窗外 20 秒", "起来走两步", "扩胸伸展 10 次", "转转腰放松一下"],
    "en": ["Stretch neck and shoulders, 30s", "Get up for a glass of water",
           "Stand against the wall, 1 min", "Roll your wrists",
           "Look out of the window, 20s", "Take a few steps",
           "Chest stretch, 10 reps", "Twist your waist"],
}

FONTS = {"zh": "Microsoft YaHei UI", "en": "Segoe UI"}

_TABLES = {ZH: ZH_TABLE, EN: EN_TABLE}
_current = ZH


def detect_system_lang():
    """中文系统 -> zh，其他一律 -> en。"""
    try:
        import ctypes
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        if (lid & 0x3FF) == 0x04:          # 0x04 = 中文
            return ZH
        return EN
    except Exception:
        pass
    try:
        loc = (locale.getdefaultlocale()[0] or "").lower()
        return ZH if loc.startswith("zh") else EN
    except Exception:
        return EN


def set_language(pref):
    """pref 为 auto / zh / en。返回界面语言是否真的变了（调用方据此刷新菜单）。"""
    global _current
    lang = pref if pref in (ZH, EN) else detect_system_lang()
    changed = lang != _current
    _current = lang
    return changed


def current():
    return _current


def t(key, *args):
    """取文案；缺 key 时退回中文，再退 key 本身，保证不会因翻译漏项崩溃。"""
    table = _TABLES.get(_current, ZH_TABLE)
    s = table.get(key)
    if s is None:
        s = ZH_TABLE.get(key, key)
    if not args:
        return s
    try:
        return s % args
    except Exception:
        return s


def actions():
    return ACTIONS.get(_current, ACTIONS[ZH])


def font():
    return FONTS.get(_current, FONTS[ZH])
