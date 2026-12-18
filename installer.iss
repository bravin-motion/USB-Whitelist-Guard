[Setup]
AppName=USB Whitelist Guard
AppVersion=1.0
DefaultDirName={autopf}\USB Whitelist Guard
DefaultGroupName=USB Whitelist Guard
OutputBaseFilename=USBWhitelistGuard_Setup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\USBWhitelistGuard.exe

[Files]
Source: "dist\USBWhitelistGuard.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\USB Whitelist Guard"; Filename: "{app}\USBWhitelistGuard.exe"
Name: "{autodesktop}\USB Whitelist Guard"; Filename: "{app}\USBWhitelistGuard.exe"

[Registry]
; Automatically start when Windows boots
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "USBWhitelistGuard"; ValueData: """{app}\USBWhitelistGuard.exe"""

[Run]
Filename: "{app}\USBWhitelistGuard.exe"; Description: "Launch USB Whitelist Guard now"; Flags: nowait postinstall skipifsilent

[Code]
var
  SurveyPage: TInputOptionWizardPage;
  TeachersPage: TInputQueryWizardPage;
  AdminNotePage: TOutputMsgWizardPage;

procedure InitializeWizard;
begin
  // Step 1 of Survey: Choose protection profile
  SurveyPage := CreateInputOptionPage(
    wpSelectDir,
    'Quick Setup Survey',
    'Where will USB Whitelist Guard be used?',
    'Select the profile that best matches this computer:',
    True,
    False
  );
  SurveyPage.Add('School / Computer Lab (Strict Student USB Scanning)');
  SurveyPage.Add('Office Workstation (Productivity Documents Only)');
  SurveyPage.Add('Personal PC (Standard Protection)');
  SurveyPage.SelectedValueIndex := 0;

  // Step 2 of Survey: Teachers to consult if a student forgets the password
  TeachersPage := CreateInputQueryPage(
    SurveyPage.ID,
    'Authorized Teachers List',
    'Who should students consult for password help?',
    'Enter the names of the teachers (or lab assistants) students should contact if they do not know the password:'
  );
  TeachersPage.Add('Teacher 1:', False);
  TeachersPage.Add('Teacher 2:', False);
  TeachersPage.Add('Teacher 3:', False);

  // Step 3 of Survey: Explain Admin Password & Uninstall Protection
  AdminNotePage := CreateOutputMsgPage(
    TeachersPage.ID,
    'Administrator Security',
    'Important: Password & Uninstall Protection',
    'After installation finishes, USB Whitelist Guard will open and ask you to create your Administrator Password.' + #13#10 + #13#10 +
    'This password will be strictly required to:' + #13#10 +
    '  • Unlock Admin Mode or pause the Guard' + #13#10 +
    '  • Close the application' + #13#10 +
    '  • Permanently delete quarantined files' + #13#10 +
    '  • Uninstall the app from Windows Apps & features' + #13#10 + #13#10 +
    'If an Admin forgets the password, use the developer override password (oriwo123).'
  );
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  TeachersText: String;
  FilePath: String;
begin
  if CurStep = ssPostInstall then
  begin
    TeachersText := '';
    if Trim(TeachersPage.Values[0]) <> '' then
      TeachersText := TeachersText + '• ' + Trim(TeachersPage.Values[0]) + #13#10;
    if Trim(TeachersPage.Values[1]) <> '' then
      TeachersText := TeachersText + '• ' + Trim(TeachersPage.Values[1]) + #13#10;
    if Trim(TeachersPage.Values[2]) <> '' then
      TeachersText := TeachersText + '• ' + Trim(TeachersPage.Values[2]) + #13#10;

    if TeachersText <> '' then
    begin
      FilePath := ExpandConstant('{app}\teachers.txt');
      SaveStringToFile(FilePath, TeachersText, False);
    end;
  end;
end;

function InitializeUninstall(): Boolean;
var
  ResultCode: Integer;
  ExePath: String;
begin
  ExePath := ExpandConstant('{app}\USBWhitelistGuard.exe');
  if FileExists(ExePath) then
  begin
    if Exec(ExePath, '--verify-uninstall', '', SW_SHOW, ewWaitUntilTerminated, ResultCode) then
    begin
      if ResultCode = 0 then
        Result := True
      else
        Result := False;
    end
    else
    begin
      MsgBox('Could not verify Administrator Password. Uninstall blocked.', mbError, MB_OK);
      Result := False;
    end;
  end
  else
  begin
    Result := True;
  end;
end;