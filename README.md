# BRIDGE-HIV Prism

Patient stratification for effective response to intervention. Developed by Verdaia Consulting Ltd for Dr Cynthia Lungu's BRIDGE-HIV programme. Prototype Development Lead: Dr Cynthia Lungu, c.lungu@verdaiaconsulting.com.


**What makes the Prism.** BRIDGE-HIV Prism has three facets: routine care data, the stratification core and experimental data. Together they build a full profile for each person living with HIV. Four parts make it work: the stratification core (groups people into profiles), intervention matching (scores likely response), monitoring and retraining (expected against actual response), and linked layers such as omics.

Prism links routine care data, a stratification core (persistence states) and experimental laboratory data, then estimates the likelihood that each person responds to each candidate intervention, alone or in combination. It works offline first and syncs when a connection returns.

Status: prototype, technology readiness level 4 for the core components (see guides/TRLEvidence.md). Decision support for researchers. Not a clinical device.

## Try it in two minutes

1. Open docs/index.html in a browser, or the GitHub Pages site. No server is needed.
2. Press a demo login button (all demo passwords are shown on the sign in page). A page then offers two portals: Research & Better Health Care and Mile Zero Point of Care. A switch at the top of every page moves between them, and each opens with an introduction.
3. Take the automatic tour. Open Data capture, press "Tour: analyse your own data", upload a csv, xlsx or zip, import it, and choose "Your uploaded data" in the workspace list. States, correlations and quality control run in your browser, offline.

## Run the full engine on a laptop

    ./launch.sh          (Linux, macOS)
    launch.bat           (Windows)

Then open http://127.0.0.1:8080. This runs the Python engine with deep learning style models (neural networks), response models, conformal prediction, federated learning and fairness checks. Demo accounts are created only when PRISM_SEED_DEMO_USERS=1.

## What is inside

| Folder | Purpose |
|---|---|
| docs | The web app (static, installable, offline). Also the GitHub Pages demo. |
| backend/prism | Flask API, SQLite store, analysis engine, importers, quality control |
| backend/tests | 32 automated tests |
| tools | Builds the demo data file and the batch templates |
| guides | User guide, developer guide, deployment guide, self audit, TRL evidence, data dictionary |

## Documents

* guides/DemoTestRun.md for a step by step demo test run from upload to analytics
* guides/PortalsUserGuide.md for the two portals and Mile Zero (also downloadable inside the app from the Guide button)
* guides/UserGuide.md for data collectors, researchers and administrators
* guides/DeveloperGuide.md for architecture, algorithms and how to extend
* guides/DeployGuide.md for laptop, clinic network and Zambia hosted server
* guides/TRLEvidence.md for the validation plan toward technology readiness levels 4 and 5
* guides/SelfAudit.md for what was checked, what was fixed and what is still open
* guides/DataDictionary.md for every field

## Mile Zero Point of Care

A short, simple portal for doctors and patients, for HIV only. It shows today's patients, who needs action and why, a visit form, the Prism match from the research portal, and links to SmartCare Pro, DISA LAB, DHIS2, eLMIS, CHIP, My Doctor and My MileZero. Rules are demonstration defaults: viral load 1000 copies/mL or more, CD4 below 200, adherence below 80 percent. It is decision support, not prescribing. The Research portal shows codes only. In Mile Zero a clinician sees a patient's name and contacts only with an access code approved by an administrator (expires, can be revoked, every view logged). Identity sits in its own table, apart from research data.

Server side, the engine adds worklist, visit, outbox, FHIR R4 and DHIS2 endpoints under /api/mz, and machine and deep learning endpoints under /api/mldl, and identity access under /api/mz/access and /api/mz/identity (the Run on server cards in Analytics). Systems connect only when the matching settings exist, for example PRISM_SMARTCARE_URL and PRISM_SMARTCARE_TOKEN, and only after a data sharing agreement.

## Insights and Mile Zero tools

Research portal, Insights section: Survival (Kaplan-Meier and log-rank), Explainability, Calibration with a decision curve, Profile trajectories, Volcano (false discovery control), Flow of response and Subgroup forest. Every chart has a PNG and a CSV download. Code: docs/extras.js. The demonstration file holds one visit per person, so Profile trajectories and the history in Mile Zero trends use generated earlier visits and are labelled as such.

Mile Zero adds Tests due, Suppression by facility (counts only), trend lines on each patient page and an administrator access dashboard. Front end test: python tests/frontend/testinsights.py URL (needs Playwright).

## Data and privacy

* All demo data are generated. Generated records carry data_origin = generated.
* Never commit real participant data. The repository ignores data folders and runs a check in continuous integration.
* Use pseudonymous codes only. No names, phone numbers or addresses.
* Zambia's Data Protection Act 2021 generally expects personal data to be hosted in Zambia. Confirm with legal counsel before moving data across borders.

## Licence

All rights reserved, Verdaia Consulting Ltd, until the owners choose an open licence. See LICENSE.


## Offline install

See guides/DeployGuide.md, section Running with no internet at all. Short version: run tools/makewheelhouse.sh once online, copy the folder, then run launch.sh or launch.bat.

## Atlas concepts

How Prism borrows ideas from African multi-omics atlas projects, for HIV. See guides/AtlasConcepts.md.
