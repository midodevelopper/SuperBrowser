; Super Browser Installer - Inno Setup Script
;
; This creates a Windows installer that:
; - Installs all Super Browser components
; - Registers the NativeShim Windows service
; - Creates Start Menu shortcuts
; - Sets up uninstaller
;
; Build with: iscc installer.iss

#define MyAppName "Super Browser"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "Super Browser Team"
#define MyAppURL "https://superbrowser.example.com"
#define MyAppExeName "superbrowser.exe"
#define MyServiceName "SuperBrowserNativeShim"

[Setup]
; Application identification
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/support
AppUpdatesURL={#MyAppURL}/updates
DefaultDirName={commonpf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes

; Output configuration
OutputDir=..\dist\installer
OutputBaseFilename=SuperBrowserSetup-{#MyAppVersion}
Compression=lzma2/ultra64
SolidCompression=yes

; Privileges
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog

; Windows version requirements
MinVersion=10.0

; Installer appearance
WizardStyle=modern
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\superbrowser.exe

; License
; LicenseFile=..\LICENSE.txt

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Full installation"
Name: "compact"; Description: "Compact installation (no native components)"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
Name: "main"; Description: "Super Browser Engine"; Types: full compact custom; Flags: fixed
Name: "native"; Description: "Native Components (NativeShim, OSHelper)"; Types: full
Name: "service"; Description: "Install NativeShim as Windows Service"; Types: full

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "registerservice"; Description: "Register NativeShim Windows Service"; Components: service; GroupDescription: "Service Configuration:"

[Files]
; Main application
Source: "..\dist\superbrowser\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: main

; Native components
Source: "..\dist\native\native-shim.exe"; DestDir: "{app}\native"; Flags: ignoreversion; Components: native
Source: "..\dist\native\os-helper.exe"; DestDir: "{app}\native"; Flags: ignoreversion; Components: native

; PowerShell scripts
Source: "..\dist\scripts\*"; DestDir: "{app}\scripts"; Flags: ignoreversion recursesubdirs; Components: native

; Static files
Source: "..\dist\static\*"; DestDir: "{app}\static"; Flags: ignoreversion recursesubdirs; Components: main

; Version file
Source: "..\dist\VERSION"; DestDir: "{app}"; Flags: ignoreversion; Components: main

[Dirs]
; Data directory for database
Name: "{commonappdata}\SuperBrowser\data"; Permissions: users-modify
Name: "{commonappdata}\SuperBrowser\profiles"; Permissions: users-modify
Name: "{commonappdata}\SuperBrowser\logs"; Permissions: users-modify

[Icons]
; Start Menu
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"

; Desktop
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
; Post-install: Register service
Filename: "sc.exe"; Parameters: "create {#MyServiceName} binPath= ""{app}\native\native-shim.exe --service"" start= manual DisplayName= ""Super Browser Network Shim"""; Flags: runhidden; Tasks: registerservice
Filename: "sc.exe"; Parameters: "description {#MyServiceName} ""Network-level fingerprinting service for Super Browser"""; Flags: runhidden; Tasks: registerservice
Filename: "sc.exe"; Parameters: "failure {#MyServiceName} reset= 86400 actions= restart/5000/restart/10000/restart/30000"; Flags: runhidden; Tasks: registerservice

; Launch application after install
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Pre-uninstall: Stop and remove service
Filename: "sc.exe"; Parameters: "stop {#MyServiceName}"; Flags: runhidden; RunOnceId: "StopService"
Filename: "sc.exe"; Parameters: "delete {#MyServiceName}"; Flags: runhidden; RunOnceId: "DeleteService"

[UninstallDelete]
; Clean up data directories (optional - user may want to keep data)
; Type: filesandordirs; Name: "{commonappdata}\SuperBrowser"

[Code]
// Custom code for installation logic

function IsServiceInstalled(): Boolean;
var
  ResultCode: Integer;
begin
  // Check if service exists
  Result := Exec('sc.exe', 'query ' + ExpandConstant('{#MyServiceName}'), '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
end;

function StopService(): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec('sc.exe', 'stop ' + ExpandConstant('{#MyServiceName}'), '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    // Stop service if running before installation
    if IsServiceInstalled() then
    begin
      StopService();
      Sleep(2000); // Wait for service to stop
    end;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  // Check for running instances
  Result := '';

  // Could add check for running superbrowser.exe process here
end;

function InitializeSetup(): Boolean;
begin
  Result := True;

  // Check Windows version
  if not IsWin64 then
  begin
    MsgBox('Super Browser requires 64-bit Windows 10 or later.', mbError, MB_OK);
    Result := False;
  end;
end;
