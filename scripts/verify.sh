#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset OPENAI_API_KEY
export PYTHONDONTWRITEBYTECODE=1
exec uv run --frozen --offline python -m pytest
