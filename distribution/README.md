# CourseGrid Studio 2.1.0 distribution

Download installers from the [v2.1.0 release](https://github.com/agarciam/coursegrid-studio/releases/tag/v2.1.0).

| Platform | Download |
| --- | --- |
| Windows x64 | [Windows setup](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe) |
| Ubuntu 24.04 LTS / Debian 13 amd64 | [Debian package](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/coursegrid-studio_2.1.0_amd64.deb) |

Both installers include Python and OR-Tools. See the [user guide](../user-guide/README.md#install-the-desktop-application) for installation and first run.

Download [SHA256SUMS](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/SHA256SUMS) into the same folder as the installers. A copy is also tracked [here](SHA256SUMS). On Linux, download both installers and run `sha256sum -c SHA256SUMS`, or verify only the Debian package with `grep 'coursegrid-studio_2.1.0_amd64.deb$' SHA256SUMS | sha256sum -c -`. On Windows run `Get-FileHash .\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe -Algorithm SHA256` in PowerShell and compare the entire hash with the matching entry in SHA256SUMS.

## Latest release: 2.1.0, rebuilt 2026-11-24

Both local installers are built from the same updated source. Changes:

- Clear appears on the main toolbar and empties the log without deleting inputs/results.
- The status includes objective and audit; the log shows bounds, costs, weights, idle periods, model size, and timings.
- Validate reports input counts; Diagnose shows finding counts and explanations.
- The Save examples desktop button is removed. Use the supplied examples or the CLI examples command.
- The manuals describe every example, template, experiment factor, and output.

The version remains 2.1.0 for both platforms. Older local application builds have been removed. Both updated installers are kept in this directory; no installer copies are kept at the project root. Always verify the current SHA256SUMS, since older same-version downloads have different hashes.

## Install the current build

Close every existing CourseGrid Studio window. From the repository root on Linux:

```bash
cd distribution
sha256sum -c SHA256SUMS
sudo apt install --reinstall ./coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio-gui
```

On Windows, close the desktop, run this directory's updated setup, and reopen it from Start. The fresh interface has Clear beside Open result and no Save examples. An old running process must be closed even after reinstalling.

## Publish these files to GitHub

Binaries are release assets and ignored by Git. Commit and push the updated source and READMEs. Edit the existing v2.1.0 release and replace both installer assets plus SHA256SUMS together with the three files from this directory; update the release description with the notes above. Do not mix old checksums with new installers. If GitHub has locked the existing release as immutable, publish a new consistently versioned release instead; this working tree does not bypass that restriction.

These are local deliverables until uploaded. Existing GitHub downloads are not automatically replaced. The private repository's download links require repository access.

Both installers were built on Linux. The Linux payload and GUI can be exercised here; the Windows setup requires native installation/uninstallation verification on Windows before claiming a fully platform-tested release.
