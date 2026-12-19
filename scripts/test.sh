#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec uv run --no-project --no-sync --python "${VIRTUAL_ENV:-.venv}/bin/python" python -m unittest discover -s tests -v
