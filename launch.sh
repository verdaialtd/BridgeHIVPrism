#!/usr/bin/env sh
# Launch on one machine. Needs Python 3.10 or later.
# Works with no internet if a wheelhouse folder exists (see tools/makewheelhouse.sh).
cd "$(dirname "$0")" || exit 1
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
if [ -d wheelhouse ]; then pip install -q --no-index --find-links wheelhouse -r requirements.txt
else pip install -q -r requirements.txt; fi
cd backend && PRISM_SEED_DEMO_USERS=1 PRISM_AUTOSEED=1 python run.py
