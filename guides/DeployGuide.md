# Deployment and system launch

Three modes. Start with A, move up as needed.

## Mode A: one machine, offline (default)

Needs Python 3.10 or later.

    ./launch.sh        or    launch.bat

Opens http://127.0.0.1:8080. Data live in the data folder (SQLite). No cloud. Back up the data folder.

## Mode B: clinic or laboratory network

One computer acts as the server for others on the same network.

    cd backend
    PRISM_HOST=0.0.0.0 PRISM_SECRET=<long random> gunicorn -w 2 -b 0.0.0.0:8080 --timeout 300 wsgi:app

Other computers open http://SERVER-IP:8080. Browser features that need a secure context (cached offline sign in) need https: use a reverse proxy (Caddy or nginx) with a certificate, or localhost only.

## Mode C: hub server hosted in Zambia

1. Rent a server or virtual machine in Zambia (check current local providers and the Zambia Information and Communications Technology Authority guidance). Ubuntu 22.04 or later, 2 CPU, 4 GB memory, 40 GB disk is enough for a pilot.
2. Install Docker and Docker Compose.
3. Copy the repository. Copy .env.example to .env and set PRISM_SECRET, PRISM_PSEUDO_SALT, PRISM_SEED_DEMO_USERS=0, PRISM_AUTOSEED=0.
4. Start: docker compose up -d --build
5. Put Caddy or nginx in front with https. Example Caddyfile: prism.example.org { reverse_proxy 127.0.0.1:8080 }
6. Create the first admin: set PRISM_SEED_DEMO_USERS=1 once, sign in as admin@demo.local, create real accounts, then switch demo users off and disable the demo accounts.
7. Back up the Docker volume nightly (copy prism.sqlite while idle, or use sqlite3 .backup).
8. Update: git pull, docker compose up -d --build.

Data Protection Act 2021 (Zambia) generally expects personal data to be hosted in Zambia with limited exceptions. This is not legal advice: confirm with counsel and register as the law requires.

## GitHub Pages demo

Push the repository. Settings, Pages, deploy from branch, folder /docs. The .nojekyll file is included. The demo holds generated data only and runs offline in the browser. Continuous integration (.github/workflows/ci.yml) runs tests and a check that no real data is committed.

## Poor network practice

* Collectors use Field mode. Records queue on the device and sync later.
* Do the first sign in with a connection and keep the device on the same server address.
* If a device is lost, an administrator disables the account. The refresh token is revoked.
* Set PRISM_OFFLINE_DAYS to change the 14 day limit.

## Environment variables

PRISM_SECRET, PRISM_DATA, PRISM_HOST, PRISM_PORT, PRISM_SEED_DEMO_USERS, PRISM_AUTOSEED, PRISM_ALLOW_REGISTRATION, PRISM_OFFLINE_DAYS, PRISM_PSEUDO_SALT, PRISM_STATIC, PRISM_CORS_ORIGINS.

## Checks before going live

Run the tests, change all secrets, switch demo users off, enable https, confirm backups restore, confirm ethics and data protection approvals, train users.

## Not yet tested here

The Docker image build and gunicorn were written but could not be built in the authoring environment (no Docker, no package install). Build and test them on the target machine first.


## Running with no internet at all

1. On any computer with internet, run `sh tools/makewheelhouse.sh`. It downloads every Python package into a folder called wheelhouse.
2. Copy the whole project folder, wheelhouse included, to the offline computer. Use the same operating system and Python version.
3. Run `sh launch.sh` (Windows: `launch.bat`). It installs from wheelhouse without contacting the internet and starts the system.
4. Staff devices that open the page once while the server is reachable keep working with no network for up to 14 days (cached sign in, queued records).
5. For a single laptop with no server, open BridgeHIVPrismDemo.html in a browser. It analyses uploaded files in the browser but cannot run deep learning.

## Letting a GitHub Pages page reach your server

The browser blocks a page on one address from calling a server on another. Set PRISM_CORS_ORIGINS on the server to the page address, for example `PRISM_CORS_ORIGINS=https://verdaialtd.github.io`. Pages on localhost are always allowed. The server must use https if the page does. At sign in the pop up "How do you want to work?" checks the address before it connects, and falls back to offline work if the server cannot be reached.

## Mile Zero, identity and health system links

* Identity (name, phone, address, next of kin) lives in the identity table, apart from research data. Back it up and encrypt the disk. Zambia's Data Protection Act 2021 generally expects personal data to be hosted in Zambia.
* A clinician needs an access code approved by an administrator. Codes expire (default 30 days, up to 365), can be revoked, and every view is logged (idlog). Review the log regularly.
* Health systems connect only when set: PRISM_SMARTCARE_URL, PRISM_DISA_URL, PRISM_DHIS2_URL, PRISM_ELMIS_URL, PRISM_CHIP_URL, PRISM_MYDOCTOR_URL, PRISM_MYMILEZERO_URL, each with a matching PRISM_<NAME>_TOKEN, after a data sharing agreement. Use POST /api/mz/outbox/flush to send queued records.
