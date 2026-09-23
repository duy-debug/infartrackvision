[Setup]
AppName=CamVibSub
AppVersion=3.1
DefaultDirName={pf}\CamVibSub
DefaultGroupName=CamVibSub
ArchitecturesInstallIn64BitMode=x64
SolidCompression=yes

[Files]
Source: "dist\CamVibSub\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Run]
Filename: "{app}\CamVibSub.exe"; Description: "Mở CamVibSub ngay"; Flags: nowait postinstall skipifsilent

[Icons]
Name: "{group}\CamVibSub"; Filename: "{app}\CamVibSub.exe"
Name: "{commondesktop}\CamVibSub"; Filename: "{app}\CamVibSub.exe"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Tạo shortcut trên Desktop"
