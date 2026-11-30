@echo off
chcp 65001 >nul
cd /d "%~dp0"
setlocal enabledelayedexpansion

echo ============================================
echo  健康提醒 打包脚本
echo ============================================
echo.

set PY=..\.venv37\Scripts\python.exe
if not "%PYTHON%"=="" set PY=%PYTHON%
if not exist "%PY%" (
    echo [错误] 找不到虚拟环境 ..\.venv37
    echo 需要里面有：pystray、pillow、pyinstaller 以及 tkinter
    pause
    exit /b 1
)

for /f "delims=" %%v in ('"%PY%" -c "import sys;sys.path.insert(0,'.');from hr import __version__;print(__version__)"') do set VER=%%v
echo 版本号：%VER%
echo.

echo [1/4] 生成图标...
"%PY%" main.py --make-icon assets\icon.ico
if errorlevel 1 goto fail

echo [2/4] 打包绿色文件夹版...
if exist build rmdir /s /q build
"%PY%" -m PyInstaller --noconfirm --clean --windowed --name 健康提醒 ^
  --icon assets\icon.ico ^
  --add-data "assets\icon.ico;assets" ^
  --add-data "assets\icon_mask.png;assets" ^
  --add-data "assets\toast_sport.png;assets" ^
  --add-data "assets\toast_rest.png;assets" ^
  --add-data "assets\toast_water.png;assets" ^
  --add-data "assets\toast_book.png;assets" ^
  --distpath build\dist --workpath build\work ^
  --exclude-module numpy --exclude-module pandas --exclude-module matplotlib ^
  --exclude-module scipy --exclude-module PyQt5 --exclude-module unittest ^
  --exclude-module pydoc ^
  main.py
if errorlevel 1 goto fail

copy /y "使用说明.txt" "build\dist\健康提醒\使用说明.txt" >nul
copy /y "README-EN.txt" "build\dist\健康提醒\README-EN.txt" >nul
if exist "build\dist\健康提醒\config.json" del /q "build\dist\健康提醒\config.json"
if exist "build\dist\健康提醒\health_reminder.log" del /q "build\dist\健康提醒\health_reminder.log"

echo [3/4] 压缩绿色版 zip...
if exist "dist\HealthReminder-%VER%-portable.zip" del /q "dist\HealthReminder-%VER%-portable.zip"
"%PY%" -c "import os,zipfile;src=os.path.abspath('build/dist/健康提醒');out=os.path.abspath('dist/HealthReminder-%VER%-portable.zip');z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9);[z.write(os.path.join(d,f),os.path.join('健康提醒',os.path.relpath(os.path.join(d,f),src))) for d,_,fs in os.walk(src) for f in fs];z.close();print('  zip %.1f MB'%(os.path.getsize(out)/1048576))"
if errorlevel 1 goto fail

echo [4/4] 制作安装版...
set MAKENSIS=
if exist "..\tools\nsis-3.11\makensis.exe" set MAKENSIS=..\tools\nsis-3.11\makensis.exe
if exist "C:\Program Files (x86)\NSIS\makensis.exe" set MAKENSIS=C:\Program Files (x86)\NSIS\makensis.exe
if exist "C:\Program Files\NSIS\makensis.exe" set MAKENSIS=C:\Program Files\NSIS\makensis.exe

if "!MAKENSIS!"=="" (
    echo   跳过：没找到 NSIS。绿色版已经好了，安装包需要 makensis.exe。
    echo   下载：https://nsis.sourceforge.io/Download
) else (
    "!MAKENSIS!" /V2 installer\installer.nsi
    if errorlevel 1 goto fail
)

echo.
echo 完成！产物在 dist 目录：
dir /b dist
echo.
pause
exit /b 0

:fail
echo.
echo [失败] 打包出错，往上翻看报错信息。
pause
exit /b 1
