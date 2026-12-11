# Changelog

Notable changes to Claude, Inc. Loosely follows [Keep a Changelog](https://keepachangelog.com).

## [Unreleased]

Development builds identify themselves as `1.6.0-dev.0`. The latest published
release remains v1.5.1 (eight departments and 54 manuals); the additions below
are available from `main` and have not been tagged as a release.

### Added
- Four individual skill trials for Claude Code, Codex and Gemini CLI. The
  [guide](docs/one-skill.md) covers project-only installation and removal.
  The browser and offline example share the same prompts and answer checks.
- A routing desk. `company route "<request>"` asks an assistant who should handle
  a request, from a knowledge base compiled at each call from the installed
  manuals, charters and CEO manual: a lexical shortlist, the complete index of all
  64 manuals, department playbooks, boundaries and local routing memory. The
  helper never calls a model. `company route check` accepts a decision only if its
  departments, manuals, mode and knowledge base digest fit the roster and the
  contract, and returns the staffing. The `router` agent runs the same procedure in
  Claude Code. `company route record` keeps accepted and rerouted counts per
  request class in `.claude/company-routing.json`, with no request text, and
  `company route eval` self-checks the shortlist, exports labelled requests, and
  scores recorded decisions with exact binomial intervals.
- `--skills a,b` on a department prompt loads only the manuals a route selected.
- A held-out routing test set, `tests/routing-heldout.jsonl`: 144 requests that no
  manual quotes (one English and one French paraphrase per manual, ten requests
  with two owners, six that nobody owns). `company route eval --score FILE
  --labels FILE` scores recorded decisions against caller-supplied labels and
  reports each group, requests that expect no assignment, the modes chosen and
  the manuals per route. First measurement, one run per request with Claude
  Code's smallest model tier on 2026-11-11: `route check` accepted 141 of 144
  first replies and 144 after one correction round, and every accepted decision
  contained the expected manual, in English and in French.
- An executive office (`ceo`, `cto`, `caio`) can own a routing assignment made
  only of its own staff manuals, and `company route check` returns the matching
  `company brief`, `company cto` or `company caio` command. Before this, a request
  that only a staff manual covers had no valid owner.
- A Growth department with six manuals for strategy, account intelligence,
  engineering, experiments, lifecycle growth, and revenue operations; `company
  growth` prepares a focused department brief and `b2b-growth` provides a mission recipe.
- A peer CAIO executive with four senior staff manuals covering workflow design,
  reliability, shared data, and adoption; `company caio` prepares its operating brief.
- Growth playbook, toolkit guidance, and CAIO handoff/evaluation examples for B2B,
  SaaS, services, and ecommerce. Optional Scrapling extraction uses saved HTML
  offline and requires Python 3.10+ independently of the core Python 3.9+ helper.

- `company project impact`, a read-only evidence freshness report computed from
  declared dependencies, recorded artifact hashes and the event history. It names
  accepted work that consumed a version a later accepted task replaced (`stale`),
  accepted files that no longer match the project (`drifted`), their `at-risk`
  consumers, and `conditional` downstream work that stays valid when recertified
  files are byte-identical. It orders recertification in waves and offers a
  `--what-if TASK` view, JSON output and a `--check` exit status. There is no
  schema change, and resume prompts carry the computed result instead of asking
  the assistant to compare hashes by hand.
- `scripts/check.sh` runs what CI runs locally; `CONTRIBUTING.md` explains it.
- `tests/test_validate_gate.py` breaks one rule at a time in a copy of the repository and requires
  `scripts/validate.py` to exit 1 with the message that names it (16 cases). `check_onboarding`,
  the validator's most complex function, is now an orchestrator over six functions; its output on
  191 single-marker mutations is identical before and after.
- `tests/evaluation` holds the harness, the analysis, the held-out request generator and the raw
  results behind the published routing and triggering figures, and `tests/test_evaluation.py`
  reproduces those figures from them. The measured model's identifier is not stored.
- `.editorconfig` and a pull request template.
- Actions are pinned to full commit SHAs, `setup-python` is on one version in every
  workflow, jobs have timeouts, and `.github/dependabot.yml` keeps the actions and the
  optional Growth parser requirement current.
- The Claude Code version CI validates with moved to `.github/claude-code-version`. A weekly
  `claude-code-canary` job validates the plugin with the stable release and warns
  when the pin is behind, since a pin that nothing renews went stale once already.
- The compliance and company-workspace workflows run on pushes to `main`, on pull
  requests and on demand, and a new commit on a pull request cancels the run it
  supersedes. Before, company-workspace ran twice for every commit of a pull
  request (a push and a pull_request run: 30 and 10 of its last 40 runs), and
  compliance ignored pushes to any branch but `main` and a `series-a` branch that
  does not exist. A branch without a pull request now needs a manual run (Actions,
  Run workflow) or a draft pull request to get CI.
- The Pages workflow runs the complete Python and JavaScript test suites and the repository validation
  before it builds the site; it ran a subset before. `actions/checkout` moves to v7 and `actions/upload-pages-artifact` to v5 (Node 24; the
  v4 upload step still ran a Node 20 action) and the
  Claude Code pin to 2.1.330 (the stable release the weekly job validated), installed with an explicit
  `--allow-scripts` for its postinstall step. The validator's own subprocess calls have timeouts.
- shellcheck at warning level on `bin/company`, `install.sh` and the shell tests
  (comment-only directives; no control flow changed). `__pycache__` and `*.pyc` are ignored.

### Changed
- Renamed the Claude Code plugin from `claude-inc` to `orgware`. Claude Code 2.1.287
  and later refuse a third-party plugin name that starts with `claude-` in `claude
  plugin validate`, `claude plugin tag` and the plugin directory, although such a
  plugin still installs and loads. The marketplace keeps the name `claude-inc` and
  declares the rename, so an existing install migrates when the marketplace
  refreshes: run `/plugin marketplace update claude-inc`, then `/plugin install
  orgware@claude-inc` once. Plugin commands, agents and skills move from the
  `claude-inc:` namespace to `orgware:`. The product name, the repository, the
  installers and the `company` CLI are unchanged.
- CI validates the plugin and marketplace manifests with Claude Code 2.1.322
  instead of 2.1.252, and `scripts/validate.py` applies the same naming rule on
  every platform.
- The current company has nine departments, 54 department manuals, and ten staff
  manuals: 64 capabilities, with twelve registered agents: nine departments, CTO,
  CAIO and the routing desk.
- CEO routing distinguishes Growth from Marketing and Sales, and uses CAIO advice
  for material process needs. VPs retain delivery; CTO retains technical/security
  acceptance; CEO remains the sole project-state writer.
- Historical eight-department schema-1 and schema-2 workspaces retain their saved
  roster and frozen policies and remain resumable without implicit migration.
  Growth task ownership requires a new nine-department workspace; CAIO is advisory
  and is not a task department or reviewer enum.
- Rewrote the 64 skill descriptions as one-line capability statements: 5,144
  characters instead of 26,625. Claude Code lists every installed skill inside
  one budget shared by all skills (1% of the context window) and serves its own
  built-in skills first. Measured with Claude Code 2.1.322 on a 1M-token window:
  13 of the company's 67 listed entries had lost their description and the
  listing took about 9,900 tokens; every entry now keeps its description in
  about 4,700. On an 8,000-character budget the built-in skills leave no room
  for any plugin description, before or after this change. The example
  requests moved to a `Typical requests` line under each manual's `When to
  use`. `scripts/validate.py` now fails when the company's listing exceeds
  7,200 characters, a description exceeds 100, or a description is not a plain
  YAML scalar.
- Rewrote the 12 agent descriptions as a role and one `Use for ...` cue: 1,866
  characters instead of 5,839, capped at 180 each by `scripts/validate.py`.
  Agent descriptions are resident in every session. With the two rewrites,
  `claude plugin details` estimates the plugin's always-on cost at about 3,200
  tokens instead of 11,800 (Claude Code 2.1.322, 2026-11-11). The example
  requests the descriptions quoted moved to a `Typical requests` line in each
  charter, where the routing desk's `eval` reads them. Measured on 64 held-out
  English requests with the smallest model tier, tools limited to skills and
  agents, first two turns: a plain request reached the right manual or its
  department in 13 runs with the original descriptions, 18 after the skill
  rewrite and 25 after both. One run per request, so only the first-to-last
  difference stands out (exact sign test p = 0.023, unadjusted). With names
  only, 7 of 53. Department agents were called at most once in any version.
- Refreshed the company illustration and social preview for the nine-department
  roster and peer CEO, CTO, and CAIO executives; aligned the standup and current
  documentation with the department roster and supported reviewers.
### Fixed
- Distinguished the development source from the published roster in package
  versions, installation guidance and the public company page.
- Updated security documentation for Python state helpers, host execution and
  repository bootstrap downloads; third-party skill research remains separate.
- Included the homepage hero and social preview assets in the static Pages
  artifact; social metadata uses the PNG preview for sharing.
- CI: 18 of the 19 `! grep -q` assertions in the compliance workflow could not fail
  their step, because bash exempts a negated command from `set -e`. They guarded the
  onboarding profile cases (a path or profile text leaking into a prompt, an error
  naming a path). A copy of `bin/company` that leaked the injected path passed the
  231-line step with exit 0. The cases now live in `tests/onboarding_safety.sh`, which
  refuses through a helper that does fail, runs against a throwaway directory so it
  can be rerun, and proves its own power: `--prove` runs the cases on a copy whose
  prompt leaks and requires them to fail. `scripts/validate.py` rejects a bare
  negated statement in a workflow or shell test, and a third-party action that is not
  pinned to a full commit SHA.
- The Python tests `test_impact` and `test_route` failed under Python 3.9 (13 errors:
  `Path.write_text(newline=)` needs 3.10), although the helpers run there. A Python
  3.9 job now runs every Python test on each change.

## [1.5.1] - 2026-09-08

### Fixed
- Derived Mission Studio employee and manual totals from the validated catalog,
  with matching HTML fallbacks and the current CEO/CTO company preview image.
- Added catalog-based count checks and an installed schema-2 project lifecycle
  regression covering the bounded harness and CTO review flow.

## [1.5.0] - 2026-09-08

### Added
- A peer CTO executive for technical direction, architecture, agent infrastructure,
  security, skills, and code, with concise decision packets for CEO business arbitration.
- Four CTO staff manuals: `cto-advisor`, `skill-vetting`, `appsec-review`, and
  `agent-evaluation`. The company now has 54 skills: 48 across eight departments
  and six staff skills. Nine registered agents comprise eight VPs and the CTO.
- `company cto` composes the CTO charter and exactly four manuals; the CEO brief
  includes the CTO role while loading specialist manuals only when relevant.
- Optional project harnesses, validated task policies, dynamic work/review guidance,
  mandatory evidence gates, lifetime submission caps, and recorded extensions.
  Schema-1 workspaces stay unchanged until explicit atomic schema-2 activation.
- An unchanged, commit-pinned NVIDIA Skill Inspector reference under Apache-2.0,
  with license and provenance. External scanners and Trail of Bits plugins remain
  optional; no tools are installed and no certification is claimed.

### Changed
- Preserved the eight business task owners and CEO-only serialized state writes;
  this concurrency rule does not subordinate the CTO's technical authority.
- Added schema-2 CTO reviewer support and revision-bound gate evidence. Existing
  accepted work stays historical; reviews open at activation need fresh submission.
- Updated the company illustration, roster, installation counts, and guides for
  the peer executives and bounded loops. Browser tools prepare briefs and inspect
  snapshots; host sessions still perform the work under their existing settings.

## [1.4.1] - 2026-09-08

### Fixed
- Replaced the Windows batch launcher with a locally compiled `company.exe`
  that transports literal arguments directly to Bash. Owned legacy launchers
  migrate transactionally; collisions and modifications fail before publication.
  `-NoBin` leaves existing launchers untouched and is not a migration.
- Preserved fenced Markdown sections in generated employee output examples,
  including internal headings previously truncating 18 of the 50 examples.
- Made browser copy actions distinguish plugin commands (`/claude-inc:company`)
  from direct installation (`/company`), and corrected plugin onboarding guidance.
- Rejected nonportable artifact filenames on new submissions while preserving
  read access to safe legacy project records. Accepting such an old submission
  requires revision, renaming, and resubmission; state is never silently renamed.

### Tests and compatibility
- Added real installed project lifecycle checks, a recording host, Windows
  literal-argument regression checks, and launcher migration/rollback coverage.
- Documented Windows PowerShell 5.1's caller-side quote loss: use `--brief-file`
  for exact text. PowerShell 7's native argument path is covered by the regression.

## [1.4.0] - 2026-09-08

### Added
- Local project workspaces for arbitrary founder briefs, goals, constraints,
  department preferences, tasks, dependencies, review records, and decisions
- `company project` commands to initialize, inspect, start, and resume work in
  native Claude Code, with validated context and normal host permissions
- Task submission with real artifact SHA-256 values, unchanged-artifact review
  checks, explicit blockers, and gated state transitions
- A company-first browser introduction, project workspace guide, architecture
  decision, and project/frontend checks across Linux, macOS, and Windows

### Changed
- The canonical CEO and chief of staff use validated structured project state;
  Markdown ledgers become derived reports when a workspace exists
- The website leads with the complete company; five optional mission recipes
  move to `missions.html`
- Public Pages artifacts use an exact static-file allowlist; confidential local
  project state is excluded

## [1.3.0] - 2026-09-08

### Added
- Mission Studio: a browser workspace that opens locally, shows selected manuals
  and ordered handoffs, and exports prompts, plans, and template-only mission cards
- Five mission recipes: `launch`, `validate`, `release`, `proposal`, and `content`,
  with named deliverables, evidence checks, and a separate final reviewer assignment
- Local `company missions` and `company mission` commands with Markdown, JSON,
  and prompt output; Python 3.9+ is required only for the new mission commands
- Independent Mission Studio CI on Linux, macOS, and Windows, including compiler
  tests, frontend tests, and generated dataset freshness checks

### Fixed
- Made `commands/company.md` the canonical, self-contained CEO manual used by
  `/company` and `company brief`; direct installs now place it at
  `.claude/commands/company.md`, and the unsupported plugin-root `CLAUDE.md` is
  no longer shipped
- Reworked both installers as locked, preflighted transactions with separate
  content and global CLI manifests, commit-addressed immutable remote checkouts,
  safe pruning and conservative rollback that retains recovery state when an
  automatic restoration cannot complete

## [1.2.0] - 2026-08-30

### Added
- Optional three-question team onboarding through `company onboard`, `/onboard`,
  `install.sh --onboard` and `install.ps1 -Onboard`
- Reversible project and global active-team profiles with strict validation;
  all 50 skills remain installed as the available bench
- Suggestions-only skill-gap research policy with explicit consent, candidate
  quality gates and no automatic download, installation or execution
- Validated `profile-context` routing for both CLI and plugin company commands

### Security
- Centralized profile writes in a guarded CLI helper with bounded input, strict
  schema validation, symlink and special-file rejection, private temporary files
  and atomic replacement
- Required separate confirmation before replacing a regular profile and blocked
  global fallback when a project profile is present but invalid

### Fixed
- `bin/company` ends quietly when a reader closes the pipe early
  (`company brief | head -20`). Parents that ignore SIGPIPE (Node, .NET, CI runners)
  pass that `SIG_IGN` down to the CLI, so a closed pipe surfaced as
  `printf: write error: Broken pipe` and status 1 instead of the signal; every
  stdout write now ends the way the default SIGPIPE would, silently with 141
- CI probes a closed pipe on every command, so the noise cannot come back unnoticed

## [1.1.0] - 2026-08-27

### Added
- **Sales department** (8th floor, 6 hires): `account-research`, `draft-outreach`, `call-prep`,
  `proposal-builder`, `objection-handler`, `pipeline-review`
- **Executive staff** (2 hires): `chief-of-staff` (mission ledger, decision log, weekly review)
  and `token-accountant` (books the company's own token spend, reporting to the CFO)
- `company sales` and aliases (`sell`, `revenue`, `deals`); `company brief` now ships the two
  staff manuals alongside the CEO manual

### Changed
- Headcount 42 → 50, departments 7 → 8; README, org chart, CLAUDE.md routing table and manifests updated
- The founding 42 are untouched: the original org chart remains canonical

## [1.0.1] - 2026-07-28

### Fixed
- `install.sh` and `bin/company` are executable in git again: `git clone && ./install.sh` works
- `.gitattributes` forces LF endings, so the scripts survive a checkout on Windows
  (`core.autocrlf=true` used to inject `\r` and break bash)

### Added
- `scripts/validate.py`: the company's compliance officer validates all job descriptions,
  the CLI roster, agent/skill cross-references, README coverage, manifests and shell scripts
- GitHub Actions workflow running that validation plus CLI and install smoke tests on every push and PR
- Issue templates ("Propose a new hire", bug report), `SECURITY.md`, `CODE_OF_CONDUCT.md`, this changelog

## [1.0.0] - 2026-07-12

### Added
- 1 CEO (`CLAUDE.md`, `/company`, `/standup`), 7 departments as subagents, 42 employees as skills
- Three ways to hire: Claude Code plugin marketplace, `curl` installer, universal `company` CLI
