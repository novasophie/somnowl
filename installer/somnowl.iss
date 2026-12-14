; Somnowl installer (Inno Setup 6). Build dist\Somnowl.exe first, then:
;   iscc /DAppVersion=1.0.0 installer\somnowl.iss   ->  dist\SomnowlSetup-1.0.0.exe

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{6C1E2B6A-5F0B-4E6B-9A8D-50AA7C0E1F31}
AppName=Somnowl
AppVersion={#AppVersion}
AppPublisher=Somnowl
AppPublisherURL=https://github.com/novasophie/somnowl
AppSupportURL=https://github.com/novasophie/somnowl/issues
DefaultDirName={localappdata}\Programs\Somnowl
DefaultGroupName=Somnowl
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
LicenseFile=..\TERMS.md
OutputDir=..\dist
OutputBaseFilename=SomnowlSetup-{#AppVersion}
SetupIconFile=somnowl.ico
UninstallDisplayIcon={app}\Somnowl.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; Flags: unchecked
Name: "autostart"; Description: "Start Somnowl when I sign in"; Flags: unchecked

[Files]
Source: "..\dist\Somnowl.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\TERMS.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Somnowl"; Filename: "{app}\Somnowl.exe"
Name: "{autodesktop}\Somnowl"; Filename: "{app}\Somnowl.exe"; Tasks: desktopicon

[Registry]
; Same value the app's own "Start with Windows" switch writes (somnowl/autostart.py).
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Somnowl"; ValueData: """{app}\Somnowl.exe"""; Tasks: autostart

[Run]
Filename: "{app}\Somnowl.exe"; Description: "Start Somnowl now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM Somnowl.exe"; Flags: runhidden; RunOnceId: "CloseSomnowl"

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  { an older copy may be running from the folder we're about to overwrite }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM Somnowl.exe', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { the app may have set this itself, so remove it whether or not the installer did }
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Somnowl');
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run', 'Somnowl');
    if not UninstallSilent then
      MsgBox('Somnowl was removed. Your log is still in ' + ExpandConstant('{localappdata}') +
        '\Somnowl - delete that folder if you also want to erase your data.', mbInformation, MB_OK);
  end;
end;
