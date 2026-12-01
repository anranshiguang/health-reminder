========================================
  Health Reminder  v1.5.1  -  Quick start
========================================

A quiet break reminder for Windows: it lives in the tray, shows a small card
in the corner, and disappears. No account, no network, no tracking.

Source: https://github.com/anranshiguang/health-reminder


----------------------------------------
1. Which build?
----------------------------------------

[Installer]  File: HealthReminder-1.5.1-Setup.exe
  - Double-click and click Next (you can change the folder)
  - Adds Start-menu and desktop shortcuts
  - To remove: Settings > Apps > Installed apps > Health Reminder > Uninstall
  - No administrator rights needed

[Portable]   File: HealthReminder-1.5.1-portable.zip
  - Unzip anywhere on a local drive (non-ASCII paths are fine)
  - Run "健康提醒.exe"
  - To remove: just delete the folder
  - Settings live next to it in config.json, so the folder is self-contained

Same program either way. The only differences are where settings live and
whether there is an uninstaller. Just don't run it from a USB stick or a
cloud-sync folder: autostart would point at a path that disappears.


----------------------------------------
2. First run
----------------------------------------

1. There is no main window - the app sits in the notification area
2. The icon is a blue rounded square with a white stretching figure. On
   Windows 11 it may be hidden behind the ^ chevron: open it and drag the
   icon onto the taskbar to pin it
3. Right-click the icon > "Test the reminder" to see the card
4. Right-click > "Settings..." to match your working hours
5. The UI follows your system language by default. To change it:
   Settings > Reminders > Advanced > Language. It applies right after saving

If Windows says "Windows protected your PC": click More info > Run anyway.
The exe is simply not code-signed.


----------------------------------------
3. Tray menu (right-click the icon)
----------------------------------------

Top row (blue)       Status without hovering: "X min left" while counting,
                     just "tomorrow 08:00" outside active hours
Test the reminder    Show one card now
Pause / Resume       Temporarily silent, click again to resume
Focus for 1 hour     Completely quiet; one reminder when it ends.
                     Click again to stop early (shows time left)
Settings...          Everything lives here
Quit                 The only way to close it

Icon colour: blue = counting, grey = paused / focus / system DND
Hover the icon to see the countdown; left-click shows a test card.

Autostart, the config folder and About are inside Settings now.


----------------------------------------
4. Settings window (three tabs)
----------------------------------------

[Reminders]
  - Rest reminder: every 10 minutes by default ("move a bit")
  - Move reminder: every 30 minutes, with an activity length in minutes.
    Must be a multiple of the rest interval (e.g. 10 / 30)
  - Water reminder: every 60 minutes, on its own clock
  - Custom reminder: your own title, message and interval (1-720 min);
    normal (fades out) or strong (needs a click on "Got it")
  - Advanced: start with Windows, Focus Assist detection, language

[More]
  - Notification style: stay duration, sound on/off, tone (4), volume (4
    steps), pause-on-hover, card position (top right / bottom right / custom
    draggable)
  - Active hours and do-not-disturb: window, weekdays, lunch break, night
    window, idle detection
  - Config folder: opens the folder holding config.json and the log

[About]
  - Version, repository link, config location

Tips
  - Click a number or time field and type; click elsewhere to commit
  - The time field is two blocks: click the hour or the minute, the wheel
    follows the selected block, Tab jumps between them
  - With the custom position, drag the card anywhere; it is remembered
    3 seconds after you let go
  - If the window is taller than the screen it shrinks and scrolls, so the
    Save button is never pushed off-screen


----------------------------------------
5. When it stays quiet (and why)
----------------------------------------

Nothing accumulates while:

  - You are idle longer than the threshold (5 min by default)
  - The screen is locked, or the PC is asleep
  - Outside your active hours (weekdays 08:00-22:00 by default)
  - Inside the lunch break (12:00-13:30 by default, can be turned off)
  - Inside the optional night window (off by default)
  - Paused, or focusing for an hour
  - Windows Focus Assist / DND is on and you enabled that option

So a "late" reminder is usually by design, not a bug.

It still appears over full-screen videos and games on purpose; only
exclusive-full-screen 3D games can cover everything, which is an OS limit.


----------------------------------------
6. Settings file
----------------------------------------

Installer: %APPDATA%\HealthReminder\config.json
Portable:  <program folder>\config.json

Common keys (full table in README-EN.md):

short_min        10            rest interval (minutes)
long_min         30            move interval; multiple of short_min
activity_min     1             minutes of movement asked for
water_min        60            water interval (minutes)
custom_min       45            custom interval (minutes)
custom_type      normal        normal / strong
toast_seconds    8             how long a card stays
toast_position   topright      topright / bottomright / custom
sound            true          play a sound
sound_choice     chime         chime / bell / soft / tick
volume_level     2             0-3 (0 = silent)
workdays         [1,2,3,4,5]   1 = Monday ... 7 = Sunday
active_start     08:00         active window start
active_end       22:00         active window end (22:00-06:00 = overnight)
lunch_enabled    true          skip the lunch break
night_enabled    false         night do-not-disturb
idle_minutes     5             idle threshold that resets the clock
respect_dnd      false         follow Windows DND
language         auto          auto / zh / en

Invalid values are clamped back into range on load, so a broken file
cannot crash the app.


----------------------------------------
7. Troubleshooting
----------------------------------------

1) Can't find the icon
   Windows 11: open the ^ chevron and drag the icon onto the taskbar.

2) Nothing happens at all
   Another instance may already be running (only one is allowed), or your
   security software blocked it - add an exception and try again.

3) Reporting a problem
   Settings > More > Config folder > health_reminder.log
   Attach that file, plus the version shown at the bottom of the sidebar.


----------------------------------------
8. Uninstall
----------------------------------------

Installer: Settings > Apps > Installed apps > Health Reminder > Uninstall
           (it asks whether to delete your settings too)

Portable:  right-click the tray icon > Quit, then delete the folder.
           Turn off autostart first if you enabled it.


========================================
MIT License (c) 2026
========================================
