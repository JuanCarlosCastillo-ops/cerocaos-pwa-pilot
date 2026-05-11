#!/usr/bin/env bash
set -euo pipefail
python -m pytest -q
python -m app.export_pilot
