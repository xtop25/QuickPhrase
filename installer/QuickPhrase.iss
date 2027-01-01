#define MyAppName "QuickPhrase"
#define MyAppVersion "2.1.0"
#define MyAppPublisher "QuickPhrase"
#define MyAppExeName "QuickPhrase.exe"

[Setup]
AppId={{B1E4F6A2-3C95-4DA8-AB77-9B9A12A2D8F4}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\QuickPhrase
DefaultGroupName=QuickPhrase
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=QuickPhrase-Setup
SetupIconFile=..\assets\quickphrase.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
WizardSizePercent=110

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\QuickPhrase\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\QuickPhrase"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\QuickPhrase"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch QuickPhrase"; Flags: postinstall nowait skipifsilent
