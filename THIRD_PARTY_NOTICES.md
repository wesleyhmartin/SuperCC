# Third-party notices

SuperCC's original code and documentation are dedicated under CC0 1.0
Universal to the extent the authors hold the relevant rights. Third-party
components retain their own licenses. CC0 does not cover them or grant rights
to third-party trademarks. Commercial use of SuperCC is permitted subject to
those separate terms.

## Runtime components

- Python uses the PSF License and historical and incorporated-component terms.
  See licenses/Python-3.14.txt and https://docs.python.org/3.14/license.html.
  Official Windows Python binaries have additional Microsoft code conditions.
  See https://github.com/python/cpython/blob/3.14/PC/crtlicense.txt and the
  license supplied with the exact Python distribution. Those conditions do not
  automatically license every Microsoft DLL collected by a packaging tool.
- wxPython and wxWidgets use the wxWindows Library Licence with a binary
  exception. See licenses/wxPython-4.4.txt and licenses/wxWidgets-3.4.txt.
  https://wxpython.org/pages/license/index.html
- OpenSSL 3 uses Apache License 2.0. See licenses/OpenSSL-3.0.txt. Preserve
  applicable copyright and NOTICE information supplied with the actual build.
- Microsoft Visual C++ runtime files remain Microsoft code. Microsoft limits
  redistribution of its redistributable packages and individual binaries to
  licensed Visual Studio users under the applicable terms. Check the exact
  source and license for each file, including files supplied with Python or
  wxPython. Do not assume PyInstaller grants redistribution rights.
  https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files

## Build tools

- PyInstaller uses GPL terms with an exception allowing application bundles
  under other terms, subject to dependency licenses.
  https://pyinstaller.org/en/stable/license.html
- Inno Setup's license permits commercial use subject to its conditions.
  Preserve the copyright and website notices in binary redistributions and
  do not misrepresent its origin. See licenses/Inno-Setup-6.txt. The publisher
  requests commercial users purchase a license. Its purchase terms supplement
  the license text. Review the terms for the version used.
  https://jrsoftware.org/inno-setup/purchase
  https://jrsoftware.org/inno-setup/purchase/terms

## Release checklist

Before distributing a new build, record the exact Python, wxPython, wxWidgets,
PyInstaller and installer versions. Compare the actual bundled files against
their licenses and preserve all required copyright, license and NOTICE files,
including separately licensed wxWidgets dependencies. Replace the reference
texts above when dependency versions change. Ship this file and the licenses
directory with both the portable and installed distributions.

For Microsoft runtime DLLs, establish redistribution rights for the exact
files before publishing. If rights cannot be established, use a packaging
configuration that excludes redistributable Microsoft DLLs and direct users to
Microsoft's official runtime download. Test the resulting app on a clean
Windows system with the required runtime installed.
https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

Existing release binaries have not been audited or changed by this notice.
This is a compliance checklist, not legal advice.
