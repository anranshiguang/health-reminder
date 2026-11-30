<div align="center">

<img src="docs/images/icon.png" width="96" alt="健康提醒">

# 健康提醒

<sub>**简体中文** · [English](README-EN.md)</sub>

**一个安静的久坐提醒小工具。托盘常驻，到点轻轻弹一下，不打扰、不打扰、真的不打扰。**

![platform](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows&logoColor=white)
![python](https://img.shields.io/badge/Python-3.7%2B-3776AB?logo=python&logoColor=white)
![license](https://img.shields.io/badge/License-MIT-10B981.svg)
![size](https://img.shields.io/badge/安装包-约%208%20MB-6B7280)
[![build](https://github.com/anranshiguang/health-reminder/actions/workflows/build.yml/badge.svg)](https://github.com/anranshiguang/health-reminder/actions/workflows/build.yml)

[下载](#下载) · [功能](#功能) · [配置](#配置说明) · [常见问题](#常见问题) · [从源码运行](#从源码运行)

</div>

![预览](docs/images/preview.png)

---

## 这是什么

给每天坐在电脑前的人用的：每 10 分钟提醒你动一下、看远处，每 30 分钟提醒你起来活动一分钟，每小时提醒你喝口水。

它**没有**这些东西——而且不打算有：

- ❌ 账号、登录、手机号
- ❌ 联网、上传、统计、埋点
- ❌ 每日数据看板、打卡、排行榜
- ❌ 后台服务、开机常驻的第二个进程

它只有一件事：**在你坐太久的时候，轻轻提醒一次，然后消失。**

## 功能

| 功能 | 说明 |
|---|---|
| 托盘常驻 | 没有主窗口，启动后就在右下角托盘里 |
| 定时提醒 | 默认每 10 分钟「动一下」，每 30 分钟「起来活动」 |
| 喝水提醒 | 默认每小时一次，蓝色水滴徽章，多停留 2 秒、响两声，更醒目 |
| 自定义提醒 | 自己写标题和内容、自己定间隔（1–720 分钟），可选「普通」或「必须点确认」的增强提醒 |
| 桌面提示窗 | 无边框圆角深色卡片，淡入淡出，几秒后自己消失；只留一个「知道了」按钮 |
| **位置自由摆** | 右上角 / 右下角，或者「自定义」——把卡片拖到桌面任意位置，松手 3 秒后记住 |
| **不抢焦点** | 用 `WS_EX_NOACTIVATE` 实现，不是靠置顶假装。你正在打字时它弹出来，光标不会跳走 |
| 悬停暂停 | 鼠标移到卡片上，倒计时和进度条一起停住，移开继续 |
| 圆角托盘菜单 | 右键菜单是自绘的圆角白卡片，和提示窗同一套视觉，顶行直接显示倒计时 |
| 暂停 / 专注 | 托盘里一键暂停，或者「专注 1 小时」期间完全不打扰 |
| 空闲检测 | 键鼠 5 分钟没动静就当你在忙别的，不计入久坐时间；回来后重新累计 |
| 锁屏 / 休眠 | 锁屏和休眠期间不计时，唤醒后重新开始，不会一睁眼弹一堆 |
| 生效时段 | 只在工作日的设定时段提醒（如 9:00–18:00、午休 12:00–13:30 静音） |
| 系统勿扰 | 可选：Win10/11 开启「专注助手 / 勿扰」时自动不弹 |
| 开机自启 | 写当前用户注册表 `Run` 键，不需要管理员权限；启动后延迟 30 秒开始计时 |
| 单实例 | 重复双击只提示「已经在运行」，不会多开一堆弹窗 |
| 顺手改数字 | 数字框和时间框点一下就能直接敲（打 `2130` 或 `21:30` 都行），点别处自动保存；滚轮也能调，Ctrl + 滚轮一次走 5 |
| 界面语言 | 中文 / English，默认跟随系统语言，设置里可切换 |
| 高 DPI | 125% / 150% / 多显示器混合缩放都正常，卡片和字一起放大 |
| 绿色 / 安装 | 解压即用的便携版，也有带卸载器的安装版 |

### 它是怎么做到「不打扰」的

三个容易翻车的点，这个项目都处理了：

1. **一个计时器，不是两个。** 10 分钟和 30 分钟共用一条时间轴（累加秒数 → 落网格），所以不会出现「两个定时器各走各的，最后连着弹两次」。
2. **真不抢焦点。** 只加 `WS_EX_NOACTIVATE` 还不够，Tk 映射窗口时会自己把自己置前一次——所以要记住原来的前台窗口句柄，显示完立刻还回去。
3. **敢压在置顶软件上。** 监控软件、播放器自己也常驻 TOPMOST，会反复把提示窗压下去。提示窗存活期间每 400ms 重新抢一次最上层。

## 下载

到 [Releases](https://github.com/anranshiguang/health-reminder/releases) 页面，按喜好选一个：

| 版本 | 文件 | 适合 | 说明 |
|---|---|---|---|
| **安装版**（推荐给大多数人） | `HealthReminder-Setup-x.y.z.exe` | 长期用 | 装到当前用户目录，自动创建开始菜单 / 桌面快捷方式，可从「应用和功能」卸载。**不需要管理员权限** |
| **绿色版** | `HealthReminder-x.y.z-portable.zip` | 装完即走、放 U 盘 | 解压到任意文件夹，双击 `健康提醒.exe` 就能用；配置写在同目录 `config.json`，整个文件夹搬走配置跟着走 |

> 两者功能完全一样，区别只有「配置存在哪」和「要不要卸载器」。

### 安装版

1. 双击 `HealthReminder-Setup-x.y.z.exe`
2. 一路下一步（可以改安装目录）
3. 装完自动启动，右下角托盘出现蓝底白色小人图标

### 绿色版

1. 把 zip 解压到**任意本地文件夹**（`D:\健康提醒\` 这种中文路径也可以，已实测）
2. 双击 `健康提醒.exe`
3. 首次运行会在同目录生成 `config.json`

> ⚠️ 只有一点要注意：别放 **U 盘 / 网盘同步目录**里运行。中文和空格不影响启动，
> 但从 U 盘跑的话，拔盘后开机自启会指向一个不存在的路径。

## 用法

**没有主窗口**，所有操作都在托盘图标的右键菜单里：

| 菜单项 | 作用 |
|---|---|
| 立即测试提醒 | 立刻弹一次，用来确认效果和音量 |
| 暂停提醒 / 恢复提醒 | 临时关掉，比如开会或演示 |
| 专注 1 小时（不打扰） | 期间完全不弹，结束后补一次提醒 |
| 开机自启 | 打勾表示已开启，点一下切换 |
| 设置… | 间隔、停留时长、声音、生效时段、久坐判定、语言 |
| 打开配置文件位置 | 直接定位到 `config.json` |
| 关于 | 版本号、开源地址 |
| 退出 | 唯一能关掉程序的地方 |

**托盘图标颜色**：绿色 = 正常计时；灰色 = 已暂停 / 专注中 / 系统勿扰。

**鼠标悬停**图标会显示「距下次提醒 X 分 X 秒」。如果当前不在生效时段，会显示「距下次提醒 X 小时（明天 09:00）」。

> 左键单击图标 = 立即测试提醒。

## 配置说明

配置文件在：安装版 `%APPDATA%\HealthReminder\config.json`，绿色版 `<程序目录>\config.json`。
界面里改的话立即生效；直接改文件则在下次保存设置或重启程序后生效。

| 字段 | 默认 | 范围 | 说明 |
|---|---|---|---|
| `short_min` | `10` | 1–180 | 短提醒间隔（分钟） |
| `long_min` | `30` | 2–360 | 长提醒间隔，**必须是 `short_min` 的整数倍** |
| `water_enabled` | `true` | — | 是否开启喝水提醒 |
| `water_min` | `60` | 15–240 | 喝水提醒间隔（分钟），独立计时 |
| `custom_enabled` | `false` | — | 是否开启自定义提醒 |
| `custom_min` | `45` | 1–720 | 自定义提醒间隔（分钟） |
| `custom_title` / `custom_body` | `""` | 40 / 120 字 | 自定义提醒的标题与内容 |
| `custom_type` | `normal` | — | `normal` 普通（10 秒消失）/ `strong` 增强（需点确认） |
| `toast_seconds` | `8` | 3–60 | 提示窗停留秒数（悬停时暂停倒计时） |
| `toast_position` | `topright` | — | `topright` / `bottomright` / `custom`（自定义位置） |
| `toast_x` / `toast_y` | `-1` | — | 自定义位置的坐标；拖动松手 3 秒后自动写入，`-1` 表示还没拖过 |
| `sound` | `true` | — | 是否播放提示音 |
| `workdays` | `[1,2,3,4,5]` | 1–7 | 1=周一 … 7=周日 |
| `active_start` / `active_end` | `09:00` / `18:00` | — | 生效时段；填 `22:00`–`06:00` 表示跨夜 |
| `lunch_enabled` | `true` | — | 是否启用午休免打扰 |
| `lunch_start` / `lunch_end` | `12:00` / `13:30` | — | 午休时段 |
| `idle_minutes` | `5` | 1–120 | 键鼠空闲超过这么久就不算久坐 |
| `respect_dnd` | `false` | — | 尊重系统「勿扰 / 专注助手」（Win10 1803+ / Win11） |
| `language` | `auto` | — | `auto` 跟随系统 / `zh` 中文 / `en` English |

配置写坏了也不会崩：程序读的时候会把非法值纠正回默认范围。

## 常见问题

**Q：Windows 说「已保护你的电脑」，是病毒吗？**
不是。没买代码签名证书的 exe 都会这样。点「更多信息 → 仍要运行」。觉得别扭就用绿色版，从源码自己打包（见下文）。

**Q：Win11 右下角找不到图标？**
Win11 默认把新图标收进 `^` 折叠区。点开 `^`，把这个图标**拖到任务栏上**固定，以后就在外面了。

**Q：全屏玩游戏 / 看视频时会弹吗？**
会。这是刻意的——你要求过「全屏也弹」。提示窗会在所有窗口之上亮几秒。
唯一例外是**独占全屏**（Exclusive Fullscreen）的 3D 游戏，那种模式会独占显示输出，任何窗口都盖不上去，这是系统限制。

**Q：为什么有时候提醒晚了？**
键鼠空闲超过阈值、锁屏、休眠、非生效时段、午休，这几种情况都不计时，回来重新累计。这是设计如此，不是 bug。

**Q：双屏时弹在哪？**
弹在**鼠标所在的那块屏幕**右上角，并按那块屏的缩放比例渲染。

**Q：卸载后会留东西吗？**
安装版卸载时会删掉程序目录、快捷方式、开机自启项，并询问是否删除配置。
绿色版直接删文件夹即可；如果开过机自启，先在托盘里关掉再删。

**Q：能加节假日日历吗？**
暂时没有。加进来就要维护一份每年更新的法定假日表，这和「轻量」冲突。需要的话可以自己改 `workdays`。

## 从源码运行

```bash
git clone https://github.com/anranshiguang/health-reminder.git
cd health-reminder
pip install -r requirements.txt

python main.py           # 前台运行（有报错能看见）
pythonw main.py          # 后台运行，无控制台
python main.py --demo    # 只弹一次提示窗，看效果
python main.py --lang=en # 强制英文界面
```

依赖只有三个：`pystray`（托盘）、`Pillow`（画图标和卡片）、`pyinstaller`（打包，运行时不需）。
其余全部是 Python 标准库 + `ctypes` 直调 Win32（没有 `pywin32` 依赖）。

**文件结构**

```
health-reminder/
├── main.py               入口：单实例检查、命令行参数
├── hr/
│   ├── app.py            计时状态机 + 托盘 + 弹窗调度
│   ├── toast.py          右上角无边框提示窗（Pillow 画卡片 + 抠色透明）
│   ├── menu.py           自绘圆角托盘菜单
│   ├── tray.py           托盘接管（绕开 MyDockFinder 等第三方停靠栏对 tooltip 的拦截）
│   ├── settings_ui.py    设置窗口 / 关于窗口 / 自绘控件
│   ├── config.py         配置读写与容错
│   ├── winapi.py         Win32 封装（DPI、空闲、锁屏、置顶、自启）
│   ├── i18n.py           中英文案（所有界面文字都从这里取）
│   ├── icon.py           托盘图标（渐变底 + 白色蒙版现合成）
│   └── log.py            异常日志（只记异常，自动滚动）
├── dev/                  开发期自测脚本（不参与打包）
├── installer/            NSIS 安装包脚本
└── docs/images/          README 配图
```

**跑自测**

```bash
python dev/dev_selftest.py     # 逻辑自检：节奏、防抖、专注、午休、跨夜、配置容错、中英文案、喝水计时
python dev/dev_widgets.py      # 控件交互：点击、滚轮、上下限、3 秒超时
python dev/dev_highlight.py    # 行标签高亮：跨卡片一致性、切换复原、超时复原
python dev/dev_check.py toast  # 实测弹窗是否抢焦点
```

## 打包

需要 Windows + Python 3.7+（带 tkinter）。

```bat
build.bat
```

会依次产出：

```
dist\HealthReminder-<版本>-portable.zip   绿色版
dist\HealthReminder-<版本>-Setup.exe      安装版（需要 NSIS）
build\                                    中间产物，可随时删
```

安装包用 [NSIS](https://nsis.sourceforge.io/) 编译：`makensis installer\installer.nsi`。
没有 NSIS 也可以只出绿色版，`build.bat` 会自动跳过安装包。

## 已知限制

- **只支持 Windows**。macOS 不做——平台层（托盘、置顶、注册表）要整份重写，
  而且没签名会被 Gatekeeper 拦。需要的话请开 issue 投票。
- **独占全屏游戏**盖不住（系统限制，任何窗口都不行）。
- **不检测会议软件**。没有可靠 API 能判断「用户在开会」，与其瞎猜不如给你一个「专注 1 小时」按钮。
- **不做节假日日历**（见上）。
- 提示音用的是系统提示音，音量跟随系统「通知」音量，不能在程序里单独调。

## 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

## 贡献

Issue 和 PR 都欢迎。提 bug 时请附上：

1. Windows 版本（`winver`）
2. 程序版本（托盘 → 关于）
3. 日志文件内容（托盘 → 打开配置文件位置 → 同目录的 `health_reminder.log`）

代码风格：无第三方框架、尽量标准库、每个 Win32 调用都要写清为什么这么调。

## License

[MIT](LICENSE) © 2026 [anranshiguang](https://github.com/anranshiguang)

---

<div align="center">
<sub>Made for people who forget to stand up.</sub>
</div>
