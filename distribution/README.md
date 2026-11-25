# CourseGrid Studio distribution

[Project overview](../README.md)

Download installers from the [v2.1.0 release](https://github.com/agarciam/coursegrid-studio/releases/tag/v2.1.0).

| Platform | Download |
| --- | --- |
| Windows x64 | [Windows setup](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe) |
| Ubuntu 24.04 LTS / Debian 13 amd64 | [Debian package](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/coursegrid-studio_2.1.0_amd64.deb) |

Both installers include Python and OR-Tools. See the [user guide](../user-guide/README.md#install-the-desktop-application) for installation and first run.

Download [SHA256SUMS](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/SHA256SUMS) into the same folder as the installers. A copy is also tracked [here](SHA256SUMS). On Linux, download both installers and run `sha256sum -c SHA256SUMS`, or verify only the Debian package with `grep 'coursegrid-studio_2.1.0_amd64.deb$' SHA256SUMS | sha256sum -c -`. On Windows run `Get-FileHash .\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe -Algorithm SHA256` in PowerShell and compare the entire hash with the matching entry in SHA256SUMS.

<a id="release-210" name="release-210"></a>

## Release 2.1.0

CourseGrid Studio 2.1.0 is the first release for Windows x64 and Ubuntu/Debian amd64. Both installers use the same application source and include:

- Desktop and CLI operations for Validate, Diagnose, and Solve.
- Objective and audit status, bounds, costs, weights, idle periods, model size, and timings.
- A Clear control for the displayed log, preserving input files and saved results.
- Excel and CSV inputs, synthetic examples, and editable templates.
- English and Spanish Google Forms intake scripts and administrative review.
- Audited Excel, CSV, and HTML timetable exports.
- Documented teaching cases and grouped/labelled encoding experiments.

Both installers and their matching SHA256SUMS are in this directory. Application version 2.1.0 is shared by the source, Python package, citation, and installers.

## Installation

Follow the [user guide](../user-guide/README.md#install-the-desktop-application). From the repository root on Linux:

```bash
cd distribution
sha256sum -c SHA256SUMS
sudo apt install ./coursegrid-studio_2.1.0_amd64.deb
coursegrid-studio-gui
```

On Windows, execute CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe and open CourseGrid Studio from Start. Close the desktop before reinstalling on either platform.

## Publishing the release

Installer binaries are GitHub Release assets and are excluded from Git history. Create release tag v2.1.0 at the source commit, use the title CourseGrid Studio 2.1.0, and attach both installers and SHA256SUMS from this directory. Use the feature list above as the release description. Download links require repository access when the repository is private.

---

Part of the [CourseGrid Studio](https://github.com/agarciam/coursegrid-studio) project.

Developed by Andrés García.

See the main repository for licensing and citation information.
