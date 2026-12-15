# BRIDGE-HIV Prism

Patient stratification for effective response to intervention. Developed by Verdaia Consulting Ltd for Dr Cynthia Lungu's BRIDGE-HIV programme. Prototype Development Lead: Dr Cynthia Lungu, c.lungu@verdaiaconsulting.com.

**What makes the Prism.** BRIDGE-HIV Prism has three facets: routine care data, the stratification core and experimental data. Together they build a full profile for each person living with HIV. Four parts make it work: the stratification core (groups people into profiles), intervention matching (scores likely response), monitoring and retraining (expected against actual response), and linked layers such as omics.

Prism links routine care data, a stratification core (persistence states) and experimental laboratory data, then estimates the likelihood that each person responds to each candidate intervention, alone or in combination. It works offline first and syncs when a connection returns.

Status: prototype, technology readiness level 4 for the core components (see guides/TRLEvidence.md). Decision support for researchers. Not a clinical device.

## Try it in two minutes

1. Open docs/index.html in a browser, or the GitHub Pages site. No server is needed.
2. Press a demo login button (all demo passwords are shown on the sign in page).
3. Take the automatic tour. Open Data capture, press "Tour: analyse your own data", upload a csv, xlsx or zip, import it, and choose "Your uploaded data" in the workspace list. States, correlations and quality control run in your browser, offline.
4. Open Data library to add more datasets, then Associations, Analytics, Machine and deep learning and STRING network to analyse them against each other by participant code. See guides/DataLibraryAnalyticsSTRING.md.

## Run the full engine on a laptop

    ./launch.sh          (Linux, macOS)
    launch.bat           (Windows)

Then open http://127.0.0.1:8080. This runs the Python engine with deep learning style models (neural networks), response models, conformal prediction, federated learning and fairness checks. Demo accounts are created only when PRISM_SEED_DEMO_USERS=1.

## What is inside

| Folder | Purpose |
|---|---|
| docs | The web app (static, installable, offline). Also the GitHub Pages demo. |
| backend/prism | Flask API, SQLite store, analysis engine, importers, quality control |
| backend/tests | 23 automated tests |
| tools | Builds the demo data file and the batch templates |
| guides | User guide, developer guide, deployment guide, self audit, TRL evidence, data dictionary, data library and analytics guide |

## Documents

* guides/DemoTestRun.md for a step by step demo test run from upload to analytics
* guides/DataLibraryAnalyticsSTRING.md for datasets, associations, analytics, machine and deep learning and STRING networks
* guides/UserGuide.md for data collectors, researchers and administrators
* guides/DeveloperGuide.md for architecture, algorithms and how to extend
* guides/DeployGuide.md for laptop, clinic network and Zambia hosted server
* guides/TRLEvidence.md for the validation plan toward technology readiness levels 4 and 5
* guides/SelfAudit.md for what was checked, what was fixed and what is still open
* guides/DataDictionary.md for every field

## Data and privacy

* All demo data are generated. Generated records carry data_origin = generated.
* Never commit real participant data. The repository ignores data folders and runs a check in continuous integration.
* Use pseudonymous codes only. No names, phone numbers or addresses.
* Zambia's Data Protection Act 2021 generally expects personal data to be hosted in Zambia. Confirm with legal counsel before moving data across borders.

## Licence

All rights reserved, Verdaia Consulting Ltd, until the owners choose an open licence. See LICENSE.

## Offline install

See guides/DeployGuide.md, section Running with no internet at all. Short version: run tools/makewheelhouse.sh once online, copy the folder, then run launch.sh or launch.bat.
