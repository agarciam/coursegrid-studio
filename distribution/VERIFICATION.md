# Bilingual templates and review dropdown verification

Verified locally on 2026-11-26. Application version remains 2.1.0, following the repository release procedure. No commit, push, tag change, or GitHub Release publication was performed.

| Artifact | Local verification |
| --- | --- |
| `distribution/coursegrid-studio_2.1.0_amd64.deb` | Rebuilt; amd64/version 2.1.0 metadata checked; extracted documentation compared byte for byte; both bundled templates validated by the frozen CLI; desktop installer check passed (OPTIMAL, objective 0, audit passed, HTML, help/license, Clear). |
| `distribution/CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe` | Rebuilt with cached CPython/Tk/VC runtime and NSIS; PE32+ x64 checked; extracted application source, launcher, examples, both templates and complete user guide compared byte for byte with repository inputs. Native installation/execution/uninstallation remains unverified. |
| `distribution/SHA256SUMS` | Regenerated from these installers; both entries verified with sha256sum -c. |

Python: **72 passed**, including actual Tk controls, generated templates, existing examples, English/Spanish review normalization, text ID 001, equivalent objective costs, and importer/Apps Script mapping parity.

Apps Script: **18 passed** under Node with simulated Forms, Sheets, Properties, Utilities and locking services. Coverage includes both questionnaire languages, dropdown choices/ranges, Spanish worksheet/header aliases, Spanish setup on English sheets, repeated synchronization/setup, retained decisions/manual pairs, edited/deleted/superseded responses and leading-zero IDs. These tests do not contact Google services.

Live Google Sheet: **not tested**. Follow the short [manual test](../user-guide/forms/README.md#live-manual-check), including expected choices for each language, repeated synchronization, export, validation and scheduling.

Native Windows: run on a dedicated Windows x64 machine, in administrator PowerShell:

```powershell
.\source\packaging\windows\test-setup.ps1 -Setup .\distribution\CourseGrid_Studio_2.1.0_Windows_x64_Setup.exe
```

Build commands and supported vendor inputs remain documented in [source/README.md](../source/README.md#build-the-windows-x64-setup). The Linux CI workflow is `.github/workflows/linux-deb.yml`. Both builds completed here using the existing interpreter and cached tools; no platform build blocker remains.

Before replacing public v2.1.0 assets, review the existing release/tag against the intended source commit. The repository procedure retains the existing version and requires source/tag/assets to describe the same reviewed build. Native Windows and live Google Sheets checks remain release verification work for their respective environments.
