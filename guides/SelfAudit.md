# Self audit and debug record

Date: 10 December 2026. Scope: everything built in this prototype.

## Method

Automated tests (21), a browser walkthrough of all 21 pages, upload and analysis trials with the real Zambia cohort files and with planted bad files, a server mode browser test with an offline queue, a one command launch, and checks of privacy, file names, metadata and text style.

## Defects found and fixed

| Defect | Effect | Fix |
|---|---|---|
| Script syntax error (missing brace) | Sign in page showed no demo buttons | Fixed, scripts now parse in CI |
| Excel reader used an undeclared variable | Every xlsx upload failed | Declared it, retested with the real workbook and all templates |
| Slow page overwrote the page the user opened next | Data page showed Overview in server mode | Added a request counter so stale pages are discarded |
| Import report listed empty columns as filled | Misleading report | Lists only columns that hold values |
| Browser CD4 rule missed the unit factor | Would flag all records in the browser quality check | Aligned with the Python rule (lymphocytes in 10^9/L times 1000) |
| Document control page crashed on uploaded data | Page unusable | Fixed the data origin list type |
| Workspace list and banner stale after import | Showed 0 participants and said data were generated | Rebuilt list after import; banner now depends on the workspace |
| Ensemble overconfident (0.89 predicted against 0.66 observed in the top band) | Scorecards too sure | Added Platt calibration on cross fitted scores; Brier score improved in every arm tested; calibration bands now track observed rates |
| Missing quality control readiness module | Module list incomplete | Added |
| Imputation test failed under pandas 3 | Quality control step lost | Copy of array made writable |
| Edit distance linking flagged sequential codes | False duplicates | Removed; code variant and profile checks remain |
| State count chosen too coarsely | Hidden structure missed | Finest k within 0.05 silhouette of best |
| Geography covered 15 Zambian districts | Poor drop downs | 67 districts in 10 provinces, suburban area type, compound suggestions, automatic geotag |

## Checks passed

* All 32 tests pass (22 at the time of the first audit).
* All 21 pages render with no console errors, in the demo and on real files.
* Real Zambia cohort files: the zip of seven single measurement files gave 66 participants; the long workbook gave 66 participants with 12 test codes placed; both routes agree. Unknown test codes are listed and skipped.
* Bad files rejected with reasons: no participant column, unnamed measurement, empty template. Template files re import.
* Server mode: sign in caches credentials, offline save queued, synced on reconnect, server holds the record.
* One command launch works and serves the app and the API.
* No real data in the repository: none of the real participant codes appear in any file; data folders and secrets are ignored; continuous integration repeats the check.
* No em or en dashes in text files; no underscores or hyphens in file names; xlsx metadata author set to AKL.

## Known limits and open items (honest list)

1. Docker image, gunicorn and the GitHub Actions workflow were written but not run here (no Docker, no network).
2. Response models, federated learning and fairness are validated on generated data only. Real randomised outcomes are needed.
3. Real data stratification is weak (silhouette about 0.25, n=66, routine markers only). Treat as exploratory.
4. Calibration uses the same cross fitted predictions it is evaluated on. With two parameters the optimism is small but not zero. A held out site is the proper test.
5. The browser engine does not do deep learning, response models, federated learning, fairness, isolation forest or autoencoder quality control. These need the Python engine. This is labelled on screen.
6. Nyanja and Bemba are drafts. Nyanja covers Field mode and key labels; Bemba is minimal.
7. Intervention target product profiles and eligibility rules are illustrative and need clinical review.
8. District coordinates are approximate centres; compound coordinates are learned from GPS and are not a gazetteer. Verify against the national boundary dataset before real mapping.
9. SmartCare FHIR resource and LOINC code mappings are untested against a live SmartCare Pro system.
10. Demo screenshots use generated data. Real data screenshots are kept out of the repository and the summary.
11. Licence defaults to all rights reserved (ClearStream used Apache 2.0). Owners should decide.
12. Browser based cached sign in needs https or localhost.
13. Metrics on the demo describe the generator, not patients.

## Audit round, 10 December 2026

Defects found and fixed:

* The browser model card showed "Algorithms undefined (undefined)" for uploaded data. The browser engine now returns named algorithms.
* A page on GitHub Pages could not reach a Prism server, because the server sent no cross origin headers. Added PRISM_CORS_ORIGINS and a test (23 tests then; 31 now).
* A real study code prefix was written in an example inside the page text, which also trips the CI check for real data. The example was removed and the git history was rebuilt before the first push.
* The new batch pop up blocked older browser test scripts. Scripts were updated, behaviour is as designed.

Added this round, with how each was checked:

* Batch labelling pop up and cross batch code matching (browser test with Cynthia's xlsx and zip: 66 shared codes, 339 of 339 shared values agree).
* Data source chooser: files, a whole folder, a web link (browser tests pass; the web link needs the host to allow downloads).
* Save work to a file and open it again (browser test, round trip of 66 participants).
* Offline or online pop up at sign in, with a reachability check (offline, bad address and good local server all tested).
* Light and dark background toggle, remembered on the device (browser test, screenshots checked).
* Google Maps option: links per district and a map drawn with the user's own key. Tested only up to the point where Google must answer: the links work, a missing key and a failed load show clear messages. Drawing on a real Google map was not tested because this workspace has no internet and no key.
* Five optional omics layer fields, a template and a readiness line. No omics model exists.

Still not tested: Docker build, gunicorn, GitHub Actions run, Pyodide in the browser, real Google Maps.

Trial run, 10 December 2026 (final): full walkthrough in the browser from sign in with the offline choice, through the data tour (get template, choose source, read and label batches, import, switch workspace, study, quality, next), uploading Cynthia's xlsx and zip (66 codes in both, 339 of 339 values agree, 66 participants imported), then 11 analytics pages in dark and light backgrounds. No console errors and no undefined or NaN text. The 23 automated tests pass. Page, field and test counts in the README, guides and summary were checked against the running system (21 pages, 92 fields, 23 tests); one stale test count was corrected.
