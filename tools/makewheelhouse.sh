#!/usr/bin/env sh
# Run once on a computer WITH internet. Downloads every Python package into wheelhouse/
# so the system can later be installed on a computer with no internet.
# Use the same operating system and Python version as the offline computer.
cd "$(dirname "$0")/.." || exit 1
python3 -m pip download -r requirements.txt -d wheelhouse
echo "Done. Copy the whole project folder, including wheelhouse, to the offline computer."
