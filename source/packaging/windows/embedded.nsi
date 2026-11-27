Unicode true
Target amd64-unicode
Name "CourseGrid Studio"
OutFile "${SETUP_PATH}"
InstallDir "$PROGRAMFILES64\CourseGrid Studio"
InstallDirRegKey HKLM "Software\CourseGrid Studio" "InstallDir"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
ShowInstDetails show
VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey "ProductName" "CourseGrid Studio"
VIAddVersionKey "FileDescription" "CourseGrid Studio setup for Windows x64"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "LegalCopyright" "CourseGrid Studio contributors"

Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section "Visual C++ x64 runtime"
    SetRegView 64
    InitPluginsDir
    SetOutPath "$PLUGINSDIR"
    File /oname=vc_redist.x64.exe "${VC_REDIST}"
    ExecWait '"$PLUGINSDIR\vc_redist.x64.exe" /install /quiet /norestart' $0
    StrCmp $0 "0" done
    StrCmp $0 "1638" done
    StrCmp $0 "3010" restart
    MessageBox MB_ICONSTOP|MB_OK "The Microsoft Visual C++ x64 runtime installer returned $0." /SD IDOK
    SetErrorLevel 1
    Abort
  restart:
    SetRebootFlag true
  done:
SectionEnd

Section "CourseGrid Studio"
    SetRegView 64
    SetShellVarContext all
    SetOutPath "$INSTDIR"
    ; Remove superseded distributed templates when upgrading the same version.
    Delete "$INSTDIR\examples\07-forms-intake.xlsx"
    Delete "$INSTDIR\examples\forms-template.xlsx"
    File /r "${PAYLOAD_DIR}/*"
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    CreateShortcut "$SMPROGRAMS\CourseGrid Studio.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\launcher.py"'
    CreateShortcut "$SMPROGRAMS\CourseGrid Studio Example Files.lnk" "$INSTDIR\examples"
    WriteRegStr HKLM "Software\CourseGrid Studio" "InstallDir" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio" "DisplayName" "CourseGrid Studio"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio" "InstallLocation" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio" "NoRepair" 1
SectionEnd

Section "Uninstall"
    SetRegView 64
    SetShellVarContext all
    Delete "$SMPROGRAMS\CourseGrid Studio.lnk"
    Delete "$SMPROGRAMS\CourseGrid Studio Example Files.lnk"
    Delete "$INSTDIR\launcher.py"
    Delete "$INSTDIR\LICENSE.txt"
    Delete "$INSTDIR\README.txt"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir /r "$INSTDIR\runtime"
    RMDir /r "$INSTDIR\examples"
    RMDir /r "$INSTDIR\user-guide"
    RMDir "$INSTDIR"
    DeleteRegKey HKLM "Software\CourseGrid Studio"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\CourseGridStudio"
SectionEnd
