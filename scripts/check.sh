#!/usr/bin/env bash
# Run locally what CI runs: tests, generated files, repository validation and shell analysis.
#
#   bash scripts/check.sh            everything
#   bash scripts/check.sh --quick    skip the slower installer tests
#   bash scripts/check.sh --strict   fail when an analysis tool is missing instead of skipping it
#
# The shell and workflow analysis is optional: `pip install shellcheck-py actionlint-py` in a
# virtual environment adds it. CI pins its own copy of shellcheck.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
export PYTHONDONTWRITEBYTECODE=1

quick=no
strict=no
for argument in "$@"; do
  case "$argument" in
    --quick) quick=yes ;;
    --strict) strict=yes ;;
    *) echo "usage: bash scripts/check.sh [--quick] [--strict]" >&2; exit 2 ;;
  esac
done

python=python3
command -v python3 > /dev/null 2>&1 || python=python

section() { printf '\n== %s\n' "$1"; }

need() { # need TOOL: succeed when TOOL is installed, otherwise skip it (or fail with --strict)
  if command -v "$1" > /dev/null 2>&1; then return 0; fi
  if [ "$strict" = yes ]; then echo "missing tool: $1" >&2; exit 1; fi
  echo "skipped: $1 is not installed"
  return 1
}

section "Python tests"
"$python" -m unittest discover -s tests -p 'test_*.py'

section "JavaScript tests"
if need node; then node --test tests/test_company.js tests/test_harness.js tests/test_studio.js; fi

section "Generated files are current"
"$python" scripts/build_company.py --check
"$python" scripts/build_studio.py --check

section "Repository validation"
"$python" scripts/validate.py

section "Shell tests"
bash tests/onboarding_safety.sh
bash tests/onboarding_safety.sh --prove
if [ "$quick" = no ]; then
  bash tests/installers_safety.sh
  "$python" tests/project_install_smoke.py
fi

section "Shell and workflow analysis"
if need shellcheck; then shellcheck -S warning bin/company install.sh scripts/check.sh tests/*.sh; fi
if need actionlint; then actionlint; fi

printf '\nall checks passed\n'
