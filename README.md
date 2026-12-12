[![Claude, Inc. — How long is the trial? The CRM says 14 days. Billing says 7. Who decides?](studio/identity/cover.jpg)](https://alebgl77.github.io/claude-inc/)

# Claude, Inc.

**What should your agent tell Sales?** Both records are current. Neither takes
priority. [Make the call in your browser](https://alebgl77.github.io/claude-inc/)
or [try the same case with `ai-data-steward`](https://alebgl77.github.io/claude-inc/?skill=ai-data-steward&agent=gemini-cli#one-skill)
in Claude Code, Codex or Gemini CLI.

**[Try one skill](https://alebgl77.github.io/claude-inc/#one-skill)** ·
**[Build a release plan in your browser](https://alebgl77.github.io/claude-inc/missions.html#mission=release)** ·
**[Try a change across teams offline](#try-a-change-across-teams)**

Claude, Inc. gives your assistant a library of **64 skill manuals** across nine
departments. Use one on its own or ask the CEO in Claude Code to coordinate
work across teams. The CEO turns your brief into tasks, collects files and
review evidence, and resumes from a local project workspace next session.

Claude Code provides the session, agent tools, model and permissions.
The manuals define the roles and instructions. The project workspace keeps
the task and decision history.

**Development source: `1.6.0-dev.0` (unreleased).** The latest published release,
[v1.5.1](https://github.com/alebgl77/claude-inc/releases/tag/v1.5.1), has eight
departments, 54 manuals and peer CEO/CTO. Growth and CAIO are additions on `main`.
See the [unreleased changelog](CHANGELOG.md#unreleased).

[![compliance](https://github.com/alebgl77/claude-inc/actions/workflows/validate.yml/badge.svg)](https://github.com/alebgl77/claude-inc/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Contribute](https://img.shields.io/badge/contributions-welcome-orange)](CONTRIBUTING.md)

[Company illustration](studio/company-team.png) ·
[Explore the company](https://alebgl77.github.io/claude-inc/) ·
[Project workspace guide](docs/project-workspace.md) ·
[Growth playbook](docs/growth-playbook.md) ·
[Growth toolkit](docs/growth-toolkit.md) ·
[CAIO operating model](docs/caio-operating-model.md) ·
[Routing desk](docs/routing-desk.md) ·
[Architecture and alternatives](docs/architecture.md) ·
[Visual asset guide](docs/visual-assets.md) ·
[Roadmap](ROADMAP.md)

## Try one skill

[Choose a task and your assistant](https://alebgl77.github.io/claude-inc/#one-skill).
Check an AI budget, plan a paired evaluation, reconcile conflicting records or
review a technical decision. Pick Claude Code, Codex or Gemini CLI to get the
project-only install command, a fictional case and a template for your own work.

For a quick preview, load the budget sample and change `alert_90` to `true`.
The local checker flags the mistake because USD 8 of 10 is only 80%.
You can also try the checker offline from this checkout with Node.js 22+.

```sh
node examples/one-skill.cjs --self-test
```

[Install, verify and remove one manual](docs/one-skill.md) ·
[Read the offline example](examples/one-skill.cjs)

## Try a change across teams

Your free trial drops from 14 days to 7. Which files need another review?

**In the browser**, open the [release preset](https://alebgl77.github.io/claude-inc/missions.html#mission=release).
Paste the brief below and choose **Download plan**. The Markdown file pairs your
brief with a checklist for reproducing the issue, testing the fix and reviewing
rollback steps. The browser runs no agents and needs no API key.

```text
Our scheduling app is switching new accounts from a 14-day trial to 7 days.
The homepage still promises 14 days to everyone. Existing accounts keep 14.
Check the new signup flow and an existing account. Record missing evidence.
Draft release notes and rollback steps. Do not deploy, tag or push.
```

**In a terminal**, run the [offline example](examples/trial_change.py) from
the development source with Git and Python 3.9+. After cloning, it needs no
network access, package installation, Claude account or model.

```bash
git clone --depth 1 https://github.com/alebgl77/claude-inc.git
cd claude-inc
python3 examples/trial_change.py
```

On Windows use `py -3 examples/trial_change.py` for the last command.

The example creates five sample files in a temporary workspace, simulates their
acceptance, changes the trial length and runs the real `impact --check` command.
It verifies the check passes again after restoring the original file.

| File | Expected result | Next step |
| --- | --- | --- |
| `trial.md` | `drifted` | Confirm the changed source. |
| `offer.md`, `quote.md` | `at-risk` | Review the two files that used the old trial length. |
| `banner.md` | `conditional` | Revisit it if the reviewed offer changes. |
| `login.md` | `fresh` | Leave this independent file alone. |

The two paths are independent. The local check follows declared dependencies
and file hashes. It cannot infer whether a changed promise is correct.
To use the same check on your own work, [record the tasks and their inputs](docs/project-workspace.md#tasks-and-review),
then run `company project impact --check` before shipping.

## Hire everyone in 60 seconds

The commands below install the **development source on `main`**, including
Growth and CAIO. For the last published release, inspect and install a clone
checked out at `v1.5.1`; its eight-department roster differs from this guide.

**Claude Code plugin**: install in Claude Code, then open your project folder:

```text
/plugin marketplace add alebgl77/claude-inc
/plugin install orgware@claude-inc
/orgware:company Build the first version of my appointment-booking business for tutors
```

The CEO clarifies material unknowns and uses the packaged helper to initialize
or resume project state when available. It selects the departments your project
needs; all nine remain available for new projects.
Plugin commands use the `orgware:` namespace. Directly installed commands
use `/company` instead. The plugin is named for the organizational layer a
technology needs beside its hardware and software; the marketplace and the
repository keep the name `claude-inc`.

**Already installed as `claude-inc@claude-inc`?** The plugin identifier changed
because Claude Code 2.1.287 and later reserve plugin names that start with
`claude-`. The marketplace declares the rename, so Claude Code moves your
settings to the new identifier when the marketplace refreshes. Run these once:

```text
/plugin marketplace update claude-inc
/plugin install orgware@claude-inc
```

Commands, agents, and skills move from `claude-inc:` to `orgware:`.

**CLI and local files**: install the company, including the `company` command:

```bash
curl -fsSL https://raw.githubusercontent.com/alebgl77/claude-inc/main/install.sh | bash
```

Or inspect a clone and run its installer:

```bash
git clone https://github.com/alebgl77/claude-inc
cd claude-inc
./install.sh
```

On Windows, run `./install.ps1` from the clone. The installer compiles
`company.exe` locally with the Windows .NET Framework compiler; it requires
Bash, such as Git for Windows. No launcher binary is downloaded. Python 3.9+
is required for project and mission commands; direct Python entry points also
work without Bash. See the
[Windows instructions](docs/project-workspace.md#windows-without-bash).

Use `--brief-file founder-brief.txt` for literal text on Windows PowerShell 5.1:
that shell can alter embedded quotes before a native command receives them.
PowerShell 7 preserves the tested literal arguments. The native launcher
replaces an unchanged, manifest-owned `company.cmd` transactionally; modified
or unowned launchers stop installation for inspection.

Use `./install.sh --project` or `./install.ps1 -Project` to install into the
current project's `.claude/` directory. `--no-bin` / `-NoBin` installs only the
Claude Code files. `-NoBin` neither compiles nor migrates the Windows launcher;
it does not repair an existing `company.cmd`. Installers retain their collision checks and managed-file
transactions; they stop before replacing unmanaged or modified content.
A project install includes `.claude/commands/company.md`; invoke `/company`
explicitly when you want CEO coordination.

## Start your project, then resume the company

From the folder where the actual work belongs:

```bash
company project init --name "Tutor desk" \
  --brief "Build a booking product for independent tutors, from offer to working prototype." \
  --departments developers,designers,marketing \
  --goal "A tutor can create a booking link and a student can request a lesson" \
  --constraint "Use supplied facts; leave publication and purchases to me"

company project start
```

`init` creates `.claude/company/project.json` with your brief, goals, constraints,
and routing preferences. It does not fabricate tasks or alter your onboarding
profile. `start` launches a real Claude Code session in that project with the
packaged company plugin and resume instructions. It uses Claude Code's normal
permissions and configured model; it does not start a daemon or enforce a spend
budget. Claude Code must already be available and configured.

The CEO sets business priorities; the peer CTO sets technical direction across
architecture, agent infrastructure, security, skills, and code. Their handoff is
finding → business impact → options/tradeoffs → recommendation → decision needed,
with technical acceptance criteria ready for the delivery team.
The peer CAIO owns process effectiveness, shared context, handoffs, and adoption
across teams. Consult it for a material operating problem; each VP keeps delivery
ownership and the CTO retains technical and security acceptance.

The CEO records task contracts, starts work after its dependencies are accepted,
and delegates with the host's available agent tools. Departments produce actual
files. Submission records the files' SHA-256 hashes and moves a task to review;
an acceptance records a different department, CEO, or (in schema 2) CTO as
reviewer and requires those files to be unchanged. **Hashes establish file
identity, not correctness; reviewer labels are declarations, not authentication.**
Review the evidence.

```bash
company project status
company project status --format json
company project impact                 # accepted work made stale by a later change
company project start                  # resume from the same folder
company project prompt                 # inspect or copy the resume instructions
```

When a decision changes after other teams have built on it, `company project
impact` lists the accepted work that consumed the old version, the downstream
work that stays valid if recertified files are byte-identical, and the project
files that no longer match their accepted hashes. `--what-if TASK` sizes a
change before anyone makes it. The report is computed locally from declared
dependencies and recorded hashes, with no model call. It does not judge content
or see undeclared reuse. See
[evidence freshness](docs/project-workspace.md#evidence-freshness-and-recertification).

The [workspace guide](docs/project-workspace.md) covers task commands, blocked
work, review, privacy, and using a different assistant. The structured project
record remains the task source of truth. A Board Memo or Markdown ledger is a
report derived from it.

Existing schema-1 and schema-2 projects with the historical eight-department
roster remain readable and resumable through their normal lifecycle. Their saved
roster and frozen policies stay intact; no implicit migration adds Growth tasks.
Use a new nine-department workspace when Growth must own tasks. Never edit the
project JSON to change the roster. CAIO advice does not add a task-owner or
reviewer enum; the CTO remains a supported reviewer where the schema allows it.

## Optional harnesses and bounded review loops

For project work that needs explicit review gates, choose a stage and effort:

```bash
company project harness profiles
company project status --format json  # read the current revision
company project harness generate --stage build --effort balanced --expected-revision 1
company project loop next --format json
company project loop prompt
```

Replace `1` with the current revision. Enabling a harness is an explicit choice:
schema-1 projects remain unchanged until activation. The CEO selects useful
skills and project-specific criteria; the local compiler checks that plan and
adds the task contract and two business checks. Light, balanced, and deep allow
2, 3, and 5 lifetime submissions per task. These limits count submitted attempts,
not model calls, time, or spending. A recorded extension can raise a cap to 10.

Review uses the current `loop next` template, a different reviewer label, actual
submitted evidence files, and passing results for every gate. The helper checks
the recorded contract and artifact hashes; it does not run tests or judge the
quality of the work. Existing accepted work stays historical. See the
[complete harness and review example](docs/harness-loops.md).

## The org chart

```mermaid
graph TD
    subgraph EXEC["Peer executives"]
        CEO["CEO / business direction"]
        CTO["CTO / technical direction"]
        CAIO["CAIO / AI process effectiveness"]
        CEO <--> CTO
        CEO <--> CAIO
        CTO <--> CAIO
    end
    CEO --> DEV["Developers / 6 skills"]
    CEO --> DES["Designers / 6 skills"]
    CEO --> MKT["Marketing / 6 skills"]
    CEO --> SOC["Social Media / 6 skills"]
    CEO --> FIN["Finance / 6 skills"]
    CEO --> SMB["Small Business / 6 skills"]
    CEO --> LEG["Legal / 6 skills"]
    CEO --> SAL["Sales / 6 skills"]
    CEO --> GRO["Growth / 6 skills"]
    CEO -.-> COS["chief-of-staff"]
    CEO -.-> DESK["routing desk"]
    FIN -.-> TOK["token-accountant"]
    CTO -.-> TECH["cto-advisor / skill-vetting / appsec-review / agent-evaluation"]
    CAIO -.-> AI["ai-workflow-architect / agent-reliability / ai-data-steward / ai-adoption-lead"]
```

The CEO owns business coordination and serializes project updates to prevent
competing writes; that implementation rule does not subordinate the CTO or CAIO.
The CTO owns technical fitness; the CAIO owns cross-team AI operating effectiveness. Department agents
apply the relevant employee manuals. Independent assignments can run in
parallel when the host supports it; the company does not assume subagents can
spawn nested subagents. A host without delegation can use explicit department
passes, with that limitation made visible.

## Optional team preferences

Onboarding chooses preferred departments and skills; it does not remove the
rest of the company or create project tasks:

```text
/orgware:onboard          # plugin, project profile
/orgware:onboard --global # plugin, global profile
company onboard             # CLI onboarding
company team                # inspect active routing preferences
```

Installer users can opt in with `--onboard` or `-Onboard`. With `--no-bin` or
`-NoBin`, onboarding is deferred to the plugin. Project profiles take precedence
over global profiles. `company brief` and `/company` obtain only normalized
scope, departments, and skills from the profile validator, never its free-form
body or research status. An invalid project profile blocks global fallback.
Stored preferences do not authorize network access.
Both commands never read profile files directly.
The plugin form of the CEO command is `/orgware:company`; its onboarding and
standup commands are `/orgware:onboard` and `/orgware:standup`.

Profiles remain separate from `.claude/company/project.json`; project commands
leave `company-team.md` untouched. Saving profiles uses the existing strict
schema, 32,768-byte limit, safe temporary write, and atomic replacement. Replacing
an existing profile still requires the existing explicit replacement option.

## Optional mission recipes

[Mission Studio](https://alebgl77.github.io/claude-inc/missions.html) provides six
starting recipes: `launch`, `validate`, `release`, `proposal`, `content`, and `b2b-growth`.
They are convenient examples inside the broader company, not its boundary.
Open `studio/missions.html` locally or use the terminal:

```bash
company missions
company mission launch --brief "Launch my invoicing app for freelancers" --format prompt
```

Recipes compile a self-contained prompt with selected manuals, staged handoffs,
and evidence checks. They do not initialize your project or execute its tasks.
The browser's cards and preset links omit your edited brief. Manual byte counts
compare source files; they are not token, cost, or runtime estimates. Read the
[Mission Studio guide](docs/mission-studio.md).

## Work with one department

For a focused request, use a department directly:

```bash
company dev "my tests fail after the last refactor"
company legal "review the NDA in nda.md"
company marketing "draft ad variants using the supplied product facts"
company growth "Qualify B2B accounts from supplied signals and prepare a Sales handoff" --print
```

Skills can also be invoked directly. The CEO is useful when work needs
coordination, dependencies, decisions, or continuity across sessions.

For a focused technical decision, use `company cto "review our integration plan" --print`.
It includes the peer CTO charter and only its four staff manuals. CTO decisions
and CEO business arbitration should unblock teams without unnecessary status ceremony.

For an operating problem across teams, use
`company caio "Repair the evidence handoff from Growth to Sales" --print`.
It composes the CAIO charter and its four manuals; apply the specialists the task
actually needs. `company growth` composes the Growth charter and six manuals.
Both commands prepare scoped work through the available host, not a connected CRM.

Growth starts with B2B account signals, qualification, experiments, and a usable
Sales handoff. Marketing owns research, positioning, copy, and creative; Sales
owns outreach and deals. The same Growth skills cover SaaS activation, services
offers, and ecommerce retention when those are the founder's outcomes. See the
[Growth playbook](docs/growth-playbook.md) and the
[CAIO handoff example](docs/caio-operating-model.md#worked-b2b-example-signal-to-growth-to-sales-to-feedback).

The [Growth toolkit](docs/growth-toolkit.md) documents optional tool choices.
Its Scrapling helper extracts from saved local HTML offline and requires an
optional Scrapling dependency with Python 3.10+; core project and mission commands
remain Python 3.9+. Firecrawl, PostHog, GrowthBook, and Langfuse are evaluated
options, not installed or connected services. No tool bundle is installed implicitly.

## Ask the routing desk who should handle it

When the owner of a request is not obvious, ask before staffing it:

```bash
company route "Our trial page converts at 1.8% and the new pricing needs a legal check"
company route check < decision.json
company marketing --skills cro,copywriting "Audit the trial page and rewrite what the audit flags"
company route record --decision-file decision.json --outcome accepted
```

An assistant decides, from a knowledge base compiled at each call from the
installed manuals and charters: a shortlist of matching manuals, the complete
index of all 64, each department's own playbooks, and how earlier routes in
this folder ended. The helper never calls a model. It checks the decision
against the roster and rejects an unknown department, a manual from the wrong
team, or a route that does not match the packet it was decided from. In Claude
Code the same desk is the `router` agent, which reads its packet outside the
CEO's context and returns only the decision.

`--skills` loads only the manuals a route selected instead of all six. A route
is a staffing proposal, not authority. The [routing desk guide](docs/routing-desk.md)
reports a first measurement on 144 held-out requests and explains how to rerun
it on your assistant.

## Meet the company

<details open>
<summary><b>👨‍💻 Developers</b> - VP of Engineering</summary>

| Employee | Role | Superpower |
|---|---|---|
| `superpowers` | Skill Forge | 14-skill power pack |
| `context7` | Docs Fetcher | Live library docs |
| `mcp-builder` | Tool Wright | Wire up MCP servers |
| `skill-creator` | Skill Smith | Build your own skills |
| `webapp-testing` | QA Engineer | Browser-test your app |
| `claude-mem` | Memory Keeper | Persistent memory |

</details>

<details>
<summary><b>🎨 Designers</b> - VP of Design</summary>

| Employee | Role | Superpower |
|---|---|---|
| `ui-ux-pro-max` | Design Lead | Full UI/UX system |
| `taste` | Taste Maker | Design-taste critic |
| `frontend-design` | Front of House | Build front-end UIs |
| `transitions` | Motion Artist | CSS motion library |
| `web-artifacts` | Prototyper | Live web prototypes |
| `brand-guidelines` | Brand Keeper | Build a brand kit |

</details>

<details>
<summary><b>📣 Marketing</b> - CMO</summary>

| Employee | Role | Superpower |
|---|---|---|
| `copywriting` | Word Smith | High-converting copy |
| `ai-seo` | Search Whisperer | Rank in AI search |
| `cro` | Conversion Lead | Lift conversion rates |
| `ad-creative` | Ad Maker | Ad headlines & visuals |
| `customer-research` | Voice of Customer | Synthesise user voice |
| `lead-magnets` | Bait Master | Build lead magnets |

</details>

<details>
<summary><b>📱 Social Media</b> - Head of Social</summary>

| Employee | Role | Superpower |
|---|---|---|
| `post-writer` | Ghostwriter | Write LinkedIn posts |
| `profile-optimizer` | Profile Doctor | Optimise your profile |
| `reels-scripting` | Reel Writer | Script your Reels |
| `hook-generator` | Hook Smith | Scroll-stopping hooks |
| `voice-builder` | Voice Coach | Clone your voice |
| `youtube-thumbnail` | Cover Tester | Test thumbnail covers |

</details>

<details>
<summary><b>💰 Finance</b> - CFO</summary>

| Employee | Role | Superpower |
|---|---|---|
| `financial-statements` | Statement Builder | Build the statements |
| `journal-entry` | Journal Keeper | Post journal entries |
| `reconciliation` | Reconciler | Reconcile the books |
| `variance-analysis` | Variance Analyst | Explain the variances |
| `audit-support` | Auditor | Prep for audit |
| `close-management` | The Closer | Run the close |

</details>

<details>
<summary><b>🏪 Small Business</b> - COO</summary>

| Employee | Role | Superpower |
|---|---|---|
| `cash-flow-snapshot` | Cash Watcher | Snapshot your cash |
| `invoice-chase` | Debt Chaser | Chase late invoices |
| `plan-payroll` | Payroll Planner | Plan payroll |
| `margin-analyzer` | Margin Analyst | Analyse margins |
| `tax-prep` | Tax Prepper | Prep your taxes |
| `run-campaign` | Campaign Runner | Run a campaign |

</details>

<details>
<summary><b>⚖️ Legal</b> - General Counsel</summary>

| Employee | Role | Superpower |
|---|---|---|
| `review-contract` | Contract Reviewer | Review any contract |
| `triage-nda` | NDA Triage | Fast NDA review |
| `compliance-check` | Compliance Officer | Check compliance |
| `legal-risk-assessment` | Risk Assessor | Flag legal risk |
| `vendor-check` | Vendor Vetter | Vet a vendor |
| `signature-request` | Signature Wrangler | Route for signature |

</details>

<details>
<summary><b>🤝 Sales</b> - VP of Sales <i>(Series A hire)</i></summary>

| Employee | Role | Superpower |
|---|---|---|
| `account-research` | Prospector | Actionable prospect intel |
| `draft-outreach` | Cold Emailer | Outreach that earns replies |
| `call-prep` | Deal Prepper | Walk into calls sharp |
| `proposal-builder` | Rainmaker | Proposals that close |
| `objection-handler` | Persuader | Turn pushback into progress |
| `pipeline-review` | Pipeline Doctor | Pipeline truth, weekly plan |

</details>

<details>
<summary><b>📈 Growth</b> - VP of Growth</summary>

| Employee | Role | Superpower |
|---|---|---|
| `growth-strategy` | Growth Strategist | Prioritized growth hypotheses and a measurable operating plan |
| `account-intelligence` | Account Intelligence Analyst | Sourced account signals and qualification evidence |
| `growth-engineering` | Growth Engineer | Bounded data and experiment tooling with explicit contracts |
| `growth-experiments` | Experiment Designer | Test plans, decision thresholds, and honest result interpretation |
| `lifecycle-growth` | Lifecycle Strategist | Activation, retention, and expansion workflows |
| `revenue-operations` | Revenue Operations Lead | Funnel definitions, handoffs, and reconciled operating measures |

</details>

<details>
<summary><b>🏛️ Executive staff</b> - attached to the C-suite <i>(Series A hires)</i></summary>

| Employee | Reports to | Superpower |
|---|---|---|
| `chief-of-staff` | CEO | Project context, task contracts, decision log, weekly review |
| `token-accountant` | CFO | Reports from observed or supplied usage records |
| `cto-advisor` | CTO | Technical constraints, architecture decisions, skill selection |
| `skill-vetting` | CTO | Source/license/hash review, static risk, separate signature verification |
| `appsec-review` | CTO | Defensive threat models, diffs, dependency and secrets hygiene |
| `agent-evaluation` | CTO | Paired skill trials, measured results, uncertainty and costs |
| `ai-workflow-architect` | CAIO | Cross-team stages, dependencies, and acceptance contracts |
| `agent-reliability` | CAIO | Failure diagnosis, rework, and operating evidence |
| `ai-data-steward` | CAIO | Minimal shared context, provenance, and freshness |
| `ai-adoption-lead` | CAIO | Bounded pilots, usable runbooks, and adoption decisions |

</details>

## How it works

The company combines native host roles with a small local state helper:

| On the org chart | In this repo | Mechanism |
|---|---|---|
| **CEO** | `commands/company.md`; `/orgware:company` in the plugin, `/company` in direct installs | Business direction, priorities, arbitration, and serialized state updates |
| **CTO** | `agents/cto.md`; `company cto` | Peer executive: technical direction, architecture, infrastructure, security, skills, and code |
| **CAIO** | `agents/caio.md`; `company caio` | Peer executive: AI process effectiveness, handoffs, context quality, and adoption |
| **9 departments** | Nine department charters in `agents/` | Native host agents; independent assignments may run in parallel |
| **54 department manuals** | `skills/*/SKILL.md` | Six per department; VPs apply the relevant capabilities per task |
| **10 staff skills** | Two coordination/usage manuals, four CTO manuals, and four CAIO manuals | Skill packaging; this grouping does not define executive authority |
| **Project workspace** | `.claude/company/project.json` | Validated tasks, dependencies, artifact hashes, reviews, and decisions |
| **Routing desk** | `agents/router.md`; `company route` | An assistant routes from a knowledge base compiled from the installed manuals; the helper checks the decision against the roster |
| **Optional harness** | Local schema-2 task policies and loop guidance | Required review gates, lifetime submission caps, and explicit extensions |
| **Evidence freshness** | `company project impact` | Stale, drifted, and conditional work from recorded hashes and declared dependencies, in recertification waves |

```
you → project brief → CEO → department assignments → files + review → project state + Board Memo
```

[![The full organization map: peer CEO, CTO, and CAIO, nine departments, and 64 skill manuals](assets/org-chart.svg)](assets/org-chart.svg)

The roles and manuals available to your project. [Open the full organization map](assets/org-chart.svg).

Every employee follows the same contract: **When to use → Workflow → Output format → Quality bar → Example.** That's what makes all 64 manageable and PRs reviewable.

And the company audits itself: `python3 scripts/validate.py` (run in CI on every push) checks every job description, cross-references the CLI roster against the departments, and fails the build if an employee is hired twice, orphaned, or missing from the docs.

## Works with any CLI

The `company` CLI composes self-contained prompts: a department charter plus its six manuals, or a peer CTO/CAIO charter plus its four manuals. If `claude` is installed it runs it; otherwise pipe it anywhere:

```bash
company roster                                   # meet the team
company team                                     # show active routing preferences
company onboard --print                          # inspect the onboarding prompt
company brief "launch my product"                # CEO mode
company route "who should handle this?"          # routing desk: a checked staffing decision
company finance "reconcile bank.csv vs ledger.csv"
company design "critique screenshot.png" --print | gemini   # any engine
CLAUDE_INC_ENGINE=codex company dev "add tests"              # or set an engine
```

The role manuals travel as plain text. `company project start` specifically
uses native Claude Code so its agents, skills, and plugin context are available.
For another assistant, inspect `company project prompt` and provide the named
local files and tools it needs; delegation, permissions, and persistence depend
on that host. A copied prompt does not turn every assistant into a compatible
execution adapter.

### Skill-gap research

Onboarding can flag missing capabilities. It researches candidates only after
separate, explicit consent and returns suggestions only. Each candidate is
checked for source quality, current maintenance, compatibility, documentation,
license, security, third-party adoption and available performance evidence.
Stars include a collection date and never decide the ranking alone. Remote
content is inspected read-only, treated as untrusted and never saved locally.
Candidates fail if they are abandoned, opaque, unauditable, insecure,
incompatible or poorly documented. During this onboarding research, no third-party content is downloaded,
copied, installed or executed.

### CTO skill verification and cybersecurity

The four CTO manuals are first-party procedures. `skill-vetting` also includes
an unchanged, commit-pinned [NVIDIA Skill Inspector reference](skills/skill-vetting/references/nvidia-skill-inspector.md)
with its Apache-2.0 license and [provenance](skills/skill-vetting/references/PROVENANCE.md).
It is reference material inside one skill, not an additional registered employee.
The local wrapper's evidence format, permissions, and trust boundaries take precedence.

NVIDIA SkillSpector and SkillEvaluator, Cisco's scanner, and linked Trail of Bits
plugins remain optional external tools. They are not installed automatically;
Trail of Bits skill text is not bundled. Missing tools are `NOT RUN`. Source
review, runtime usefulness, and signature provenance are different checks;
none gives this company or a candidate NVIDIA certification. Source snapshots
were checked on 2026-09-08 and do not update themselves. The project's Python
runtime remains 3.9+; the optional SkillSpector 2.11.1 snapshot requires Python
3.12 through 3.14. See the [vetting manual](skills/skill-vetting/SKILL.md).

## Where the company goes next

The [proposed roadmap](ROADMAP.md) asks what it would take for one changed
business decision to reach every affected department, with useful results the
founder can inspect. Four horizons set the order:

- **Next:** [prove a real company delivery](ROADMAP.md#a-the-first-real-company-delivery) through repeated local pilots and human review.
- **After that:** [connect decisions across teams](ROADMAP.md#b-one-decision-every-affected-team), preserving accepted history while proposing affected rework. A first read-only slice, `company project impact`, is in the development source.
- **Then:** [let teams earn their place](ROADMAP.md#c-teams-that-earn-their-place) through measured staffing and skill trials.
- **Exploration:** [fork the company](ROADMAP.md#d-fork-the-company-compare-the-options) to compare isolated business scenarios before choosing a direction.

These are future proposals with evidence gates, not shipped capabilities or
release dates. The founder keeps the final mandate; CEO, CTO, and CAIO bring the
business, technical, and operating tradeoffs together.

## FAQ

**Do I need a company for every request?** No. Use a skill or department for a focused change. Use the CEO and project workspace when ownership, dependencies, reviews, and continuity help.

**Does `/company` use model tokens?** Yes, when the host executes work. Activating a department can create another model context. Manual-size comparisons do not predict the total usage, and Claude, Inc. does not enforce a budget.

**Finance/Legal outputs?** Decision support requiring appropriate professional review. The department manuals require limitations to be stated; instructions cannot guarantee an assistant follows them.

**What does the company cost when I am not using it?** About 3,200 tokens per session, as `claude plugin details` estimated it with Claude Code 2.1.322 on 2026-11-11: one line for each of the 64 manuals, 12 agents and 3 commands. CI caps the manuals' listing at 7,200 characters and each agent description at 180. Claude Code serves its own built-in skills first, inside one listing budget shared by all skills (1% of the context window). On a 1M-token window every manual keeps its description. On an 8,000-character budget none does, and Claude then sees the manuals' names only. Manual bodies load only when a skill is used.

**Can I hire more employees?** Yes: [we're hiring](CONTRIBUTING.md). One PR = one new employee.

## Credits

- Org chart concept: **[Build Your Whole Team with Claude](https://charliehills.substack.com)** by Charlie Hills; this repo is the runnable formalisation of that map.
- Some employees are self-contained homages to great ecosystem projects: [obra/superpowers](https://github.com/obra/superpowers), [Context7](https://github.com/upstash/context7), claude-mem.
- Built with [Claude Code](https://docs.claude.com/en/docs/claude-code) subagents, skills and plugins.

## License

[MIT](LICENSE) for first-party content. The vendored NVIDIA reference retains
its [Apache-2.0 license](skills/skill-vetting/references/LICENSE.nvidia).

## Author

Built and maintained by **[Alexandre Beguel](https://github.com/alebgl77)**, Agentic AI Architect and external CAIO based in Paris. He works on production GenAI, LLMOps, LLM FinOps and evidence-first AI governance. [beguel.com](https://beguel.com/) · [LinkedIn](https://www.linkedin.com/in/beguel/) · [Profile in English, French and Spanish](https://alebgl77.github.io/)

---

<div align="center">

**If your new workforce ships something, [⭐ star the company](https://github.com/alebgl77/claude-inc) - it's cheaper than payroll.**

</div>
