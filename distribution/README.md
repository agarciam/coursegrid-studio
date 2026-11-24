# CourseGrid Studio 2.1.0 distribution

Download installers from the [v2.1.0 release](https://github.com/agarciam/coursegrid-studio/releases/tag/v2.1.0).

| Platform | Download |
| --- | --- |
| Windows x64 | [Windows setup](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe) |
| Ubuntu 24.04 LTS / Debian 13 amd64 | [Debian package](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/coursegrid-studio_2.1.0_amd64.deb) |

Both installers include Python and OR-Tools. See the [user guide](../user-guide/README.md#install-the-desktop-application) for installation and first run.

Download [SHA256SUMS](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/SHA256SUMS) into the same folder as the installers. A copy is also tracked [here](SHA256SUMS). On Linux, download both installers and run `sha256sum -c SHA256SUMS`, or verify only the Debian package with `grep 'coursegrid-studio_2.1.0_amd64.deb$' SHA256SUMS | sha256sum -c -`. On Windows run `Get-FileHash .\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe -Algorithm SHA256` in PowerShell and compare the entire hash with the matching entry in SHA256SUMS.

Installer binaries are GitHub Release assets, excluded from Git history. Existing local copies remain in this directory for uploading. Keep versioned release files unchanged; build into a separate directory.

To publish the release after pushing the source, open the repository's Releases page, choose Draft a new release, create tag `v2.1.0` targeting `main`, and attach the `.exe`, `.deb`, and `SHA256SUMS` from this directory before publishing. Download links above become available after publication.
