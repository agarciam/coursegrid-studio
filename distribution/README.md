# CourseGrid Studio 2.1.0 installers

Choose the installer for your operating system. Both include Python and OR-Tools.

| Platform | Installer |
| --- | --- |
| Windows x64 | [Download Windows setup (.exe)](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe) |
| Ubuntu 24.04 LTS or Debian 13 (amd64) | [Download Debian package (.deb)](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/coursegrid-studio_2.1.0_amd64.deb) |

For installation and first-run instructions, see the [user guide](../user-guide/Tutorial.pdf#nameddest=install-reinstall-or-uninstall-coursegrid-studio). If the repository is private, sign in with an account that has access to the [v2.1.0 release](https://github.com/agarciam/coursegrid-studio/releases/tag/v2.1.0).

## Verify your download

Save [SHA256SUMS](https://github.com/agarciam/coursegrid-studio/releases/download/v2.1.0/SHA256SUMS) alongside your installer and open a terminal in that folder. The repository also includes a [copy of SHA256SUMS](SHA256SUMS).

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

- **Prepare input.** Import an Excel workbook or CSV tables, or start with a synthetic example.
- **Build a timetable.** Use Validate, Diagnose, and Solve from the desktop or command line. In the desktop app, **Clear** clears the displayed log and preserves input files and saved results.
- **Review and export results.** Inspect the objective value, bound, audit status, costs, weights, idle periods, model size, and timings. Export audited timetables in Excel, CSV, or HTML.
- **Explore the model.** Follow the documented teaching cases and compare the grouped and labelled session encodings.

## Bilingual templates and review dropdowns

Each installer includes two editable templates, one in [English](../user-guide/examples/template.xlsx) and one in [Spanish](../user-guide/examples/template_spanish.xlsx). Each contains a minimal case you can solve immediately.

For instructor intake, use either template with the Google Forms scripts. Setup creates the administrative review sheets automatically. These templates replace the separate legacy intake workbooks. For language selection, review dropdowns, updates, export, and verification, follow the [questionnaire workflow](../user-guide/Tutorial.pdf#nameddest=create-a-google-form-for-instructor-intake-optional).

<a name="publishing-the-release"></a>

Developed by Andrés García. For licensing and citation, see the [project overview](../README.md).
