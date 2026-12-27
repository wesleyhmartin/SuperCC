# Build with PyInstaller from the project root.
import re
from pathlib import Path
import pefile

root = Path(SPECPATH)
analysis = Analysis(
    [str(root / 'launch.pyw')], pathex=[str(root)],
    binaries=[],
    datas=[(str(root / 'DOCS.md'), '.'), (str(root / 'CHANGELOG.md'), '.'),
           (str(root / 'THIRD_PARTY_NOTICES.md'), '.'), (str(root / 'licenses'), 'licenses')],
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[],
    noarchive=False,
)
# Leave Microsoft VC++ redistributable libraries to the official prerequisite.
# Check both the destination and source names, including wheel-renamed files.
runtime = re.compile(r'^(?:vcruntime|msvcp|concrt|vcomp|vccorlib|mfc|mfcm)\d+.*\.dll$', re.I)
removed = [entry for entry in analysis.binaries
           if any(runtime.match(Path(name).name) for name in entry[:2])]
versions = []
for _, source, _ in removed:
    image = pefile.PE(source, fast_load=False)
    try:
        info = image.VS_FIXEDFILEINFO[0]
        versions.append((info.FileVersionMS >> 16, info.FileVersionMS & 0xffff,
                         info.FileVersionLS >> 16))
    finally:
        image.close()
if not versions:
    raise RuntimeError('No VC++ runtime version found for the installer prerequisite.')
major, minor, build = max(versions)
version_file = root / 'build' / 'SuperCC' / 'runtime-min.iss'
version_file.parent.mkdir(parents=True, exist_ok=True)
version_file.write_text(
    f'#define RuntimeMajor {major}\n#define RuntimeMinor {minor}\n#define RuntimeBuild {build}\n',
    encoding='ascii')
analysis.binaries = [entry for entry in analysis.binaries if entry not in removed]
archive = PYZ(analysis.pure)
exe = EXE(archive, analysis.scripts, analysis.binaries, analysis.datas, [],
          name='SuperCC', debug=False, bootloader_ignore_signals=False,
          strip=False, upx=False, console=False)
