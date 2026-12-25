#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/kit_lock.py check
python3 -m unittest discover -s tests
python3 scripts/build_site.py --check
PYTHONPATH="vendor:${PYTHONPATH:-}" python3 -m ipe_web_kit.geocheck public --config geo.json
echo GREEN
