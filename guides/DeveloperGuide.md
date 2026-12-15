# BRIDGE-HIV Prism developer guide

## Architecture

* docs/index.html: single page app (HTML, CSS, JavaScript). Works from file or GitHub Pages. Service worker for offline use.
* docs/localengine.js: in browser analysis engine (statistics and classical machine learning, no deep learning).
* docs/extras.js: Insights pages (survival, explainability, calibration, trajectories, volcano, flow, forest) and PNG and CSV export. Browser only.
* docs/demodata.js: generated demo data and precomputed analysis. Built by tools/exportdemo.py.
* backend/prism: Flask 3 API, SQLite store, analysis engine. Run from the backend folder (namespace package, no __init__.py by design).
* backend/tests: pytest.

Principles: offline first; data dynamic not static (modules switch on as data allow); honest labelling (ML or deep learning, generated or real); nothing changes data silently.

## Backend modules

| File | Role |
|---|---|
| app.py | Routes, roles, lockout, refresh tokens, conflict detection, audit log, static hosting |
| db.py | SQLite schema and migrations |
| datadict.py | 92 field data dictionary (5 are omics layer fields), validation, aliases, automatic district geotag |
| geodata.py | Zambia provinces and districts (approximate centres), area types, example compounds |
| catalogue.py | Intervention catalogue, target product profiles, eligibility screening |
| ingest.py | CSV and FHIR import |
| lisimport.py | Long laboratory export and wide text file importers |
| readiness.py | Decides which modules can run |
| engine.py | Training and scoring pipeline |
| quality.py | Consistency, ranges, anomalies, imputation test, linking, correlations, spatial statistics, suppression model, model card |
| fedlearn.py | Federated averaging for logistic regression |
| synth.py | Generated participants with a hidden truth |

## Algorithms (labelled in the app)

| Task | Machine learning | Deep learning |
|---|---|---|
| Persistence states | k-means, k by silhouette (finest k within 0.05 of best) | Autoencoder (24,8,24) gives a 2D map |
| Response per intervention | Logistic regression, gradient boosting | MLP (64,32,16); ensemble is the mean |
| Quality control | Isolation forest, KNN imputation test | Autoencoder reconstruction error |
| Viral suppression from routine data | Gradient boosting | MLP |
| Correlation | Spearman with hierarchical order, mutual information | none |
| Maps | Moran's I by permutation, k-means on districts | none |
| Calibration | Platt scaling of the ensemble on cross fitted scores | none |
| Uncertainty | Split conformal prediction (alpha 0.2), sized on calibrated scores | none |
| Federated | FedAvg logistic regression, optional clipping and noise | none |
| Fairness | Gap in recommended share and AUC by sex, subtype, area | none |

Response models are T learner style on randomised arms with cross fitting. Only randomised allocation outcomes feed retraining. Policy value: mean outcome among randomised participants whose assigned arm equals the model recommendation, with a bootstrap interval. Combination likelihood p = 1 - (1-p1)(1-p2) for different category interventions, labelled as a hypothesis.

## Dynamic engine

readiness.assess gates every module. Features are chosen by coverage (at least 40 percent, nonzero variance). States use reservoir, inflammation and immune markers when at least four have 50 percent coverage, otherwise routine markers (CD4, CD8, haematology, time suppressed, years on ART), and the basis is reported. With no outcomes the engine returns stratification, quality control, correlations, maps and the model card.

## Offline sign in and sync

* Server issues a 12 hour access token and a rotating device refresh token (hash stored, valid 14 days offline, revoked on disable).
* Client stores a PBKDF2 SHA 256 (210000 iterations) cached credential in localStorage. Offline sign in verifies locally. Needs a secure context (https or localhost).
* Offline writes go to an outbox and flush in order when the network returns. Reads are cached in IndexedDB.
* POST /api/participants accepts base_updated_at. If the server record is newer and fields differ, both versions go to the conflicts table.

## Geotag

validate_record fills latitude, longitude and geotag_source from the district centre when none is given. The front end also learns an area gazetteer from GPS or manual points and reuses it.

## Tests

    cd backend && python -m pytest -q

32 tests (23 core plus 9 for Mile Zero, identity access and server ML): engine validation against a known truth, planted error detection, importers, API (sign in, lockout, approval, refresh rotation, conflicts, roles).

## Rebuilding generated assets

    python tools/exportdemo.py     # docs/demodata.js
    python tools/maketemplate.py   # docs/assets/PrismTemplate*.xlsx and csv

## Extending

* New field: add to datadict.py, rebuild templates and demo data.
* New intervention: add in the app (Interventions page) or catalogue.py with a target product profile.
* New country: add to geodata.GEO and ACTIVE_COUNTRIES.
* Real deep learning stack: see guides/TRLEvidence.md, section on improving models.

## Conventions

No em or en dashes in text. File names use letters, digits, spaces and . _ - only, and no underscores or hyphens for delivered files. Never commit real data.
