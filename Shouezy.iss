
#define MyAppName "Shouezy"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Shouezy"

[Setup]
AppId={{A8D7C2F1-91B4-4E63-9A20-5F8D3B7C6210}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}

DefaultDirName={autopf}\Shouezy
DefaultGroupName=Shouezy

OutputDir=release
OutputBaseFilename=Shouezy-Setup-{#MyAppVersion}

SetupIconFile=Shouezy\data\app_icon.ico
UninstallDisplayIcon={app}\Shouezy.exe

Compression=lzma2
SolidCompression=yes
WizardStyle=modern

PrivilegesRequired=admin

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "Shouezy\dist_v101\Shouezy\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Shouezy"; Filename: "{app}\Shouezy.exe"
Name: "{autodesktop}\Shouezy"; Filename: "{app}\Shouezy.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Shouezy.exe"; Description: "Launch Shouezy"; Flags: postinstall nowait skipifsilent

