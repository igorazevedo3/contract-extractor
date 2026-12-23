#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset OPENAI_API_KEY
export PYTHONDONTWRITEBYTECODE=1
uv run --frozen --offline python -m pytest
# A demo tem ambiente próprio, para não mudar o lock que identifica o candidato.
exec uv run --project demo --frozen --offline python -m pytest demo -c demo/pyproject.toml
