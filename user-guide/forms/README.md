# Bilingual Forms review

Start with [English template](../examples/template.xlsx), then [Spanish template](../examples/template_spanish.xlsx). Both validate and solve directly. Import all tabs into a new Google spreadsheet. Populate the catalogs before setup. Keep identifiers as text, including leading zeros.

Use the authoritative [setup and export procedure](../README.md#set-up-the-questionnaire). Run `setupIntake` for English or `setupIntakeSpanish` for Spanish with either template. Copy both Intake.gs and Review.gs into the spreadsheet's Apps Script project and enable the Sheets advanced service. Setup language controls the questionnaire and review choices independently of browser/account language.

Setup and Sync responses apply dropdowns to every existing and future review row:

| Field | English | Spanish |
| --- | --- | --- |
| availability.decision | PENDING, AVAILABLE, PREFERENCE, BLOCK | PENDIENTE, DISPONIBLE, PREFERENCIA, BLOQUEO |
| eligibility.status | PENDING, APPROVED, REJECTED | PENDIENTE, APROBADO, RECHAZADO |
| reception.allow_duplicate_subjects | 0, 1 | 0, 1 |

PENDING is an introductory state requiring review, not approval. Choose an availability decision for each slot and approve/reject subject requests. Use 1 only for an explicitly reviewed duplicate-subject exception, otherwise 0 or blank. Reception status (OK, ERROR, NO_RESPONSE), IDs, dates, errors, ranks, experience and answers are generated; detail is free text. Availability BLOCK prohibits teaching; PREFERENCE applies the configured avoidance penalty. Dropdowns allow legacy canonical values so existing decisions remain usable.

Unchanged response revisions retain decisions. Edited/new submissions reset their response decisions; deleted and superseded responses disappear. Manual eligibility rows remain. Do not delete the saved script properties or recreate the linked form when updating scripts.

After review, download Microsoft Excel (.xlsx), open it in CourseGrid Studio, run Validate, then Solve. Exported Spanish choices normalize to the same scheduling inputs even when the worksheet headers are English. CSV/manual input can still use the documented codes.

## Live manual check

Local tests simulate Google services; no live Google Sheet was verified. For each template, set up the matching language, submit a response, synchronize twice, and confirm one current record per slot/request. English questionnaire availability is Available / Prefer to avoid / Unavailable; Spanish is Disponible / Prefiero evitarlo / No disponible. Experience is YES / NO / UNDECLARED, then Sí, la he impartido / No la he impartido / Sin declarar.

Check the dropdown values above. Select AVAILABLE/PREFERENCE/BLOCK (Spanish DISPONIBLE/PREFERENCIA/BLOQUEO), approve a subject (APPROVED/APROBADO), synchronize again and verify preservation. Export, validate and solve equivalent offers: restrictions and objective costs must match. Edit the response and verify decisions return to PENDING/PENDIENTE; delete it and verify NO_RESPONSE. Repeat Spanish setup on template.xlsx to test mixed headers. Use a text ID 001 throughout and verify it remains 001 in the export.
