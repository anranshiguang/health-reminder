# -*- coding: utf-8 -*-
"""把 PyInstaller 的绿色版目录打成 zip。

为什么单独写成脚本：以前这段逻辑塞在 build.bat 的一行命令里，
`%.1f` / `%s` 这类百分号会被 cmd 当成变量展开，整行被撕碎，报的错
是「EOL while scanning string literal」，排查半天其实是批处理的锅。

用法：python tools/zip_portable.py 1.5.1 [源目录] [输出zip]
"""
import os
import sys
import zipfile

ver = sys.argv[1] if len(sys.argv) > 1 else "0.0.0"
src = os.path.abspath(sys.argv[2] if len(sys.argv) > 2
                      else os.path.join("build", "dist", "健康提醒"))
out = os.path.abspath(sys.argv[3] if len(sys.argv) > 3
                      else os.path.join("dist",
                                        "HealthReminder-%s-portable.zip" % ver))

if not os.path.isdir(src):
    raise SystemExit("找不到源目录：%s（先跑 PyInstaller）" % src)
if not os.path.isdir(os.path.dirname(out)):
    os.makedirs(os.path.dirname(out))

# 用「文件夹名」当 zip 里的根目录：解压后是一个干净的 健康提醒 文件夹，
# 不会是「一地散文件」。
root = os.path.basename(src.rstrip("\\/"))
skip = {".write_test"}
count = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for folder, _dirs, files in os.walk(src):
        for name in files:
            if name in skip:
                continue
            full = os.path.join(folder, name)
            rel = os.path.relpath(full, src)
            z.write(full, os.path.join(root, rel))
            count += 1

print("  zip %d 个文件  %.1f MB  ->  %s"
      % (count, os.path.getsize(out) / 1048576.0, out))
