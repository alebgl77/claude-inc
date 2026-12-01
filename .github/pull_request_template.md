## What changes and why

## Checked

- [ ] `bash scripts/check.sh` passes (`--quick` skips the slower installer tests)
- [ ] A "must not appear" check in a workflow or shell test can fail: `refuse`, `! cmd || fail`, or `if cmd; then exit 1; fi`, never a bare `! cmd`
- [ ] A new rule in `scripts/validate.py` has a failing case in `tests/test_validate_gate.py`
- [ ] User-facing changes are in `CHANGELOG.md`

## Not exercised from this branch
