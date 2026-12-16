; Instalator PROLAB PDF (Inno Setup 6) - kojarzy pliki .pdf z programem
#define AppName "PROLAB PDF"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppExe "ProlabPDF.exe"

[Setup]
AppId={{6F3B2A41-7C1E-4E8B-9D2A-5A1B0C0D0001}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=PROLAB
DefaultDirName={autopf}\PROLAB PDF
DefaultGroupName=PROLAB PDF
OutputDir=dist
OutputBaseFilename=PROLAB_PDF_Setup_{#AppVersion}
SetupIconFile=prolab_pdf.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"

[Tasks]
Name: "desktopicon"; Description: "Utwórz skrót na pulpicie"; GroupDescription: "Skróty:"
Name: "assoc"; Description: "Otwieraj pliki PDF w PROLAB PDF"; GroupDescription: "Skojarzenia plików:"

[Files]
Source: "dist\ProlabPDF\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "prolab_pdf_doc.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\PROLAB PDF"; Filename: "{app}\{#AppExe}"
Name: "{group}\Odinstaluj PROLAB PDF"; Filename: "{uninstallexe}"
Name: "{autodesktop}\PROLAB PDF"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF"; ValueType: string; ValueName: ""; ValueData: "Dokument PDF (PROLAB PDF)"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\prolab_pdf_doc.ico"",0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF\Application"; ValueType: string; ValueName: "ApplicationName"; ValueData: "PROLAB PDF"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF\Application"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: """{app}\{#AppExe}"",0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF\shell\open"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "PROLAB PDF"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\PROLAB.PDF\shell\print\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" --print ""%1"""; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: none; ValueName: "PROLAB.PDF"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\.pdf"; ValueType: string; ValueName: ""; ValueData: "PROLAB.PDF"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\prolab_pdf_doc.ico"",0"
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Applications\{#AppExe}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""
Root: HKA; Subkey: "Software\PROLAB\PROLAB PDF\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "PROLAB PDF"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\PROLAB\PROLAB PDF\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Przeglądarka i edytor PDF"
Root: HKA; Subkey: "Software\PROLAB\PROLAB PDF\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pdf"; ValueData: "PROLAB.PDF"
Root: HKA; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "PROLAB PDF"; ValueData: "Software\PROLAB\PROLAB PDF\Capabilities"; Flags: uninsdeletevalue

[Run]
Filename: "{sys}\ie4uinit.exe"; Parameters: "-show"; Flags: runhidden skipifdoesntexist
Filename: "{app}\{#AppExe}"; Description: "Uruchom PROLAB PDF"; Flags: nowait postinstall skipifsilent
