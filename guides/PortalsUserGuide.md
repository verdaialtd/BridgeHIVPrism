# BRIDGE HIV Prism user guide

Patient stratification for effective response to intervention. Developed by Verdaia Consulting Ltd.

## What BRIDGE HIV Prism is

BRIDGE HIV Prism has two portals that share one set of data. Research & Better Health Care is for researchers and data teams. Mile Zero Point of Care is for doctors and patients. Both are prototypes for demonstration. Demonstration data are generated and are not patient data.

## Signing in and choosing a portal

Sign in with a demo login or your own account. After signing in, a page shows two cards. Choose Research & Better Health Care or Mile Zero Point of Care.

You can work offline on this device (nothing leaves your computer) or connect to a Prism server for the full engine, shared accounts and syncing.

## Switching between portals

The switch is at the top of every page: two buttons, one for each portal. Press the other one to change portal. You stay signed in, and the data stay the same.

## Research & Better Health Care

This portal groups people with similar marker profiles, matches interventions, and links laboratory and routine care data.

Overview: what each module needs and whether it is ready. Data capture: add one participant or upload batches (csv, xlsx, zip). Data library: add datasets one after another and keep them. Participants: search and open a scorecard.

Analytics: states, biomarkers, efficiency, correlations, maps, federated learning and fairness, laboratory in the loop, quality control.

Associations: pick two datasets, check how many participants match by code, then test associations. Analytics and Machine and deep learning: group comparison, regression, principal components, clustering, random forest, penalised regression, nearest neighbours, neural network and autoencoder, each checked against shuffled labels. In server mode a Run on server button uses the full engine.

Insights: Survival (curves of time on treatment until a detectable viral load, with a log-rank test), Explainability (which markers drive the response model, overall and for one person), Calibration (do predicted chances match what happened, and a decision curve), Profile trajectories (groups with similar viral load and CD4 paths; earlier visits are generated in the demonstration), Volcano (every marker compared between responders and non-responders, with false discovery control), Flow of response (baseline viral load to adherence to outcome) and Subgroup forest (odds of response in six subgroup splits). Each chart has Download chart (PNG) and Download data (CSV) buttons.

STRING network: build protein interaction networks. This needs internet once for each network; the result is then saved and opens offline.

Save work to a file on the Data capture page keeps your datasets, visits and settings so you can move to another computer.

## Mile Zero Point of Care

This portal is for doctors and patients. It is designed to be short and clear.

Today: the patients for the day and how many need action. Needs action: people with a high viral load, a low CD4 count or low adherence, each with the reason and a suggested step for you to confirm. Patients: search by code. Add visit: record a viral load, CD4 count, adherence and a note. Tests due: viral load tests that are overdue or due in 30 days. Suppression: from on treatment to tested to suppressed, overall and by facility, counts only. Health systems: links to SmartCare Pro, DISA LAB, DHIS2, eLMIS, CHIP, My Doctor and My MileZero.

Open a patient to see the key numbers, suggested next steps, trend lines for viral load, CD4 and adherence, the Prism match from the Research portal, the visit history and what the patient sees in My MileZero. Open full profile in Research portal takes you to the complete scorecard.

The status words are Needs action, Keep watching and Stable. The rules use demonstration limits: viral load 1000 copies/mL or more, CD4 below 200, adherence below 80 percent. Guidelines and the treating clinician decide the real limits.

## How the two portals are linked

A visit saved in Mile Zero updates the patient's latest values in both portals. The Prism match shown in Mile Zero comes from the Research portal models. The button Open full profile in Research portal opens the same patient there.

## Health care systems

Mile Zero works on top of national systems and does not replace them. Records can be exported in HL7 FHIR form for SmartCare Pro. Counts without identifiers can be exported for DHIS2.

In this demonstration no system is connected. Each link needs a data sharing agreement and an address from the system owner. Enter the address on the Health systems page. With a Prism server the messages wait in a queue and are sent when a system is configured.

## Privacy and safety

The Research portal shows pseudonymous codes only. In Mile Zero a clinician can see a patient's name and contacts only with an access code approved by an administrator. The clinician requests access, the administrator approves it in Access approvals and gives a code that expires and can be revoked, and every view is logged with a reason. The Access approvals page also shows waiting, active, expired and revoked codes, views opened and attempts refused. Names are kept apart from research data and never appear in the Research portal. Never upload real participant data to a public website or repository.

Everything in Mile Zero is decision support. It does not diagnose or prescribe. A clinician decides.

## If something does not work

If a page is empty, check that a workspace with participants is selected in the Research portal. If a STRING network cannot be built, check the internet connection or load a STRING file. If you cannot sign in, check the email and password and the offline or online choice on the sign in page.

Contact: Dr Cynthia Lungu, Prototype Development Lead, c.lungu@verdaiaconsulting.com. Developed by Verdaia Consulting Ltd.
