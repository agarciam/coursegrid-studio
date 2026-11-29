# CourseGrid Studio 2.1.0 installers

Choose the installer for your operating system. Both include Python and OR-Tools.

| Platform | Installer |
| --- | --- |
| Windows x64 | [Download Windows setup (.exe)](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe) |
| Ubuntu 24.04 LTS or Debian 13 (amd64) | [Download Debian package (.deb)](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/coursegrid-studio_2.1.0_amd64.deb) |

For installation and first-run instructions, see the [user guide](../user-guide/CourseGrid_Studio_User_Guide.pdf#page=1).

## Verify your download

Save [SHA256SUMS](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/SHA256SUMS) alongside your installer and open a terminal in that folder. 

**Windows (PowerShell).** Run the command below and compare the full SHA-256 hash with the Windows installer entry in `SHA256SUMS`. They should match.

```powershell
Get-FileHash .\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe -Algorithm SHA256
```

**Linux.** To check just the Debian package, run the command below. A successful check prints the filename followed by `OK`.

```bash
grep 'coursegrid-studio_2.1.0_amd64.deb$' SHA256SUMS | sha256sum -c -
```

If you downloaded both installers, check them together with `sha256sum -c SHA256SUMS`.

<a name="release-210"></a>
<a name="release-210-link-2"></a>

## Release 2.1.0

This is the first release for Windows x64 and Ubuntu/Debian amd64. Both installers use the same application source.


Developed by Andrés García. For licensing and citation, see the [project overview](../README.md).
