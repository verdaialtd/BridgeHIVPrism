# Data protection and management for the online system

This note supports the ethics and data sharing process. It is guidance, not legal advice. Have the institutional data protection officer and the ethics committee confirm it.

## 1. What the data are

The study files hold pseudonymised participant records: participant codes with clinical values, laboratory results, hormones and plasma proteins for people living with HIV and controls. Pseudonymised data is still personal data in law, because a person can be identified by anyone holding the key that links codes to names. Treat it as personal data and special personal information (health).

## 2. Before any real data goes online

1. Written permission from the data owner (Dr Cynthia Lungu and the study team) for this use and this server.
2. Check the ethics approval and consent wording cover storage and analysis on a networked server, and by which institutions.
3. A data sharing or processing agreement between the institutions that hold, host and analyse the data (Verdaia Consulting Ltd, the University of Zambia, Walter Sisulu University and any host company).
4. The laws that apply to participants and hosting: the Protection of Personal Information Act (South Africa) and the Data Protection Act of 2021 (Zambia). Check rules on moving data across borders, which matter if the server is in another country.
5. Confirm that the linking key (names and contacts against codes) stays with the study team and is never uploaded.

## 3. Data minimisation

- Upload only the columns needed for the analyses. Do not upload names, contacts, national numbers, exact birth dates or addresses.
- Keep the identity table empty unless a clinical use needs it and approval exists.
- Remove columns with free text that may identify people.
- Small groups can identify people. Do not publish tables with very small counts.

## 4. Technical safeguards (already built or required)

| Safeguard | Status |
|---|---|
| HTTPS only through the proxy | Required, in deploy files |
| Accounts approved by an administrator, roles limit what each person can do | Built |
| Identity separate from research data, clinician needs an administrator approved code with expiry, revoke and log | Built |
| Lockout after repeated failed sign ins | Built |
| Audit log of actions | Built |
| No demo accounts online, administrator from the environment | Built (this release) |
| Real data excluded from GitHub by .gitignore | Built, check before every push |
| Disk encryption on the server | Required, host setting |
| Encrypted backups on a second location, restore tested | Script provided |
| Server updates and firewall | Required, host setting |
| Strong passphrases, no shared accounts | Policy |

## 5. People and access

- Named accounts only. Each person gets the lowest role that does the job.
- Review the user list every three months and revoke leavers the same day.
- Everyone with access signs a confidentiality undertaking.
- Funders and reviewers see the generated data demonstration. They get server access only if the agreement allows.

## 6. Results and sharing

- Analysis output (charts, tables, exported CSV) is derived data. Check it for small counts before it leaves the server.
- Real screenshots stay private. Public documents use generated data.
- Downloading raw data from the server is limited to administrators and data managers and recorded in the log.

## 7. Retention and deletion

- Keep data for the period in the ethics approval and agreement, then delete it from the server and the backups and record the date.
- Remove a participant on request through the data manager, and note it in the log.
- Keep the PRISM_PSEUDO_SALT only while the data exist.

## 8. If something goes wrong

1. Stop the service at once (docker compose stop).
2. Tell the data owner and the information officer the same day.
3. Record what happened, which data, and who may be affected.
4. Follow the legal notice duties of the affected country and the institution.
5. Rotate secrets, passwords and the salt only after getting advice, because changing the salt breaks matching of new records.

## 9. Record keeping

Keep in the project folder: the approvals, the agreements, the list of people with access, the date of each data upload, and the backup test dates. Update DEPLOYMENT.md when anything changes.
