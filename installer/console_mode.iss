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
; Big image on the Welcome and last pages, small icon top-right on the pages in between:
WizardImageFile=wizard-side.png
WizardSmallImageFile=wizard-small.png
; Pages: Welcome, install folder + shortcuts (always shown, also on updates), Ready, Installing, Finished
DisableWelcomePage=no
DisableDirPage=no
; Closes the app if it's open while installing or uninstalling:
CloseApplications=yes
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Messages]
; The install folder page also holds the shortcut checkboxes (added in [Code] below):
WizardSelectDir=Install location
SelectDirDesc=Choose where to install Console Mode and which shortcuts to add.

[Files]
; Everything PyInstaller put in dist\Console Mode\ (the exe and its _internal folder):
Source: "..\dist\Console Mode\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start menu shortcut, only if its checkbox was ticked:
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; Check: WantStartMenuShortcut
; Desktop shortcut, only if its checkbox was ticked:
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Check: WantDesktopShortcut

[Run]
; "Launch Console Mode" checkbox on the last page of setup:
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
// Shortcut checkboxes, placed under the install folder box (so folder and shortcuts share one page):
var
  StartMenuCheck, DesktopCheck: TNewCheckBox;

function NewShortcutCheck(Caption: String; Top: Integer; Checked: Boolean): TNewCheckBox;
begin
  Result := TNewCheckBox.Create(WizardForm);
  Result.Parent := WizardForm.SelectDirPage;
  Result.Caption := Caption;
  Result.Left := WizardForm.DirEdit.Left;
  Result.Top := Top;
  Result.Width := WizardForm.SelectDirPage.ClientWidth - Result.Left;
  Result.Height := ScaleY(17);
  Result.Checked := Checked;
end;

procedure InitializeWizard;
var
  Top: Integer;
begin
  // Ticked like the last install (first install: Start menu on, desktop off):
  Top := WizardForm.DirEdit.Top + WizardForm.DirEdit.Height + ScaleY(24);
  StartMenuCheck := NewShortcutCheck('Add a Start menu shortcut', Top, GetPreviousData('StartMenuShortcut', '1') = '1');
  DesktopCheck := NewShortcutCheck('Add a desktop shortcut', Top + ScaleY(24), GetPreviousData('DesktopShortcut', '0') = '1');
end;

function CheckValue(Check: TNewCheckBox): String;
begin
  if Check.Checked then Result := '1' else Result := '0';
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  // Remembers the choices for the next install or update:
  SetPreviousData(PreviousDataKey, 'StartMenuShortcut', CheckValue(StartMenuCheck));
  SetPreviousData(PreviousDataKey, 'DesktopShortcut', CheckValue(DesktopCheck));
end;

function WantStartMenuShortcut: Boolean;
begin
  Result := StartMenuCheck.Checked;
end;

function WantDesktopShortcut: Boolean;
begin
  Result := DesktopCheck.Checked;
end;

// "Ready to Install" summary: the install folder plus the shortcuts that will be added
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  Shortcuts: String;
begin
  if StartMenuCheck.Checked then Shortcuts := Shortcuts + Space + 'Start menu' + NewLine;
  if DesktopCheck.Checked then Shortcuts := Shortcuts + Space + 'Desktop' + NewLine;
  if Shortcuts = '' then Shortcuts := Space + 'None' + NewLine;
  Result := MemoDirInfo + NewLine + NewLine + 'Shortcuts:' + NewLine + Shortcuts;
end;
