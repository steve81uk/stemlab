#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-main}" in
 main) env=.venv; requirements=requirements.txt; torch=2.5.1 ;;
 lyrics) env=.venv-lyrics; requirements=requirements-lyrics.txt; torch=2.7.1 ;;
 *) echo "Usage: $0 [main|lyrics]" >&2; exit 2 ;;
esac
uv venv --allow-existing --python 3.11 "$env"
uv pip install --python "$env/bin/python" --index-url https://download.pytorch.org/whl/cpu "torch==$torch" "torchaudio==$torch"
uv pip install --python "$env/bin/python" -r "$requirements"
uv pip check --python "$env/bin/python"
