#define MyApp "Bangla Voice Typing"
#define MyExe "BanglaVoiceTyping.exe"

[Setup]
AppId={{B7A1C2D4-5E6F-4A8B-9C0D-1E2F3A4B5C6D}
AppName={#MyApp}
AppVersion=1.0
AppPublisher=Bangla Voice Typing
DefaultDirName={autopf}\BanglaVoiceTyping
DefaultGroupName={#MyApp}
DisableProgramGroupPage=no
DisableDirPage=no
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=BanglaVoiceTyping-Setup
SetupIconFile=assets\logo.ico
UninstallDisplayIcon={app}\{#MyExe}
UninstallDisplayName={#MyApp}
WizardStyle=modern
WizardImageFile=assets\wizard.bmp
WizardSmallImageFile=assets\wizard_small.bmp
InfoBeforeFile=info.txt
Compression=lzma2/fast
SolidCompression=no
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Desktop shortcut বানান (ডেস্কটপে আইকন)"; GroupDescription: "Shortcuts:"
Name: "startupicon"; Description: "Windows চালু হলে নিজে থেকে চালু হোক (Start with Windows)"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "dist\BanglaVoiceTyping\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\{#MyApp}"; Filename: "{app}\{#MyExe}"
Name: "{group}\Uninstall {#MyApp}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyApp}"; Filename: "{app}\{#MyExe}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "BanglaVoiceTyping"; ValueData: """{app}\{#MyExe}"""; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
Filename: "{app}\{#MyExe}"; Description: "এখনই চালু করুন (Launch now)"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#MyExe}"; Flags: runhidden; RunOnceId: "KillApp"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var R: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM {#MyExe}', '', SW_HIDE, ewWaitUntilTerminated, R);
  Result := '';
end;
