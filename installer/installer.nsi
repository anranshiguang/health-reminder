; ============================================================
;  健康提醒 · Health Reminder 安装包脚本（NSIS 3.x / Unicode）
;
;  编译：makensis installer\installer.nsi
;  产物：dist\HealthReminder-<版本>-Setup.exe
;
;  设计取舍：
;   * 装到 %LOCALAPPDATA%\Programs，RequestExecutionLevel user，
;     全程不需要管理员权限，也不会触发 UAC。
;   * 卸载项写在 HKCU，所以只对当前用户可见，符合「不污染系统」。
;   * 卸载时顺手清掉开机自启项，否则注册表会留一条指向空路径的 Run 记录。
; ============================================================

Unicode true
SetCompressor /SOLID lzma

!define APP_NAME        "健康提醒"
!define APP_NAME_EN     "Health Reminder"
!define APP_EXE         "健康提醒.exe"
!define APP_ID          "HealthReminder"
!define APP_PUBLISHER   "anranshiguang"
!define APP_URL         "https://github.com/anranshiguang/health-reminder"
!define VERSION         "1.5.0"
!define SRC_DIR         "..\build\dist\健康提醒"
!define OUT_FILE        "..\dist\HealthReminder-${VERSION}-Setup.exe"
!define REG_UNINSTALL   "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}"
!define REG_RUN         "Software\Microsoft\Windows\CurrentVersion\Run"

Name "${APP_NAME} ${VERSION}"
OutFile "${OUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\${APP_ID}"
InstallDirRegKey HKCU "Software\${APP_ID}" "InstallDir"
RequestExecutionLevel user
BrandingText "${APP_NAME_EN} ${VERSION}"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName"     "${APP_NAME_EN}"
VIAddVersionKey "ProductVersion"  "${VERSION}"
VIAddVersionKey "FileVersion"     "${VERSION}"
VIAddVersionKey "FileDescription" "${APP_NAME_EN} Setup"
VIAddVersionKey "CompanyName"     "${APP_PUBLISHER}"
VIAddVersionKey "LegalCopyright"  "MIT License"

!include "MUI2.nsh"
!include "FileFunc.nsh"

!define MUI_ICON   "..\assets\icon.ico"
!define MUI_UNICON "..\assets\icon.ico"
!define MUI_ABORTWARNING

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "立即启动 ${APP_NAME}"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"

; ------------------------------------------------------------
; 安装
; ------------------------------------------------------------
Section "主程序（必需）" SecMain
  SectionIn RO
  SetOutPath "$INSTDIR"

  ; 覆盖安装前先结束正在运行的实例，否则文件被占用会失败
  nsExec::Exec 'taskkill /F /IM "${APP_EXE}"'
  Pop $0
  Sleep 300

  File /r "${SRC_DIR}\*.*"

  WriteRegStr HKCU "Software\${APP_ID}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\${APP_ID}" "Version" "${VERSION}"
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  ; 卸载项（只对当前用户）
  WriteRegStr   HKCU "${REG_UNINSTALL}" "DisplayName"     "${APP_NAME} (${APP_NAME_EN})"
  WriteRegStr   HKCU "${REG_UNINSTALL}" "DisplayVersion"  "${VERSION}"
  WriteRegStr   HKCU "${REG_UNINSTALL}" "Publisher"       "${APP_PUBLISHER}"
  WriteRegStr   HKCU "${REG_UNINSTALL}" "DisplayIcon"     "$INSTDIR\${APP_EXE}"
  WriteRegStr   HKCU "${REG_UNINSTALL}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr   HKCU "${REG_UNINSTALL}" "URLInfoAbout"    "${APP_URL}"
  WriteRegDWORD HKCU "${REG_UNINSTALL}" "NoModify" 1
  WriteRegDWORD HKCU "${REG_UNINSTALL}" "NoRepair" 1

  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${REG_UNINSTALL}" "EstimatedSize" "$0"
SectionEnd

Section "创建开始菜单快捷方式" SecStartMenu
  CreateDirectory "$SMPROGRAMS\${APP_NAME}"
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" \
                 "$INSTDIR\${APP_EXE}" 0
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\卸载 ${APP_NAME}.lnk" "$INSTDIR\Uninstall.exe"
SectionEnd

Section "创建桌面快捷方式" SecDesktop
  CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_EXE}" 0
SectionEnd

Section "开机自启动" SecAutoStart
  ; 带 --startup 参数：托盘图标立刻出现，但计时延迟 30 秒，避免和开机项抢资源
  WriteRegStr HKCU "${REG_RUN}" "${APP_ID}" '"$INSTDIR\${APP_EXE}" --startup'
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain}      "程序本体，必装。"
  !insertmacro MUI_DESCRIPTION_TEXT ${SecStartMenu} "在开始菜单里放一个入口。"
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop}   "在桌面放一个快捷方式。"
  !insertmacro MUI_DESCRIPTION_TEXT ${SecAutoStart} "开机自动运行（可在设置 → 高级设置里随时关掉）。"
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; ------------------------------------------------------------
; 卸载
; ------------------------------------------------------------
Function un.onInit
  MessageBox MB_YESNO|MB_ICONQUESTION \
    "确定要卸载 ${APP_NAME} 吗？" /SD IDYES IDYES +2
  Abort
FunctionEnd

Section "Uninstall"
  nsExec::Exec 'taskkill /F /IM "${APP_EXE}"'
  Pop $0
  Sleep 300

  ; 清掉开机自启，不然注册表会留一条指向已删程序的记录
  DeleteRegValue HKCU "${REG_RUN}" "${APP_ID}"

  ; 用通配符清整个文件夹：快捷方式名以后改了也不会漏删。
  ; /REBOOTOK 兜住「资源管理器正占着 .lnk」的情况，不强求当场删掉。
  Delete /REBOOTOK "$SMPROGRAMS\${APP_NAME}\*.lnk"
  RMDir /REBOOTOK "$SMPROGRAMS\${APP_NAME}"
  Delete "$DESKTOP\${APP_NAME}.lnk"

  RMDir /r "$INSTDIR"

  DeleteRegKey HKCU "${REG_UNINSTALL}"
  DeleteRegKey HKCU "Software\${APP_ID}"

  ; 配置目录在用户 AppData 下，问一声再删
  IfFileExists "$APPDATA\${APP_ID}\*.*" 0 done
  MessageBox MB_YESNO|MB_ICONQUESTION \
    "是否一并删除配置文件和日志？$\r$\n（位置：$APPDATA\${APP_ID}）$\r$\n选「否」会保留，方便以后重装沿用。" \
    /SD IDNO IDNO done
  RMDir /r "$APPDATA\${APP_ID}"
  done:
SectionEnd
