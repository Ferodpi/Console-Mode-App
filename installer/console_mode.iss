; Console Mode installer (Inno Setup 6)
; Build the app first with PyInstaller --onedir (it creates dist\Console Mode\), then compile this file.
; The installer is saved in dist\ too.

; App info (change the version here for each release):
#define AppName "Console Mode"
#define AppVersion "2.0.0"
#define AppPublisher "Ferodpi"
#define AppExe "Console Mode.exe"

[Setup]
; Never change AppId: Windows uses it to recognise updates and the uninstaller
AppId={{E6FD1749-755F-4CED-89A0-66F428B9684F}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/Ferodpi/Console-Mode-App
; Per-user install (no admin needed): goes to %LOCALAPPDATA%\Programs\Console Mode App
PrivilegesRequired=lowest
DefaultDirName={autopf}\Console Mode App
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Output and icons:
OutputDir=..\dist
OutputBaseFilename=ConsoleMode-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
; Closes the app if it's open while installing or uninstalling:
CloseApplications=yes
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Messages]
; Shorter texts for the shortcut page (Inno's default repeats "additional tasks" several times):
WizardSelectTasks=Shortcuts
SelectTasksDesc=Choose where to add shortcuts.
SelectTasksLabel2=

[Tasks]
; Shortcut checkboxes (Start menu on by default, desktop off):
Name: "startmenuicon"; Description: "Add a Start menu shortcut"
Name: "desktopicon"; Description: "Add a desktop shortcut"; Flags: unchecked

[Files]
; Everything PyInstaller put in dist\Console Mode\ (the exe and its _internal folder):
Source: "..\dist\Console Mode\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start menu shortcut, only if its checkbox was ticked:
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: startmenuicon
; Desktop shortcut, only if its checkbox was ticked:
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
; "Launch Console Mode" checkbox on the last page of setup:
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
