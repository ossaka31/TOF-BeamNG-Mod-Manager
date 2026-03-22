; ═══════════════════════════════════════════════════════════
; TOF BeamNG Mod Manager — Inno Setup Installer Script
; ═══════════════════════════════════════════════════════════
; Inno Setup 6+ gereklidir: https://jrsoftware.org/isinfo.php

#define MyAppName "TOF BeamNG Mod Manager"
#define MyAppVersion "1.0"
#define MyAppPublisher "OSAKA"
#define MyAppExeName "TOF BeamNG Mod Manager.exe"

[Setup]
AppId={{F3A7B2C1-9D4E-4F8A-B6C5-2E1D0A9F8B7C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=TOF_BeamNG_Mod_Manager_Setup
SetupIconFile=src\favicon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
VersionInfoVersion=1.0.0.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=BeamNG.drive Mod Manager
VersionInfoProductName={#MyAppName}

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur"; GroupDescription: "Ek görevler:"; Flags: checkedonce

[Files]
; PyInstaller dist klasöründen tüm dosyaları kopyala
Source: "C:\temp\beamng_dist2\TOF BeamNG Mod Manager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} Kaldır"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "TOF BeamNG Mod Manager'ı başlat"; Flags: nowait postinstall skipifsilent

[Code]
// WebView2 Runtime kontrolü — yoksa kurulum sonrası uyarı göster
function IsWebView2Installed: Boolean;
var
  RegValue: String;
begin
  Result := RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', RegValue)
            or RegQueryStringValue(HKLM, 'Software\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', RegValue)
            or RegQueryStringValue(HKLM, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', RegValue);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    if not IsWebView2Installed then
    begin
      MsgBox('Microsoft Edge WebView2 Runtime bulunamadı.' + #13#10 +
             'Uygulama düzgün çalışabilmesi için WebView2 gereklidir.' + #13#10#13#10 +
             'Lütfen Microsoft Edge tarayıcısını yükleyin veya' + #13#10 +
             'https://developer.microsoft.com/en-us/microsoft-edge/webview2/ adresinden indirin.',
             mbInformation, MB_OK);
    end;
  end;
end;
