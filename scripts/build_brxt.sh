#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p dist
rm -f "dist/rowanmolecularmodelingagent.brxt"
zip -qr "dist/rowanmolecularmodelingagent.brxt" manifest.json README.md LICENSE NOTICE pyproject.toml uv.lock src skills -x '*/__pycache__/*' '*.pyc' '.venv/*'
echo "dist/rowanmolecularmodelingagent.brxt"
