
## Licensing before commercial distribution

SuperCC's original code and documentation are CC0. Dependencies retain their
own licenses. Review [third-party notices](../THIRD_PARTY_NOTICES.md) and the
licenses directory. In particular, establish Microsoft runtime redistribution
rights for the exact files in a Windows build before publishing it. If those
rights are unclear, link users to Microsoft's official runtime installer and
verify the build excludes the corresponding Microsoft DLLs. Inno Setup's
license permits commercial use subject to its terms, and its publisher requests
commercial licenses. See the notices for links.

The future build specification excludes recognized VC++ runtime DLLs and
records their versions for the installer. Setup downloads the official
package directly from Microsoft when the registered runtime is too old or
missing. This avoids shipping Microsoft’s redistributable package ourselves.
The exact resulting bundle and installation still need testing and a
third-party license inventory before a release. Existing releases are
unchanged and have not been verified by these source changes.
