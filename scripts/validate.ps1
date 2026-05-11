$ErrorActionPreference = "Stop"
python -m pytest -q
python -m app.export_pilot
