#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reports
python -m pytest --junitxml=reports/junit.xml "$@"
