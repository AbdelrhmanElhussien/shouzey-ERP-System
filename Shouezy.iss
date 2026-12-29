
#define MyAppName "Shouezy"
#define MyAppVersion "1.0.2"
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
; Application files - exclude database to preserve existing customer data
Source: "Shouezy\dist_v102\Shouezy\*"; DestDir: "{app}"; Excludes: "data\shouezy.db,data\backups\*"; Flags: ignoreversion recursesubdirs createallsubdirs

; Install database only if it does not already exist
Source: "Shouezy\data\shouezy.db"; DestDir: "{app}\data"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\Shouezy"; Filename: "{app}\Shouezy.exe"
Name: "{autodesktop}\Shouezy"; Filename: "{app}\Shouezy.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Shouezy.exe"; Description: "Launch Shouezy"; Flags: postinstall nowait skipifsilent
