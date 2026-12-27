#define AppVersion "2.0.0"
#include "..\build\SuperCC\runtime-min.iss"

[Setup]
AppId=SuperCC
AppName=SuperCC
AppVersion={#AppVersion}
DefaultDirName={autopf}\SuperCC
DisableDirPage=yes
UsePreviousAppDir=no
DefaultGroupName=SuperCC
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
UsePreviousPrivileges=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=SuperCC-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=SuperCC
UninstallDisplayIcon={app}\SuperCC.exe

[Files]
Source: "..\dist\SuperCC.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{autodesktop}\SuperCC"; Filename: "{app}\SuperCC.exe"; WorkingDir: "{app}"; HotKey: "ctrl+alt+c"; Check: DesktopWithHotkey
Name: "{autodesktop}\SuperCC"; Filename: "{app}\SuperCC.exe"; WorkingDir: "{app}"; Check: DesktopWithoutHotkey
Name: "{autoprograms}\SuperCC"; Filename: "{app}\SuperCC.exe"; WorkingDir: "{app}"; HotKey: "ctrl+alt+c"; Check: MenuWithHotkey
Name: "{autoprograms}\SuperCC"; Filename: "{app}\SuperCC.exe"; WorkingDir: "{app}"; Check: MenuWithoutHotkey

[Run]
Filename: "{app}\SuperCC.exe"; Description: "Launch SuperCC"; Flags: nowait runasoriginaluser

[Code]
var
  Shortcuts: TInputOptionWizardPage;
  RuntimeDownload: TDownloadWizardPage;
  HotkeyWanted, HotkeyEnabled, RemoveUserData: Boolean;

function HasVisualCppRuntime: Boolean;
var
  Installed, Major, Minor, Build: Cardinal;
begin
  Result := False;
  if not RegQueryDWordValue(HKLM64,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
    'Installed', Installed) then Exit;
  if Installed <> 1 then Exit;
  if not RegQueryDWordValue(HKLM64,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
    'Major', Major) then Exit;
  if not RegQueryDWordValue(HKLM64,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
    'Minor', Minor) then Exit;
  if not RegQueryDWordValue(HKLM64,
    'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64',
    'Bld', Build) then Exit;
  Result := (Major > {#RuntimeMajor}) or
    ((Major = {#RuntimeMajor}) and (Minor > {#RuntimeMinor})) or
    ((Major = {#RuntimeMajor}) and (Minor = {#RuntimeMinor}) and
     (Build >= {#RuntimeBuild}));
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ExitCode: Integer;
begin
  Result := '';
  if HasVisualCppRuntime then Exit;
  try
    RuntimeDownload.Show;
    try
      RuntimeDownload.Clear;
      RuntimeDownload.Add('https://aka.ms/vc14/vc_redist.x64.exe',
        'vc_redist.x64.exe', '');
      RuntimeDownload.Download;
    finally
      RuntimeDownload.Hide;
    end;
    if not ShellExec('runas', ExpandConstant('{tmp}\vc_redist.x64.exe'),
      '/install /norestart', '', SW_SHOWNORMAL, ewWaitUntilTerminated, ExitCode) then
      Result := 'The Microsoft Visual C++ runtime installation could not be started.'
    else if ExitCode = 3010 then
      Result := 'Restart Windows to finish installing the Microsoft Visual C++ runtime, then run Setup again.'
    else if not HasVisualCppRuntime then
      Result := 'The Microsoft Visual C++ runtime installation did not complete.';
  except
    Result := 'Could not download or install the Microsoft Visual C++ runtime. ' +
      GetExceptionMessage;
  end;
end;

procedure UpdateHotkey(Sender: TObject);
var
  CanEnable: Boolean;
begin
  if HotkeyEnabled then
    HotkeyWanted := Shortcuts.Values[2];
  CanEnable := Shortcuts.Values[0] or Shortcuts.Values[1];
  Shortcuts.CheckListBox.ItemEnabled[2] := CanEnable;
  Shortcuts.Values[2] := CanEnable and HotkeyWanted;
  HotkeyEnabled := CanEnable;
end;

procedure InitializeWizard;
begin
  RuntimeDownload := CreateDownloadPage('Microsoft Visual C++ runtime',
    'Downloading the runtime from Microsoft.', nil);
  Shortcuts := CreateInputOptionPage(wpSelectDir, 'Shortcuts',
    'Choose where to create shortcuts',
    'Ctrl+Alt+C requires a Desktop or Start menu shortcut.', False, False);
  Shortcuts.Add('Desktop shortcut');
  Shortcuts.Add('Start menu shortcut');
  Shortcuts.Add('Enable Ctrl+Alt+C');
  Shortcuts.Values[0] := False;
  Shortcuts.Values[1] := False;
  HotkeyWanted := True;
  HotkeyEnabled := False;
  Shortcuts.Values[2] := False;
  Shortcuts.CheckListBox.ItemEnabled[2] := False;
  Shortcuts.CheckListBox.OnClickCheck := @UpdateHotkey;
end;

function DesktopWithHotkey: Boolean;
begin
  Result := Shortcuts.Values[0] and Shortcuts.Values[2];
end;
function DesktopWithoutHotkey: Boolean;
begin
  Result := Shortcuts.Values[0] and not Shortcuts.Values[2];
end;
function MenuWithHotkey: Boolean;
begin
  Result := Shortcuts.Values[1] and Shortcuts.Values[2] and not Shortcuts.Values[0];
end;
function MenuWithoutHotkey: Boolean;
begin
  Result := Shortcuts.Values[1] and (not Shortcuts.Values[2] or Shortcuts.Values[0]);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Root: Integer;
begin
  if CurStep = ssPostInstall then begin
    if IsAdminInstallMode then Root := HKLM else Root := HKCU;
    { Registered uninstall uses a single custom confirmation, then runs silently. }
    RegWriteStringValue(Root,
      'Software\Microsoft\Windows\CurrentVersion\Uninstall\SuperCC_is1',
      'UninstallString', '"' + ExpandConstant('{uninstallexe}') +
      '" /VERYSILENT /SUPPRESSMSGBOXES /SuperCCInteractive');
  end;
end;

function InteractiveUninstall: Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/SuperCCInteractive') = 0 then Result := True;
end;

function InitializeUninstall: Boolean;
var
  Form: TSetupForm;
  Prompt: TNewStaticText;
  Check: TNewCheckBox;
  YesButton, CancelButton: TNewButton;
begin
  Result := True;
  RemoveUserData := False;
  if not InteractiveUninstall then Exit;
  Form := CreateCustomForm(420, 150, False, False);
  try
    Form.Caption := 'Uninstall SuperCC';
    Form.Position := poScreenCenter;
    Prompt := TNewStaticText.Create(Form);
    Prompt.Parent := Form;
    Prompt.Left := ScaleX(16);
    Prompt.Top := ScaleY(18);
    Prompt.Caption := 'Uninstall SuperCC from this computer?';
    Check := TNewCheckBox.Create(Form);
    Check.Parent := Form;
    Check.Left := ScaleX(16);
    Check.Top := ScaleY(51);
    Check.Width := ScaleX(390);
    Check.Caption := 'Remove settings, variables and history for this account';
    Check.Checked := False;
    YesButton := TNewButton.Create(Form);
    YesButton.Parent := Form;
    YesButton.Left := ScaleX(210);
    YesButton.Top := ScaleY(103);
    YesButton.Width := ScaleX(92);
    YesButton.Caption := 'Uninstall';
    YesButton.ModalResult := mrYes;
    YesButton.Default := True;
    CancelButton := TNewButton.Create(Form);
    CancelButton.Parent := Form;
    CancelButton.Left := ScaleX(312);
    CancelButton.Top := ScaleY(103);
    CancelButton.Width := ScaleX(92);
    CancelButton.Caption := 'Cancel';
    CancelButton.ModalResult := mrCancel;
    CancelButton.Cancel := True;
    Result := Form.ShowModal = mrYes;
    if Result then RemoveUserData := Check.Checked;
  finally
    Form.Free;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and RemoveUserData then begin
    DeleteFile(ExpandConstant('{localappdata}\SuperCC\state.json'));
    RemoveDir(ExpandConstant('{localappdata}\SuperCC'));
  end;
end;
