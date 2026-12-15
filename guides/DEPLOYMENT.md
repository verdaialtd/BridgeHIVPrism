# Putting BRIDGE-HIV Prism online

For developers at Verdaia Consulting Ltd. This file is the running log of how the system is mounted online. Update the status table and the change log every time something changes.

## 1. What goes where

| Item | Where it lives | Public? |
|---|---|---|
| Code, guides, generated demo data | GitHub repository and GitHub Pages demo | Yes |
| Real pseudonymised study data | Server database only, uploaded through the portal by an administrator or data manager | Never |
| Identity details (names, contacts) | Separate identity table on the server, clinicians only, approved codes | Never |
| Passwords, secret keys, salt | The file .env on the server | Never |
| Backups | Encrypted files on a second location | Never |

The GitHub Pages site stays a demonstration with generated data. Real work happens on your own server address, which serves both the pages and the engine, so no cross-site setting is needed.

## 2. Choose the host (free or affordable)

1. A virtual machine on the Walter Sisulu University or University of Johannesburg network. Free, institutional control, preferred for real data. Ask the information technology office for a Linux machine with 2 CPU cores, 4 GB memory, 40 GB disk, a public address and ports 80 and 443 open.
2. A small virtual machine from a cloud or local host (Azure South Africa North, or a South African hosting company). Low monthly cost. Choose a region in Africa where possible. Check current prices before you commit.
3. Free hosting plans (Render, Railway, Fly) are suitable for the generated data trial only (see FREE_TEST_ONLINE.md). They sleep, lose disks and sit outside your control. Do not load real data there.

## 3. Step by step

Status key: [ ] not done, [x] done. Record dates in the change log.

1. [ ] Get approval to load the data online (see DATA_PROTECTION.md, section 2).
2. [ ] Obtain the server and a domain or sub domain name such as prism.example.org, pointing to the server address.
3. [ ] Secure the server: update the system, switch on the firewall for ports 22, 80 and 443 only, use key based sign in, switch off password sign in, enable automatic security updates, enable full disk encryption where the host offers it.
4. [ ] Install Docker and Docker Compose.
5. [ ] Copy the repository to /opt/prism (git clone https://github.com/verdaialtd/BridgeHIVPrism).
6. [ ] In /opt/prism/deploy copy env.example to .env. Fill in a long administrator passphrase, a random PRISM_SECRET (openssl rand -hex 32), a random PRISM_PSEUDO_SALT (openssl rand -hex 16, keep it forever) and PRISM_DOMAIN. Set permissions: chmod 600 .env.
7. [ ] Start: docker compose -f compose.online.yaml up -d --build. The proxy obtains the HTTPS certificate on its own.
8. [ ] Check https://YOUR-DOMAIN/api/health returns ok, then open the address in a browser.
9. [ ] Sign in with the administrator account. In the portal choose online mode with your address.
10. [ ] Create accounts: team members request access, the administrator approves with the right role (researcher, data manager, clinician). Self sign up is off by default after this step (PRISM_ALLOW_REGISTRATION=0), so the administrator adds people or switches it on briefly.
11. [ ] Upload the real files in the Data library as the data manager. Order: clinical data, hormones, laboratory export, proteomics. Use the Data quality page to check every upload.
12. [ ] Run Associations, Group comparison, Principal components and Model comparison. Compare with the offline proof document to confirm the same numbers (64 matched participants, 2068 pairs, best AUC 0.70).
13. [ ] Set up backups: install gpg, import the backup public key, set PRISM_BACKUP_KEY, add backup.sh to cron. Restore once as a test.
14. [ ] Funders and reviewers: give access to the GitHub Pages demo only, not the server, until approvals allow more.

## 4. Settings reference

| Setting | Purpose |
|---|---|
| PRISM_SEED_DEMO_USERS=0 | No demo accounts. Required online. The administrator is created from PRISM_ADMIN_EMAIL and PRISM_ADMIN_PASSWORD on first start only |
| PRISM_SECRET | Signs sessions |
| PRISM_PSEUDO_SALT | Salt for pseudonymising identifiers received through the FHIR route. Never change it once data is loaded |
| PRISM_ALLOW_REGISTRATION | 0 switches off self sign up |
| PRISM_AUTOSEED=0 | No generated data is added to the database |
| PRISM_CORS_ORIGINS | Only needed if pages are served from another address |
| PRISM_DHIS2_URL, PRISM_FHIR_URL and tokens | Health system exchange, optional |

## 5. Operating the system

- Update: git pull, then docker compose -f compose.online.yaml up -d --build. Data stays in the prismdata volume.
- Logs: docker compose logs prism. The portal also keeps an audit log of actions.
- Stop all access in an emergency: docker compose stop.
- Restore: stop the service, decrypt a backup, copy it to /data/prism.sqlite in the volume, start.
- The analytics run in the server process (scikit-learn). Large jobs may take minutes. Keep two workers and the 300 second limit unless the machine is bigger.

## 6. Test after each deployment

1. Health address answers.
2. The public demo password does not work (admin@demo.local must be refused).
3. HTTPS only: http redirects to https.
4. A researcher cannot open identity details. A clinician without an approved code cannot.
5. Upload a small test file, run one analysis, delete the test data.

## 7. Change log

| Date | Change | By |
|---|---|---|
| 2026-12-15 | Production administrator bootstrap added, deployment files created | Developer |
| 2026-12-15 | Free trial blueprint (render.yaml) and FREE_TEST_ONLINE.md added, generated data only | Developer |
