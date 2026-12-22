#!/usr/bin/env bash
# Render build script — pin Python 3.12 and install prod dependencies.
set -euo pipefail

PY_MAJOR="${PYTHON_MAJOR_VERSION:-$(python -c 'import sys; print(sys.version_info.major)')}"
PY_MINOR="${PYTHON_MINOR_VERSION:-$(python -c 'import sys; print(sys.version_info.minor)')}"

if [[ "${PY_MAJOR}" -ne 3 || "${PY_MINOR}" -ge 13 ]]; then
  echo "ERROR: Python 3.12 is required (detected ${PY_MAJOR}.${PY_MINOR})."
  echo "In Render → Environment, set PYTHON_VERSION=3.12.0 and redeploy."
  echo "Also ensure Root Directory is blank (repo root), not backend/."
  exit 1
fi

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
