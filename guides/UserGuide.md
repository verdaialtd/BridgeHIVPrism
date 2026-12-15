# BRIDGE-HIV Prism user guide

For data collectors, recruitment officers, laboratory staff, researchers and administrators.

## 1. Signing in

* Demo: use one of the demo buttons on the sign in page. Passwords are shown there.
* Real server: type the server address in the box on the sign in page, then your email and password.
* No account yet: use "Create an account". An administrator must approve it. You can then sign in.
* First sign in needs a connection. After that your sign in is remembered on the device, so you can sign in with no network for up to 14 days. After 14 days offline, connect once to renew.
* Five wrong passwords lock the account for 15 minutes.

## 2. Tour and help

* After signing in, two cards offer the Research & Better Health Care portal and the Mile Zero Point of Care portal. A switch at the top of every page moves between them. See PortalsUserGuide.md for Mile Zero, identity access and the downloadable guide.
* The tour starts by itself the first time you open the Research portal. Replay it with the Tour button or the T key.
* The data tour ("Tour: analyse your own data") walks through upload and analysis.
* Press ? or open Help for answers, a glossary and translation tools.

## 3. Language

Choose English, Nyanja or Bemba in the language list. Nyanja and Bemba are drafts and a first language speaker must review them. Help has a button to download the translation sheet, correct it and upload it again. Field mode is fully translated in Nyanja.

## 4. Field mode (for data collectors)

Large buttons, four steps: Who, Where, Health, Check and save. A participant code is suggested. Work offline: records are saved on the device and sent when the network returns. The Sync page shows what is waiting.

## 5. Recording a participant by hand

Data capture, Record a participant. Fields marked * are the minimum.

* Country, province and district are drop downs. Zambia is the active country. Choosing a district fills latitude and longitude automatically (district centre).
* Name of area: choose a known compound or suburb, or type a new one. Typed areas are remembered as suggestions.
* Press "Use this device's location (GPS)" for an exact point. The system then remembers that area, and the next person recorded there gets the same point automatically.
* Setting: urban, peri-urban, suburban or rural.
* Never enter names, phone numbers or addresses. Use pseudonymous codes.

## 6. Batch upload

1. Download the template that matches your batch: recruitment, routine care, laboratory and experimental, trial outcome, long laboratory export, or full.
2. Fill it in. Excel templates have drop downs.
3. Open Data capture, Batch upload. Choose one or more files: csv, tsv, txt, xlsx or a zip of several files.
4. Press Read files. Each file is accepted, rejected with the reason, or ignored (for example an empty template).
5. Check "Where the values went" and "What this data can switch on". Press Import.

Rejected examples: no participant code column, headings that cannot be matched, a measurement file whose name does not say which measurement it holds, empty files. Values outside plausible ranges are dropped and counted. If two files disagree about the same participant and field, the first value is kept and the disagreement is reported.

## 7. Analysing your data

* Offline demo or laptop browser: choose "Your uploaded data (analysed here)" in the workspace list. Persistence states, correlations and quality control run in the browser. Nothing leaves the device.
* With the Python engine running: Overview, Train analysis. You also get response models, scorecards, efficiency ranking, federated learning, fairness checks, maps and lab in the loop suggestions.
* Each module switches on only when data allow. Overview lists what each module still needs.

## 8. Reading results

* ML means machine learning. Deep learning means neural networks. Both are labelled everywhere.
* Persistence states group people by marker profile. A weak silhouette (under 0.25) means exploratory grouping only.
* A scorecard shows the likelihood of response per intervention, a plain explanation and an uncertainty set. Combinations are hypotheses and are labelled so.
* Quality control queues are for review. They never change data.

## 9. Screening and logging

Screening and log: choose a participant and an intervention, see eligibility against the target product profile, log the decision, add the outcome later. Only outcomes under randomised allocation are used to retrain.

## 10. Sync, conflicts and devices

Sync and devices shows the queue, failed items and conflicts. If the same participant was changed on two devices, both versions are kept for review. Choose mine or theirs. "Forget this device" removes the saved sign in.

## 11. Administrators

Accounts: approve or disable sign up requests and set roles (admin, datamanager, researcher, clinician, viewer). Disabling an account cancels its devices.

## Labelling each batch

After you press Read files, a pop up asks what each file is: participant summary values, a laboratory system export, routine care, recruitment, experimental assays, or outcomes. It also checks whether batches belong together by comparing participant codes and any shared measurements. A zip is treated as one batch. For Cynthia's cohort, the xlsx is a laboratory system export (one row per test, with dates) and the zip holds one summary value per participant. Both carry the same 66 study codes and agree on every shared value, and the zip adds time on ART.

## Choosing where data come from, and working without a server

On the Data page press Choose data source. You can upload files, pick a whole folder on this computer, or paste a web link to a csv, xlsx or zip file. Everything is read and analysed inside your browser, so the GitHub Pages version or the single file demo needs no server. Press Save work to a file to keep your uploaded data as BridgeHIVPrismWorkspace.json, and Open saved work to continue later. That file holds participant data, so keep it on your computer and never put it on GitHub.
