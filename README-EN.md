<div align="center">

<img src="docs/images/icon.png" width="96" alt="Health Reminder">

# Health Reminder

<sub>[简体中文](README.md) · **English**</sub>

**A quiet break reminder for Windows. It lives in the tray, taps you on the shoulder, and gets out of the way.**

![platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D4?logo=windows&logoColor=white)
![python](https://img.shields.io/badge/Python-3.7%2B-3776AB?logo=python&logoColor=white)
![license](https://img.shields.io/badge/license-MIT-10B981)
![size](https://img.shields.io/badge/installer-~8%20MB-6B7280)
[![build](https://github.com/anranshiguang/health-reminder/actions/workflows/build.yml/badge.svg)](https://github.com/anranshiguang/health-reminder/actions/workflows/build.yml)

[Download](#download) · [Features](#features) · [Settings](#settings-file) · [FAQ](#faq) · [Build from source](#build-from-source)

</div>

![preview](docs/images/preview-en.png)

---

## What it is

For anyone who sits at a desk all day. Every 10 minutes it nudges you to shift position and look away from the screen, every 30 minutes it asks you to stand up for a minute, and once an hour it reminds you to drink some water.

What it deliberately does **not** have:

- No account, no sign-in, no phone number
- No network access, no telemetry, no analytics
- No streaks, badges, dashboards or leaderboards
- No background service, no second process

It does one thing: **when you've been sitting too long, it says so once, then disappears.**

## Features

| Feature | What it does |
|---|---|
| Tray only | No main window. It starts and stays in the notification area |
| Timed reminders | 10 min "move a bit", 30 min "stand up and move" by default |
| Water reminder | Once an hour by default, with a blue water-drop badge — stays 2 seconds longer and beeps twice so it stands out |
| Custom reminder | Your own title and message, your own interval (1–720 min), normal (fades in 10 s) or strong (needs a click) |
| Toast card | Borderless rounded dark card, fades in and out; a single "Got it" button |
| **Place it anywhere** | Top right, bottom right, or Custom — drag the card wherever you like and it's remembered 3 seconds after you let go |
| **Never steals focus** | Real `WS_EX_NOACTIVATE`, not just a topmost illusion. Your caret stays where it was |
| Hover to pause | Hover the card and the countdown and progress bar freeze until you move away |
| Rounded tray menu | The right-click menu is a self-drawn rounded card, matching the toast, with the countdown on the top row |
| Pause / Focus | One click in the tray, or "Focus for 1 hour" with no interruptions at all |
| Idle detection | 5 minutes without keyboard or mouse means you're away, so nothing accumulates |
| Lock / sleep | No counting while locked or asleep; it restarts cleanly when you're back |
| Active hours | Weekdays only, in a time window (e.g. 09:00–18:00, lunch 12:00–13:30 off) |
| Windows DND | Optional: stay silent while Windows Focus Assist / Do Not Disturb is on |
| Start with Windows | Per-user `Run` key, no admin rights; counting starts 30 s after boot |
| Single instance | Double-clicking again just says "already running" |
| Direct input | Click any number or time field and just type (`2130` or `21:30` both work); click elsewhere to commit. Mouse wheel still adjusts, Ctrl + wheel steps by 5 |
| High DPI | 125% / 150% / mixed-scaling multi-monitor all render correctly |
| Chinese / English | Follows your system language, switchable in Settings |
| Portable / installer | Unzip-and-run build, or an installer with a proper uninstaller |

### Why it doesn't get in the way

Three things most reminder apps get wrong, and how this one handles them:

1. **One clock, not two.** The 10- and 30-minute reminders share a single accumulator, so they can never drift apart and fire twice in a row.
2. **It really doesn't steal focus.** `WS_EX_NOACTIVATE` alone isn't enough — Tk brings itself to the front when the window is mapped. So the previous foreground window is remembered and restored immediately after showing.
3. **It can sit on top of other always-on-top windows.** CCTV viewers and media players are themselves topmost and will push a card down. While a card is alive it re-claims the top spot every ~400 ms.

## Download

Grab one from the [Releases](https://github.com/anranshiguang/health-reminder/releases) page:

| Build | File | Best for | Notes |
|---|---|---|---|
| **Installer** (recommended) | `HealthReminder-x.y.z-Setup.exe` | Everyday use | Installs per-user, adds Start-menu and desktop shortcuts, uninstalls from Apps & Features. **No admin rights needed** |
| **Portable** | `HealthReminder-x.y.z-portable.zip` | USB sticks, no traces | Unzip anywhere, run `健康提醒.exe`. Settings live next to it in `config.json` |

> Same program either way. The only differences are where settings are stored and whether there's an uninstaller.

### Installer

1. Run `HealthReminder-x.y.z-Setup.exe`
2. Click through (you can change the folder)
3. It launches at the end — look for a blue icon with a stretching figure in the tray

### Portable

1. Unzip to any **local folder** — Chinese characters and spaces are fine
2. Run `健康提醒.exe` (the file name stays Chinese; the UI follows your system language)
3. A `config.json` appears next to the exe on first run

> ⚠️ Just don't run it from a **USB stick or a cloud-sync folder**: autostart would point at a path
> that disappears when the drive is unplugged. Non-ASCII paths are not a problem.

## Usage

There is **no main window** — everything lives in the tray icon's right-click menu:

| Menu item | What it does |
|---|---|
| Test the reminder | Fires one card now, to check look and volume |
| Pause / Resume reminders | Temporarily off, e.g. during a meeting |
| Focus for 1 hour | Completely quiet, one reminder when it ends |
| Start with Windows | Checkmark shows the current state; click to toggle |
| Settings… | Intervals, duration, sound, active hours, idle threshold, language |
| Open config folder | Jumps straight to `config.json` |
| About | Version and repository link |
| Quit | The only way to close it |

**Tray icon colour:** green = counting, grey = paused / focus / DND.

**Hover the icon** to see "Next reminder in X min Y s". **Left-click** fires a test reminder.

## Settings file

Where it lives: installer → `%APPDATA%\HealthReminder\config.json`; portable → `<program folder>\config.json`.

| Key | Default | Range | Meaning |
|---|---|---|---|
| `short_min` | `10` | 1–180 | Short reminder interval (minutes) |
| `long_min` | `30` | 2–360 | Long reminder interval, **must be a multiple of `short_min`** |
| `water_enabled` | `true` | — | Enable the water reminder |
| `water_min` | `60` | 15–240 | Water reminder interval (minutes), on its own clock |
| `custom_enabled` | `false` | — | Turn the custom reminder on |
| `custom_min` | `45` | 1–720 | Custom reminder interval (minutes) |
| `custom_title` / `custom_body` | `""` | 40 / 120 chars | Title and message of the custom reminder |
| `custom_type` | `normal` | — | `normal` (fades in 10 s) / `strong` (stays until clicked) |
| `toast_seconds` | `8` | 3–60 | How long a card stays (hover pauses the countdown) |
| `toast_position` | `topright` | — | `topright` / `bottomright` / `custom` |
| `toast_x` / `toast_y` | `-1` | — | Coordinates for the custom position; written 3 s after you drop the card, `-1` = never dragged |
| `sound` | `true` | — | Play the soft system notification sound |
| `workdays` | `[1,2,3,4,5]` | 1–7 | 1 = Monday … 7 = Sunday |
| `active_start` / `active_end` | `09:00` / `18:00` | — | Active window; `22:00`–`06:00` means overnight |
| `lunch_enabled` | `true` | — | Skip the lunch break |
| `lunch_start` / `lunch_end` | `12:00` / `13:30` | — | Lunch window |
| `idle_minutes` | `5` | 1–120 | Idle longer than this and counting stops |
| `respect_dnd` | `false` | — | Follow Windows Do Not Disturb (Win10 1803+ / Win11) |
| `language` | `auto` | — | `auto` follows the system, or `zh` / `en` |

A broken config can't crash it: invalid values are clamped back into range on load.

## FAQ

**"Windows protected your PC" — is it a virus?**
No. Unsigned executables always trigger SmartScreen. Click *More info → Run anyway*. If that bothers you, download the portable zip or build it yourself.

**I can't find the icon on Windows 11.**
Windows 11 hides new tray icons behind the `^` chevron. Open it and drag the blue icon onto the taskbar to pin it.

**Does it pop up over full-screen games and videos?**
Yes, on purpose. The card shows above everything for a few seconds. The one exception is *exclusive* full-screen 3D games, which take over the display output entirely — no window can appear over them, by OS design.

**Why did a reminder arrive late?**
Idle, locked, asleep, outside active hours, or lunch break — none of those count towards sitting time. That's intentional, not a bug.

**Where does it appear on a multi-monitor setup?**
On the monitor the mouse cursor is on, scaled to that monitor's DPI.

**Does uninstalling leave anything behind?**
The installer removes the program folder, shortcuts and the autostart entry, and asks about your settings. For the portable build just delete the folder — turn off autostart in the tray first.

**Can it skip public holidays?**
Not currently. That would mean maintaining a holiday calendar per country, which fights the "stay tiny" goal. You can edit `workdays` yourself.

**Is there a macOS or Linux build?**
No. The tray, always-on-top and autostart layers are Windows-specific and would need a full rewrite; unsigned macOS builds also get blocked by Gatekeeper. Open an issue if you want to see it happen.

## Build from source

```bash
git clone https://github.com/anranshiguang/health-reminder.git
cd health-reminder
pip install -r requirements.txt

python main.py           # run in console, so you can see tracebacks
pythonw main.py          # run in background
python main.py --demo    # show one card and exit
python main.py --lang=en # force the English UI while developing
```

Only three dependencies: `pystray` (tray), `Pillow` (icons and the card) and `pyinstaller` (build only). Everything else is the standard library plus `ctypes` calls into Win32 — no `pywin32`.

**Layout**

```
health-reminder/
├── main.py               entry point: single instance, CLI flags
├── hr/
│   ├── app.py            timing state machine + tray + dispatch
│   ├── toast.py          borderless card (Pillow-drawn, colour-keyed corners)
│   ├── menu.py           self-drawn rounded tray menu
│   ├── tray.py           tray takeover (works around docks like MyDockFinder)
│   ├── settings_ui.py    settings and about windows, self-drawn controls
│   ├── i18n.py           all UI strings, Chinese and English
│   ├── config.py         load/save with clamping
│   ├── winapi.py         Win32 wrapper (DPI, idle, lock, topmost, autostart)
│   ├── icon.py           tray icon: gradient + white mask composite
│   └── log.py            exception log, self-rotating
├── dev/                  dev-only test scripts (not packaged)
├── installer/            NSIS installer script
└── docs/images/          README assets
```

**Tests**

```bash
python dev/dev_selftest.py     # logic checks: rhythm, DND, lunch, overnight, config, i18n, water
python dev/dev_widgets.py      # widget interaction: click, wheel, bounds, 3-second reset
python dev/dev_highlight.py    # row-label highlight: consistency, switching, timeout
python dev/dev_check.py toast  # verify the card does not steal focus
```

## Packaging

Windows + Python 3.7+ (with tkinter).

```bat
build.bat
```

Output:

```
dist\HealthReminder-<version>-portable.zip
dist\HealthReminder-<version>-Setup.exe     (needs NSIS)
build\                                      intermediates, safe to delete
```

The installer is compiled with [NSIS](https://nsis.sourceforge.io/): `makensis installer\installer.nsi`. Without NSIS, `build.bat` still produces the portable zip.

## Known limitations

- **Windows only.** No macOS/Linux build — the platform layer would need a rewrite, and unsigned macOS apps are blocked by Gatekeeper.
- **Exclusive full-screen games** can't be covered; that's an OS constraint, not a choice.
- **No meeting detection.** There is no reliable API for "the user is in a call", so there's a Focus button instead of guessing.
- **No holiday calendar** (see FAQ).
- The sound is the Windows notification beep, so its volume follows the system notification volume.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Contributing

Issues and PRs are welcome. For bug reports please include:

1. Your Windows version (`winver`)
2. The app version (tray → About)
3. The log file (tray → Open config folder → `health_reminder.log`)

Style: no third-party frameworks, prefer the standard library, and comment *why* each Win32 call is made that way.

## License

[MIT](LICENSE) © 2026 [anranshiguang](https://github.com/anranshiguang)

---

<div align="center">
<sub>Made for people who forget to stand up.</sub>
</div>
