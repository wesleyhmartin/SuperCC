# SuperCC Windows installer

## Build

The portable executable is built with PyInstaller. Inno Setup 6 compiles
`installer/SuperCC.iss` into `release/SuperCC-Setup.exe`, embedding
`dist/SuperCC.exe`. Run `./build.ps1 -Installer` after installing the
Python build requirements and Inno Setup. Pass `-InnoCompiler <path>`
if the compiler is outside the usual locations.

## Installation behavior

- Offer current-user and all-user installation. Default to current user.
- Use the default application directory without a folder prompt.
- Offer Desktop and Start menu shortcuts, both initially unchecked.
- Enable the Ctrl+Alt+C choice only when a shortcut is selected. It is
  initially preferred when a shortcut is selected. If both shortcuts are
  selected, the Desktop shortcut carries the hotkey.
- Launch SuperCC automatically after installation.
- The registered uninstall command opens one confirmation dialog. Removing
  settings, variables and history for the current account is unchecked by
  default. Uninstall then runs without a completion dialog.

The app stores state under `%LOCALAPPDATA%\SuperCC\state.json`. The
uninstall option deletes that file only. It leaves older CalcConvert state
and other accounts' data untouched. Directly running the generated
`unins*.exe` without the registered command uses Inno's default prompt.
The registered uninstall command adds `/SuperCCInteractive` to Inno's
silent switches to display the custom confirmation first.

## Verification

The Python tests and portable executable self-test can be run with
`python -m unittest` and `SuperCC.exe --self-test`. Successful compilation
checks the installer script syntax. Interactive installation and uninstall
should also be tested in a disposable Windows account or VM before a
production deployment.

## Reuse

For another project, change the app ID, name, version, executable path and
state-file location in the script. Keep the app ID stable across upgrades.
Review the uninstall data path carefully before reusing the deletion code.
Inno's documentation covers [installation scope](https://jrsoftware.org/ishelp/topic_setup_privilegesrequiredoverridesallowed.htm),
[shortcuts](https://jrsoftware.org/ishelp/topic_iconssection.htm) and
[uninstaller parameters](https://jrsoftware.org/ishelp/topic_uninstcmdline.htm).

## Microsoft runtime prerequisite

The installer checks for the x64 Visual C++ v14 runtime. If missing or too old, it
downloads the official package from Microsoft and opens Microsoft’s installer.
Internet access and administrator permission may be required. Installation
stops if the runtime cannot be installed. The portable build requires the
runtime to be installed separately.

The build specification records the highest major, minor and build version of
the excluded runtime DLLs. Setup compares that version with the registered
runtime. Run the build script before compiling the installer so it generates
build\SuperCC\runtime-min.iss. Test on a clean Windows machine.
