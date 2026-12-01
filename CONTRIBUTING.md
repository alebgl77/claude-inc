# Contributing — open a position

Claude, Inc. hires by pull request. One PR = one new employee (or one promotion of an existing one).

## Hiring a new employee (adding a skill)

1. Create `skills/<slug>/SKILL.md`:

```markdown
---
name: <slug>
description: <What it does, then one "Use for ..." or "Use when ..." cue. Third person, at most 100 characters.>
---

# <Display Name> — <Role>

> <One-line tagline>

## When to use
## Workflow
## Output format
## Quality bar
## Example
```

   Keep the description that short on purpose. Claude Code shows every installed
   skill's name and description on each turn inside one budget shared by all
   skills (1% of the context window), serves its own built-in skills first, and
   drops the descriptions that no longer fit. `python3 scripts/validate.py`
   fails when the whole company needs more than 7,200 characters. End
   `## When to use` with a `- Typical requests: "...", "..."` line quoting real
   phrasings: that is where the detail belongs, it loads only when needed, and the
   [routing desk](docs/routing-desk.md) reads it from there.

2. Put them on a team: add the slug to the VP roster in `agents/<department>.md`, to `skills_of()` in `bin/company`, and to the department table in `README.md`.
3. That's it. Departments stay at whatever size makes sense — 6 was the founding class, not a law.

A department or executive `description` in `agents/<name>.md` stays resident in every
session, so the validator caps it at 180 characters: the role and one `Use for ...`
cue. Quote example requests on a `Typical requests: "...", "..."` line under the
charter's `## Your team` table instead; the routing desk's `eval` reads them from there.

## Quality bar (we do fire)

- The description names the job in words a user would say, in at most 100 characters; real example requests go under `## When to use`.
- Workflows are numbered, concrete, and executable by a model with no extra context.
- Output formats are explicit templates, not vibes.
- No placeholder prose. If a section says nothing, delete it.
- Skills must work with zero external dependencies; optional MCPs may be mentioned as upgrades.

## Checking a change

`bash scripts/check.sh` runs what CI runs: the Python and JavaScript tests, the generated
files, `scripts/validate.py`, the shell tests and, when installed, shellcheck and actionlint.
`--quick` skips the slower installer tests and `--strict` fails when a tool is missing.

CI runs on pushes to `main`, on pull requests and on demand (Actions, Run workflow). A branch
without a pull request gets no automatic run, so open a draft pull request to get one.

Four rules keep CI honest:

- A check that something must not appear cannot be written `! grep -q X`. Bash exempts a
  negated command from `set -e`, so that line never fails. Use `refuse grep -q X` in
  `tests/onboarding_safety.sh`, `! grep -q X || fail "..."` in `tests/installers_safety.sh`, or
  `if grep -q X; then exit 1; fi` in a workflow. `scripts/validate.py` rejects the bare form.
- Third-party actions are pinned to a full commit SHA with the version as a trailing
  comment (`uses: owner/action@<sha> # v4`). Dependabot moves both together.
- A new rule in `scripts/validate.py` needs a failing case in `tests/test_validate_gate.py`: the gate
  only ever runs on a repository that passes, so a rule that stops matching would go unseen.
- The Claude Code version that CI validates the plugin with lives in
  `.github/claude-code-version`. A weekly job runs the stable release against the plugin and
  warns when the pin is behind, so bumping it is a one-line pull request.

## Promotions (improving a skill)

Sharpen triggers, tighten workflows, add a better example. Keep diffs surgical.

## Everything else

Typos, docs, installer fixes: just send it.
