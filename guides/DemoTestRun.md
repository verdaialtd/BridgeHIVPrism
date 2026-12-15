# Demo test run

A walk through the Prism demo from opening it to the analytics pages. It needs no server and no internet. Allow about 15 minutes.

## What you need

* The demo page: BridgeHIVPrismDemo.html (one file) or docs/index.html from the repository served locally (python -m http.server in the docs folder, then open http://localhost:8000).
* A recent Chrome, Edge or Firefox.
* For the data steps: the two real cohort files, kept on your own computer and never added to the repository. One is the laboratory spreadsheet export (xlsx), the other is the zip of eight text files (age, CD4 count, CD4 percent, CD8 count, CD4:CD8 ratio, time on ART). If you do not have them, use the generated template data in docs/assets instead; every step is the same.

## Steps

1. Open the page and choose a demo sign in (the analyst role shows every page). Then choose the Research & Better Health Care card.
2. At the pop up choose Work offline. The page says it will keep everything in this browser.
3. The first time, the guided tour starts. Press Skip to leave it, or Next to read it. The tour can be restarted from Data capture, button Tour: analyse your own data.
4. Open Data capture and start the tour for your own data. Step 1: download a template if you want to see the expected columns.
5. Step 2: press Choose data source. Pick Upload files, select the xlsx and the zip together. (A whole folder or a web link also work.)
6. Step 3: press Read the files. A pop up names each batch. Expect: both batches share the same 66 participant codes, and the 339 values that appear in both agree. Label the batches (for example, lab export and clinical measures) and press OK.
7. Step 4: press Import. Expect: Imported 66 participants, stored in this browser. Press Analyse these data.
8. Check the workspace selector at the top now reads Your uploaded data (analysed here) (66). Use it to switch back to the demo data at any time.
9. Study the results. Pages to visit, in order: Overview, Persistence states, Biomarkers, Correlations, Quality control, Maps, Participants, Help, About and audit.
10. Pages that need more data (Efficiency, Federated and fairness, Lab in the loop) say what is missing and why. This is expected for a 66 person file and is not an error.
11. Press the sun or moon button to switch light and dark backgrounds. Choose Save work to a file to keep your session as a file, and Open work to load it again.
12. On Maps, the district list links out to Google Maps. To draw a live map, paste your own Google Maps key. The key stays in this browser.

## What a correct run looks like

* No error messages and no text reading undefined or NaN on any page.
* 66 participants after import, with the two batches matched by code.
* Persistence states on real data show weak structure and are marked exploratory.
* The model card lists the algorithms used and says plainly which are machine learning and which are not deep learning in the browser.

## Last tested

10 December 2026, in Chromium, offline, both backgrounds: all steps above passed with no console errors. Not tested here: live Google Maps drawing (needs internet and a key), Docker, gunicorn, GitHub Actions, Pyodide.

## Privacy

Never commit the real cohort files. The repository ignores data, real and import file patterns for this reason.
