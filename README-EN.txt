========================================
  Health Reminder  v1.2.0  -  Quick start
========================================

A quiet break reminder for Windows: it lives in the tray, shows a small card
in the top-right corner, and disappears. No account, no network, no tracking.

Source: https://github.com/anranshiguang/health-reminder

The interface follows your Windows language (English on non-Chinese systems).
You can change it later in Settings -> System -> Language.

----------------------------------------
1. Start it
----------------------------------------

There is no main window. After launching, look for a blue icon (a white
stretching figure) in the notification area (bottom-right). On Windows 11 it may be hidden behind the
"^" chevron - open it and drag the icon onto the taskbar to pin it.

If Windows shows "Windows protected your PC", click "More info" -> "Run anyway".
The build is simply not code-signed.

----------------------------------------
2. Tray menu
----------------------------------------

Test the reminder      Show one card now
Pause / Resume         Turn it off temporarily
Focus for 1 hour       Completely quiet, one reminder when it ends
Start with Windows     Per-user registry entry, no admin rights
Settings...            Intervals, duration, sound, active hours, language
Open config folder     Jumps to config.json
About                  Version and repository
Quit                   The only way to close it

Icon colour: blue = counting, grey = paused / focus / do not disturb.
Hover the icon to see the time until the next reminder.

----------------------------------------
3. When it stays quiet (by design)
----------------------------------------

Nothing counts while you are:

  - idle for more than 5 minutes (no keyboard or mouse)
  - locked, asleep or hibernating
  - outside the active window (default: weekdays 09:00-18:00)
  - on the lunch break (default 12:00-13:30)
  - paused, or in Focus mode

Full-screen videos and games DO still get reminders - that is intentional.
Only exclusive full-screen 3D games cannot be covered; that is an OS limit.

----------------------------------------
4. Settings file
----------------------------------------

Installer: %APPDATA%\HealthReminder\config.json
Portable : <program folder>\config.json

Key               Default        Meaning
short_min         10             short reminder interval (minutes)
long_min          30             long interval, must be a multiple of short_min
toast_seconds     8              how long the card stays (hover pauses it)
sound             true           play the soft system sound
workdays          [1,2,3,4,5]    1 = Monday ... 7 = Sunday
active_start      09:00          active window start
active_end        18:00          active window end (22:00-06:00 = overnight)
lunch_enabled     true           skip the lunch break
lunch_start       12:00          lunch start
lunch_end         13:30          lunch end
idle_minutes      5              idle longer than this stops counting
respect_dnd       false          follow Windows Do Not Disturb
language          auto           auto / zh / en

A broken config cannot crash it: invalid values are clamped on load.

----------------------------------------
5. Uninstall
----------------------------------------

Installer: Settings -> Apps -> Installed apps -> Health Reminder -> Uninstall
           (it asks whether to delete your settings too)

Portable : Tray -> Quit, then delete the folder. If you enabled "Start with
           Windows", turn it off first so no dead registry entry remains.

========================================
MIT License . 2026
========================================
