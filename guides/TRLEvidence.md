# Technology readiness: evidence and the path to levels 4 and 5

Scale used: technology readiness levels (TRL) as in Horizon Europe. Level 4: technology validated in a laboratory. Level 5: technology validated in a relevant environment (industrially relevant for key enabling technologies). In health software, "relevant environment" means the integrated system used by intended users, at an intended site, with realistic data flows.

## Honest current position

| Component | Level | Basis |
|---|---|---|
| Smart importer and templates | 4 | Tested with Cynthia's real long laboratory export (66 pseudonymised participants), the zip of single measurement files, bad files and templates, in a browser |
| Offline sign in, queue, sync, conflicts | 4 | Browser test against a live server: cached sign in, offline save queued, flushed on reconnect; API tests for approval, refresh rotation and conflicts |
| Persistence state stratification | 4 for routine markers, 3 for reservoir markers | Recovers a hidden truth on generated data (ARI 0.95 on 700 records); on real routine data (n=66) silhouette about 0.25, which is weak and exploratory; no real reservoir assays loaded yet |
| Quality control and linking | 4 | Planted errors are caught in tests; real file consistency checks run |
| Intervention response models, scorecards | 3 | Validated on generated data only. No real randomised outcomes yet |
| Federated learning, fairness, transfer | 3 | Generated data only |
| Whole system | 4 (partial) | Integrated and tested in a laboratory setting with generated data and one small real data set |

TRL 5 for the system has not been reached. It needs a pilot in a relevant environment (see below). Claiming it now would be wrong.

## Evidence already in the repository

* 32 automated tests (backend/tests): engine validation against a known truth, calibration, graceful degradation with no outcomes, planted error detection, importers, API roles, lockout, approval, refresh rotation and conflict resolution.
* Browser walkthrough of all 21 pages with no console errors, tour, upload then analyse, geotag, server mode with offline queue.
* One command launch tested (python run.py), then login and analysis through the API.
* Self audit with defects found and fixed: guides/SelfAudit.md.

## Validation protocol for TRL 4 (complete in the laboratory)

Run on a development machine. Record results in a dated validation report.

1. Installation qualification: fresh clone, launch script, tests pass, Docker image builds, health check passes.
2. Data handling: import every template, the long laboratory export, wide files and the zip. Pass: every valid file accepted, every planted bad file rejected with a correct reason.
3. Algorithm verification on generated data with known truth: state recovery ARI at least 0.6, policy value above uniform with interval excluding it, calibration slope between 0.8 and 1.2, conformal coverage within 0.05 of target.
4. Algorithm checks on real data: state stability under resampling (bootstrap ARI), correlation agreement with Cynthia's own analysis, quality control flags reviewed by a laboratory scientist, who records which were true problems.
5. Offline and sync: 100 records saved offline on three devices, synced, no loss, conflicts surfaced.
6. Security: lockout, token expiry, role checks, backup and restore test.

## What is needed for TRL 5 (relevant environment)

1. A named pilot site (for example a University of Zambia or CIDRZ laboratory, or a clinic network) and a named pilot lead.
2. Ethics approval and data protection compliance for the pilot (Zambia: a recognised research ethics committee, the National Health Research Authority requirements, and the Data Protection Act 2021). Confirm current requirements with the committee.
3. Deployment on a server in Zambia (Mode C) or a clinic network server (Mode B) with https, backups and a named administrator.
4. Real data flows: SmartCare extract (confirm FHIR resources and LOINC codes with the SmartCare team), DISA or laboratory exports, and the cohort's own laboratory files, loaded by the site's own staff using the templates.
5. Intended users complete defined tasks without help: data collectors in Field mode (including Nyanja or Bemba users with reviewed translations), a data manager running batch uploads, a researcher reading scorecards. Record task success, time and errors (a usability test with at least 5 users per role).
6. Four to eight weeks of use with real network conditions, including weeks with poor connectivity. Record sync failures and data loss (target zero loss).
7. Prospective or retrospective check that the response models are usable: at least 40 randomised outcomes per intervention with 8 or more responders and non responders, agreed endpoint definition, held out evaluation on a different site or time period.
8. Independent review of the validation report by someone outside the development team.

## Improving the machine learning and deep learning components

What is needed, in order of value:

1. Data, before algorithms.
   * Randomised intervention outcomes with a protocol defined response endpoint (for example reservoir reduction or time to viral rebound). Without this, response models cannot be trusted.
   * Reservoir and immune assays (total and intact HIV DNA, cell associated RNA, inducible reservoir, PD-1, CD8 activation) linked to the same participant codes.
   * Ex vivo assay results per intervention, linked to participants. The generated data suggest this is the strongest predictor, so measure it.
   * Repeated visits, not only the latest value, so that trajectories and time to event can be modelled.
   * More than one site, with a processing batch column, so batch effects and transfer can be tested.
   * A few hundred participants at minimum for stable stratification. The current real set (66) is too small.
2. Better models once data exist.
   * A deep learning stack (PyTorch): a variational autoencoder with batch correction (similar in spirit to scVI) in place of the small scikit-learn autoencoder; a tabular transformer or pretrained tabular model for small data; survival models for time to rebound.
   * Causal methods for heterogeneous treatment effect: causal forests or doubly robust learners in place of the T learner, with overlap checks.
   * Bayesian hierarchical models to share strength across sites and arms when numbers are small.
   * Multi task learning across interventions that share biology.
3. Better evaluation.
   * Decision curve analysis and policy value on held out sites, not only cross fitting.
   * Calibration checks per site and per subgroup (Platt scaling is in place; add isotonic and recalibration on new sites).
   * Subgroup fairness by sex, age, area type and province, with action thresholds agreed in advance.
   * Compare deep learning with simpler models honestly. On the generated data the neural network is not better than logistic regression and is worse calibrated, which is expected for small tables.
4. Explainability. Add SHAP (not installable in the authoring environment) and counterfactual explanations. Keep plain language reasons on scorecards.
5. Federated learning in practice. Replace the simulated FedAvg with a real framework (for example Flower) across real sites, with secure aggregation and differential privacy accounting.
6. Operations (MLOps). Model registry, version and hash stored with every score, drift monitoring on new data, retraining triggers, rollback.
7. Human factors. Native speaker review of translations, usability tests with health officers, and a clinical review panel for the target product profiles and eligibility rules (currently illustrative).
8. Governance. Intended use statement, risk assessment, and a decision on whether the tool could count as software as a medical device in the target market before any clinical use.

## Next steps, in order

1. Run the TRL 4 protocol and write the validation report.
2. Agree the response endpoint and intervention definitions with Dr Lungu.
3. Load the reservoir and immune assays and any trial outcomes into the templates.
4. Choose the pilot site and apply for approvals.
5. Stand up the Zambia hosted server and train the pilot users.
6. Review the Nyanja and Bemba translations with first language speakers.
7. Run the pilot and the usability tests, then the TRL 5 review.

## Atlas concepts for HIV

Level 2 to 3: the data design (omics layer flags, sample codes), a readiness line and a template exist. No multi-omics model has been tested because no real omics data are loaded. See AtlasConcepts.md.

## Next step for running without any server

Analysis of uploaded files already runs in the browser using classical methods. To bring the deep learning, response models and fairness checks into the browser as well, the Python engine can be run inside the page with Pyodide (Python compiled to WebAssembly). This has not been built or tested here, because this workspace has no internet to fetch it. It is the recommended next step for a server free version on GitHub Pages.
