#define AppName "AnimaFace2D"
#define AppVersion "0.1.1"
[Setup]
AppId={{7CE64748-87FF-4A58-A16B-C7FE20A7802F}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AnimaFace2D
DefaultDirName={localappdata}\Programs\AnimaFace2D
DefaultGroupName=AnimaFace2D
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19041
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename=AnimaFace2D-{#AppVersion}-windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\AnimaFace2D.exe
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "..\dist\AnimaFace2D\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\AnimaFace2D"; Filename: "{app}\AnimaFace2D.exe"
Name: "{group}\Licenças e instruções"; Filename: "{app}\WINDOWS_DISTRIBUTION.md"

[Run]
Filename: "{app}\AnimaFace2D.exe"; Description: "Abrir AnimaFace2D"; Flags: nowait postinstall skipifsilent
