; Inno Setup script for Anno 1800 Map Seed Explorer
; Build with packaging\build_release.ps1 (passes /DMyAppVersion=<version>).
; Manual build:
;   ISCC.exe /DMyAppVersion=1.0.0 packaging\installer.iss

#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif

#define MyAppName "Anno 1800 Map Seed Explorer"
#define MyAppShortName "Anno1800SeedExplorer"
#define MyAppPublisher "Christer Johansson"
#define MyAppExeName "Anno1800SeedExplorer.exe"

[Setup]
; Unique identifier for this application (keep unchanged between versions!)
AppId={{BFBBB0B6-FE18-4679-BE49-7132A906F674}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
VersionInfoVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}
VersionInfoDescription={#MyAppName} Setup
VersionInfoProductVersion={#MyAppVersion}
; Per-user install by default -> no UAC/admin prompt needed.
DefaultDirName={autopf}\{#MyAppShortName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=Anno1800SeedExplorer-Setup-{#MyAppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
; The app creates this named mutex while running (see run.py).
AppMutex=Anno1800SeedExplorerMutex

[Languages]
Name: "swedish"; MessagesFile: "compiler:Languages\Swedish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\{#MyAppShortName}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "Anno 1800 Map Seed Explorer"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "Anno 1800 Map Seed Explorer"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Only removes app-generated cache/logs if they happen to be inside the install dir.
; User data lives in %LOCALAPPDATA%\Anno1800SeedExplorer and is intentionally kept on uninstall.
Type: filesandordirs; Name: "{app}\user_data\cache"
Type: filesandordirs; Name: "{app}\user_data\logs"
