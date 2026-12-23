#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python -m compileall -q -f app
python - <<'PY'
import json
from urllib.request import urlopen

with urlopen("http://127.0.0.1:8000/api/health", timeout=5) as response:
    if response.status != 200 or json.load(response).get("status") != "ok":
        raise SystemExit("Unexpected health response")
print("Python syntax and /api/health passed")
PY
