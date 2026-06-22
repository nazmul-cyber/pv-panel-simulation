; ============================================================
; PV Panel Simulation - Inno Setup Installer Script
; ============================================================
; This creates a professional Windows installer (.exe) that:
;   - Installs the app to Program Files
;   - Creates Start Menu shortcut
;   - Optional desktop shortcut
;   - Uninstaller
;
; How to use:
; 1. Download and install Inno Setup (free): https://jrsoftware.org/isinfo.php
; 2. Open this .iss file in Inno Setup Compiler
; 3. Click "Compile" (or press F9)
; 4. The final installer will be created in the "Output" folder
;
; After building the installer once with PyInstaller (see build_exe.py),
; make sure the "dist\PV_Panel_Simulation" folder exists before compiling this.
;
; TO COMPILE:
; - Double click "Compile_Installer.bat" (after installing Inno Setup), or
; - Open this .iss in Inno Setup Compiler and press F9 (Compile)
; ============================================================

#define MyAppName "PV Panel Simulation"
#define MyAppVersion "1.0"
#define MyAppPublisher "Energy Science Dept"
#define MyAppExeName "PV_Panel_Simulation.exe"

[Setup]
; Set base directory so relative paths always work
SourceDir=.
AppId={{8F4A2C3B-7E1D-4F9A-9B2C-8E5D1A3F7B9C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=Output
OutputBaseFilename=PV_Panel_Simulation_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
LicenseFile=
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; This copies everything from the PyInstaller one-folder build
Source: "dist\PV_Panel_Simulation\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
