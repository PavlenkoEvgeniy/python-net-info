; Inno Setup script for the Net Info Windows installer.
; Build with:
;   ISCC.exe /DMyAppVersion=0.1.0 /DRepoRoot=<repo> \
;       /DSourceExe=<repo>\dist\NetInfo-windows.exe \
;       /DOutputDir=<repo>\dist\installers packaging\windows\net-info.iss

#define MyAppName "Net Info"
#define MyAppPublisher "Pavlenko Evgeniy"
#define MyAppURL "https://github.com/PavlenkoEvgeniy/python-net-info"

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#ifndef RepoRoot
  #define RepoRoot "."
#endif
#ifndef SourceExe
  #define SourceExe "dist\NetInfo-windows.exe"
#endif
#ifndef OutputDir
  #define OutputDir "dist\installers"
#endif

[Setup]
AppId={{C3F5F0A8-2B7D-4E61-9A54-8D1E6C2B7F03}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\Net Info
DefaultGroupName=Net Info
DisableProgramGroupPage=yes
PrivilegesRequired=admin
OutputDir={#OutputDir}
OutputBaseFilename=NetInfo-{#MyAppVersion}-windows-setup
SetupIconFile={#RepoRoot}\assets\icon.ico
UninstallDisplayIcon={app}\NetInfo.exe
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
VersionInfoVersion={#MyAppVersion}.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "{#SourceExe}"; DestDir: "{app}"; DestName: "NetInfo.exe"; Flags: ignoreversion
Source: "{#RepoRoot}\LICENSE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Net Info"; Filename: "{app}\NetInfo.exe"
Name: "{autodesktop}\Net Info"; Filename: "{app}\NetInfo.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NetInfo.exe"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
