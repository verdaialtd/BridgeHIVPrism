@echo off
cd /d %~dp0
if not exist .venv python -m venv .venv
call .venv\Scripts\activate
if exist wheelhouse (pip install -q --no-index --find-links wheelhouse -r requirements.txt) else (pip install -q -r requirements.txt)
cd backend
set PRISM_SEED_DEMO_USERS=1
set PRISM_AUTOSEED=1
python run.py
