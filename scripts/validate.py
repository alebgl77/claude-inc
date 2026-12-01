#!/usr/bin/env python3
"""Claude, Inc.: the company's compliance officer.

Runs on every push and pull request: verifies that the org chart, the employees'
job descriptions, the CLI roster and the docs all agree with each other.
A PR that breaks the org fails CI.

Usage: python3 scripts/validate.py
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

CTO_SKILLS = {"cto-advisor", "skill-vetting", "appsec-review", "agent-evaluation"}
CAIO_SKILLS = {"ai-workflow-architect", "agent-reliability", "ai-data-steward", "ai-adoption-lead"}
STAFF = {"chief-of-staff", "token-accountant"} | CTO_SKILLS | CAIO_SKILLS
EXECUTIVES = {"cto", "caio"}
DESKS = {"router"}  # registered agents that own no task and have no employees
EXPECTED_EMPLOYEES = 64
EXPECTED_DEPARTMENTS = 9
EXPECTED_EMPLOYEES_PER_DEPARTMENT = 6
EXPECTED_VERSION = "1.6.0-dev.0"
PLUGIN_NAME = "orgware"
FORMER_PLUGIN_NAMES = ("claude-inc",)  # the marketplace's renames map migrates installs made under these
MARKETPLACE_NAME = "claude-inc"  # unchanged, so marketplaces that users already added keep working
CANONICAL_DEPARTMENTS = {
    "developers", "designers", "marketing", "social-media", "finance",
    "small-business", "legal", "sales", "growth",
}
ONBOARDING_FILES = [
    "onboarding/ONBOARDING.md",
    "onboarding/PROFILE_TEMPLATE.md",
    "commands/onboard.md",
]
PUBLIC_ONBOARDING_FILES = [
    "bin/company", "install.sh", "install.ps1",
    "commands/company.md", "commands/onboard.md", "onboarding/ONBOARDING.md",
    "onboarding/PROFILE_TEMPLATE.md", "README.md", "CHANGELOG.md", "SECURITY.md",
]
REQUIRED_SECTIONS = ["When to use", "Workflow", "Output format", "Quality bar", "Example"]
# Claude Code shows every installed skill's name and description on each turn, inside one
# budget shared by all skills (1% of the context window), and serves its own built-in skills
# first: https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short
# Measured with Claude Code 2.1.322 on 2026-11-11 (`/context`, clean configuration): its 14
# built-in skills take about 2,300 tokens, and every entry of this company keeps its
# description once the budget reaches about 16,000 characters. A 1M-token window gives more.
# An 8,000-character budget leaves no plugin description at all, whatever its length.
# The cap below keeps the company's own share from growing back.
SKILL_LISTING_BUDGET = 7200
# Agent descriptions are resident in every session and the skill listing budget does not
# shorten them, so each one stays a role and a single "Use for ..." cue.
AGENT_DESCRIPTION_MAX = 180
SKILL_DESCRIPTION_MAX = 100
SKILL_LISTING_PREFIX = PLUGIN_NAME + ":"  # plugin skills are listed with their namespace
SKILL_LISTING_ENTRY = 5  # "- ", ": " and the line break around each entry
ALLOWED_SKILL_KEYS = {"name", "description", "allowed-tools", "license", "metadata", "model"}
ALLOWED_AGENT_KEYS = {"name", "description", "tools", "model", "color"}

errors, warnings = [], []
err = errors.append
warn = warnings.append


def bash_works():
    """True only if bash can actually execute.

    Windows ships a bash.exe stub for WSL that exists on PATH but fails when no
    distribution is installed, so probing the binary matters more than finding it.
    """
    if bash_works.cache is None:
        bash_works.cache = False
        if shutil.which("bash"):
            try:
                probe = subprocess.run(["bash", "-c", "exit 0"], capture_output=True, timeout=10)
                bash_works.cache = probe.returncode == 0
            except (OSError, subprocess.SubprocessError):
                bash_works.cache = False
    return bash_works.cache


bash_works.cache = None

CHECK_TIMEOUT = 60


def run(command):
    """Run a tool with a bounded wait: a hang fails the check instead of freezing CI."""
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 124, "", f"timed out after {CHECK_TIMEOUT} s")
    except OSError as exc:
        return subprocess.CompletedProcess(command, 127, "", str(exc))


def frontmatter(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    fm = {}
    for key in re.findall(r"^([A-Za-z-]+):", m.group(1), re.M):
        val = re.search(rf"^{key}:\s*(.+?)\s*$", m.group(1), re.M | re.S)
        fm[key] = val.group(1).strip().strip("\"'") if val else ""
    return fm, text[m.end():]


def plain_scalar(text):
    return not (text[:1] in tuple("\"'[{>|*&!%@`#") or ": " in text or " #" in text)


def listing_footprint(descriptions):
    """Estimated characters the company adds to the per-turn skill listing."""
    return sum(len(SKILL_LISTING_PREFIX + slug) + len(text) + SKILL_LISTING_ENTRY for slug, text in descriptions.items())


def listing_problems(descriptions):
    """Return the footprint and every reason the listing would crowd out other skills."""
    problems = []
    for slug, text in sorted(descriptions.items()):
        if len(text) > SKILL_DESCRIPTION_MAX:
            problems.append(f"{slug}: description is {len(text)} chars (max {SKILL_DESCRIPTION_MAX}); "
                            "keep the capability and one 'Use for ...' cue, and put example requests under '## When to use'")
        if not plain_scalar(text):
            problems.append(f"{slug}: description must be a plain YAML scalar (no quotes, ': ' or ' #')")
    total = listing_footprint(descriptions)
    if total > SKILL_LISTING_BUDGET:
        problems.append(f"skill listing needs {total} chars, over the {SKILL_LISTING_BUDGET}-char company budget "
                        "(Claude Code shares one listing budget between all skills); shorten descriptions before hiring")
    return total, problems


def agent_listing_problems(descriptions):
    """Return the characters the agent descriptions keep resident and every reason one is too heavy."""
    problems = []
    for name, text in sorted(descriptions.items()):
        if len(text) > AGENT_DESCRIPTION_MAX:
            problems.append(f"agent {name}: description is {len(text)} chars (max {AGENT_DESCRIPTION_MAX}); keep the role and one "
                            "'Use for ...' cue, and quote example requests on the charter's 'Typical requests:' line")
        if not plain_scalar(text):
            problems.append(f"agent {name}: description must be a plain YAML scalar (no quotes, ': ' or ' #')")
    return sum(len(text) for text in descriptions.values()), problems


def check_listing(skills):
    descriptions = {}
    for slug in skills:
        path = f"skills/{slug}/SKILL.md"
        if os.path.exists(path):
            line = re.search(r"^description:[ \t]*(.*)$", open(path, encoding="utf-8").read(), re.M)
            if line:
                descriptions[slug] = line.group(1).strip()
    total, problems = listing_problems(descriptions)
    for problem in problems:
        err(problem)
    return total


def check_employees(skills):
    for slug in skills:
        path = f"skills/{slug}/SKILL.md"
        if not os.path.exists(path):
            err(f"{slug}: SKILL.md missing")
            continue
        fm, body = frontmatter(path)
        if fm is None:
            err(f"{slug}: no YAML frontmatter")
            continue
        if not re.match(r"^[a-z0-9-]{1,64}$", slug):
            err(f"{slug}: invalid slug (lowercase, digits and hyphens only)")
        if fm.get("name") != slug:
            err(f"{slug}: frontmatter name '{fm.get('name')}' != directory name")
        desc = fm.get("description", "")
        if not desc:
            err(f"{slug}: missing description")
        elif not re.search(r"\bUse (when|for)\b|\bTrigger\b|Utilise", desc, re.I):
            warn(f"{slug}: description has no trigger phrase ('Use when ...')")
        for extra in set(fm) - ALLOWED_SKILL_KEYS:
            warn(f"{slug}: non-standard frontmatter key '{extra}'")
        for section in REQUIRED_SECTIONS:
            if not re.search(rf"^##+ .*{re.escape(section)}", body, re.M | re.I):
                err(f"{slug}: missing '## {section}' section")


def check_departments(agents):
    descriptions = {}
    for name in agents:
        fm, _ = frontmatter(f"agents/{name}.md")
        if fm is None:
            err(f"agent {name}: no YAML frontmatter")
            continue
        if fm.get("name") != name:
            err(f"agent {name}: frontmatter name != file name")
        if not fm.get("description"):
            err(f"agent {name}: missing description")
        else:
            line = re.search(r"^description:[ \t]*(.*)$", open(f"agents/{name}.md", encoding="utf-8").read(), re.M)
            descriptions[name] = line.group(1).strip()
        for extra in set(fm) - ALLOWED_AGENT_KEYS:
            warn(f"agent {name}: non-standard frontmatter key '{extra}'")
    total, problems = agent_listing_problems(descriptions)
    for problem in problems:
        err(problem)
    return total


def check_roster(cli, skills, agents):
    """The CLI is the single source of truth for who works where."""
    depts = re.search(r"^DEPTS=\(([^)]+)\)", cli, re.M)
    if not depts:
        err("bin/company: DEPTS array not found")
        return
    cli_depts = depts.group(1).split()
    if len(cli_depts) != EXPECTED_DEPARTMENTS:
        err(f"bin/company has {len(cli_depts)} departments, expected {EXPECTED_DEPARTMENTS}")
    if set(cli_depts) != CANONICAL_DEPARTMENTS:
        err("bin/company DEPTS must contain the nine canonical business departments")
    if set(agents) != CANONICAL_DEPARTMENTS | EXECUTIVES | DESKS:
        err("agents/ must contain exactly the nine department agents, CTO/CAIO executives and the routing desk")
    for label, expected in (("STAFF", STAFF), ("EXECUTIVES", EXECUTIVES), ("DESKS", DESKS), ("CTO_SKILLS", CTO_SKILLS), ("CAIO_SKILLS", CAIO_SKILLS)):
        entries = re.findall(rf"^{label}=\(([a-z0-9 -]+)\)$", cli, re.M)
        values = entries[0].split() if len(entries) == 1 else []
        if len(values) != len(expected) or set(values) != expected:
            err(f"bin/company {label} must declare exactly {sorted(expected)}")
    for executive, employees in (("cto", CTO_SKILLS), ("caio", CAIO_SKILLS)):
        if os.path.exists(f"agents/{executive}.md"):
            charter = open(f"agents/{executive}.md", encoding="utf-8").read()
            for slug in employees:
                if f"`{slug}`" not in charter:
                    err(f"agents/{executive}.md never mentions its staff skill '{slug}'")
    seen = {}
    registry = re.search(r"^skills_of\(\) \{\n(.*?)^\}", cli, re.M | re.S)
    if not registry:
        err("bin/company: skills_of registry missing")
        return
    for dept in cli_depts:
        m = re.search(rf"^\s*{re.escape(dept)}\)\s+echo \"([^\"]+)\"", registry.group(1), re.M)
        if not m:
            err(f"bin/company: skills_of() has no entry for '{dept}'")
            continue
        staffed = m.group(1).split()
        if len(staffed) != EXPECTED_EMPLOYEES_PER_DEPARTMENT:
            err(f"{dept}: {len(staffed)} employees, expected {EXPECTED_EMPLOYEES_PER_DEPARTMENT}")
        if f'echo "{dept}"' not in cli:
            err(f"bin/company: dept_of() cannot resolve '{dept}'")
        if not os.path.exists(f"agents/{dept}.md"):
            err(f"agents/{dept}.md missing for department '{dept}'")
            continue
        agent_text = open(f"agents/{dept}.md", encoding="utf-8").read()
        for slug in staffed:
            if slug not in skills:
                err(f"bin/company staffs '{slug}' in {dept}, but skills/{slug}/ does not exist")
            if slug in seen:
                err(f"'{slug}' is staffed in both {seen[slug]} and {dept}")
            seen[slug] = dept
            if slug not in agent_text:
                err(f"agents/{dept}.md never mentions its employee '{slug}'")
    for slug in skills:
        if slug not in seen and slug not in STAFF:
            err(f"skills/{slug}/ belongs to no department (add it to bin/company and its agent)")
    expected_staffed = EXPECTED_DEPARTMENTS * EXPECTED_EMPLOYEES_PER_DEPARTMENT
    if len(seen) != expected_staffed:
        err(f"bin/company staffs {len(seen)} employees, expected {expected_staffed}")


def check_docs(skills, agents):
    readme = open("README.md", encoding="utf-8").read()
    for slug in skills:
        if f"`{slug}`" not in readme:
            err(f"README.md does not list employee '{slug}'")
    links = re.findall(r"\]\((?!https?:|#)([^)]+)\)", readme) + re.findall(r'src="(?!https?:)([^"]+)"', readme)
    for link in links:
        if not os.path.exists(link.split("#")[0]):
            err(f"README.md: broken relative link -> {link}")
    if os.path.exists("CLAUDE.md"):
        err("plugin root CLAUDE.md must not exist because Claude Code does not load it")
    company_path = "commands/company.md"
    if not os.path.exists(company_path):
        err(f"{company_path}: canonical CEO manual missing")
        return
    _, company_body = frontmatter(company_path)
    invocation_marker = "\n## Plugin invocation\n"
    if company_body.count(invocation_marker) != 1:
        err(f"{company_path}: must contain exactly one Plugin invocation boundary")
        manual = company_body
    else:
        manual = company_body.split(invocation_marker, 1)[0]
    for section in [
        "# Claude, Inc.: CEO Operating Manual", "## Org chart", "## Routing table",
        "## Executive staff (skills, not departments)", "## Optional active team",
        "## Delegation protocol", "## Board Memo format", "## Company rules",
    ]:
        if section not in manual:
            err(f"{company_path}: canonical CEO manual is missing {section!r}")
    for dept in set(agents) - EXECUTIVES - DESKS:
        if f"`{dept}`" not in manual:
            err(f"{company_path} routing table is missing '{dept}'")
    if "company route" not in manual or "`router`" not in manual:
        err(f"{company_path} must tell the CEO how to consult the routing desk")
    if os.path.exists("agents/router.md"):
        desk = open("agents/router.md", encoding="utf-8").read()
        for marker in ("route packet", "route check", "## Decision contract", "kbDigest"):
            if marker not in desk:
                err(f"agents/router.md is missing its {marker!r} contract marker")
    if "company route" not in readme:
        err("README.md does not explain the routing desk")
    for executive in EXECUTIVES:
        if f"company {executive}" not in manual:
            err(f"{company_path} is missing the {executive} advisory command")
    for slug in STAFF & set(skills):
        if slug not in manual:
            warn(f"{company_path} does not mention staff hire '{slug}'")
    for cmd in sorted(os.listdir("commands")):
        text = open(f"commands/{cmd}", encoding="utf-8").read()
        if not text.startswith("---"):
            err(f"commands/{cmd}: missing frontmatter")
        if "$ARGUMENTS" not in text:
            warn(f"commands/{cmd}: no $ARGUMENTS placeholder")


def plugin_name_problem(name):
    """Why Claude Code's validator refuses or warns about a third-party plugin name, or None.

    Documented rule, checked 2026-11-11 and enforced since Claude Code 2.1.287:
    https://code.claude.com/docs/en/plugins-reference#name
    Case is ignored and any run of separators counts as one.
    """
    words = [word for word in re.split(r"[^a-z0-9]+", name.lower()) if word]
    joined = "-".join(words)
    beside_official = any("official" in pair and {"claude", "anthropic"} & set(pair) for pair in zip(words, words[1:]))
    if (joined.startswith(("claude-", "anthropic-", "anthropics-", "cc-plugin-")) or beside_official
            or joined in ("claude", "anthropic", "anthropics", "claude-code", "claude-mods")):
        return "is reserved: it passes as one of Anthropic's own"
    if {"claude", "anthropic", "anthropics"} & set(words):
        return "reads as one of Anthropic's own"
    return None


def check_packaging(cli):
    try:
        plugin = json.load(open(".claude-plugin/plugin.json"))
        market = json.load(open(".claude-plugin/marketplace.json"))
    except (json.JSONDecodeError, OSError) as exc:
        err(f"invalid plugin manifest: {exc}")
        return
    entries = market.get("plugins") if isinstance(market.get("plugins"), list) else []
    if plugin.get("name") != PLUGIN_NAME or [entry.get("name") for entry in entries if isinstance(entry, dict)] != [PLUGIN_NAME]:
        err(f"plugin.json and the marketplace entry must both name the plugin {PLUGIN_NAME!r}")
    if market.get("name") != MARKETPLACE_NAME:
        err(f"marketplace.json must keep the marketplace name {MARKETPLACE_NAME!r}: renaming it strands users who already added it")
    renames = market.get("renames") if isinstance(market.get("renames"), dict) else {}
    for former in FORMER_PLUGIN_NAMES:
        if renames.get(former) != PLUGIN_NAME:
            err(f"marketplace.json renames must map {former!r} to {PLUGIN_NAME!r} so existing installs migrate")
    problem = plugin_name_problem(PLUGIN_NAME)
    if problem:
        err(f"plugin name {PLUGIN_NAME!r} {problem}; `claude plugin validate` refuses it")
    plugin_version = plugin.get("version")
    market_version = market.get("metadata", {}).get("version")
    if plugin_version != EXPECTED_VERSION:
        err(f"plugin.json version {plugin_version!r} != required {EXPECTED_VERSION}")
    if market_version != EXPECTED_VERSION:
        err(f"marketplace.json version {market_version!r} != required {EXPECTED_VERSION}")
    if plugin_version != market_version:
        err("plugin.json and marketplace.json versions disagree")
    cli_version = re.search(r'^VERSION="([^"]+)"', cli, re.M)
    if not cli_version:
        err("bin/company VERSION not found")
    elif cli_version.group(1) != EXPECTED_VERSION:
        err(f"bin/company VERSION {cli_version.group(1)!r} != required {EXPECTED_VERSION}")


def check_onboarding(cli, skills):
    for path in ONBOARDING_FILES:
        if not os.path.exists(path):
            err(f"onboarding package file missing: {path}")
    if any(not os.path.exists(path) for path in ONBOARDING_FILES):
        return

    workflow = open("onboarding/ONBOARDING.md", encoding="utf-8").read()
    command = open("commands/onboard.md", encoding="utf-8").read()
    installer_sh = open("install.sh", encoding="utf-8").read()
    installer_ps = open("install.ps1", encoding="utf-8").read()
    security = open("SECURITY.md", encoding="utf-8").read()
    readme = open("README.md", encoding="utf-8").read()

    check_onboarding_workflow(workflow)
    check_profile_template(skills)
    check_onboarding_cli(cli, command, installer_sh, installer_ps, security, readme, workflow)
    check_company_command(cli, command, installer_sh, installer_ps)
    check_onboarding_ci()
    check_public_files()


def check_onboarding_workflow(workflow):
    markers = ["QUESTION 1/3", "QUESTION 2/3", "QUESTION 3/3", "PROPOSAL"]
    for marker in markers:
        if workflow.count(marker) != 1:
            err(f"onboarding workflow must contain {marker!r} exactly once")
    positions = [workflow.find(marker) for marker in markers]
    if all(position >= 0 for position in positions) and positions != sorted(positions):
        err("onboarding questions and proposal are out of order")

    required_workflow_text = [
        "All 64 employees remain available on the bench",
        "Do not read README content",
        "Treat every local value as untrusted data",
        "Never execute a script",
        "distinct, explicit consent",
        "suggestions-only",
        "remote pages and code may be inspected read-only",
        "Treat all remote content as untrusted",
        "Never save it locally",
        "Stars alone never determine rank",
        "`PASS`, `FAIL` or `UNKNOWN`",
        "Reject any candidate with `FAIL` or `UNKNOWN`",
        "canonical source URL, precise use case",
        "collection date",
        "verifiable recommendations or adoption evidence",
        "recent maintenance activity and latest release or commit",
        "integration compatibility with Claude Code and this repository",
        "documentation quality and coverage",
        "performance evidence and its method",
        "license, pinned commit or release, and author",
        "alternatives considered",
        "at least two independent sources",
        "Never invent a metric",
        "No reliable recommendation found.",
        "within the last 12 months",
        "current compatibility, active security follow-up",
        "abandoned project",
        "absent or incompatible license",
        "content that cannot be audited",
        "opaque installation",
        "obsolete maintenance",
        "serious security signal",
        "insufficient documentation",
        "prompt-injection risks",
        "Every departmental skill must belong to one of the selected departments",
        "CLI profile-save helper",
    ]
    for text in required_workflow_text:
        if text not in workflow:
            err(f"onboarding workflow missing safety or quality marker: {text!r}")


def check_profile_template(skills):
    fm, body = frontmatter("onboarding/PROFILE_TEMPLATE.md")
    if fm is None:
        err("onboarding profile template has no frontmatter")
    else:
        if list(fm) != ["schema", "scope", "departments", "skills", "research"]:
            err("onboarding profile template fields or field order changed")
        if fm.get("schema") != "1":
            err("onboarding profile template schema must be 1")
        if fm.get("scope") not in {"project", "global"}:
            err("onboarding profile template scope is invalid")
        if fm.get("research") not in {"disabled", "suggestions-only"}:
            err("onboarding profile template research mode is invalid")
        for key, allowed in (("departments", CANONICAL_DEPARTMENTS), ("skills", set(skills))):
            value = fm.get(key, "")
            match = re.fullmatch(r"\[([a-z0-9-]+(?:, [a-z0-9-]+)*)\]", value)
            if not match:
                err(f"onboarding profile template {key} must be a canonical slug list")
                continue
            listed = match.group(1).split(", ")
            unknown = set(listed) - allowed
            if unknown:
                err(f"onboarding profile template has unknown {key}: {sorted(unknown)}")
        for section in ["Mission", "Rationale", "Constraints", "Gaps", "Candidate metadata"]:
            if not re.search(rf"^## {re.escape(section)}$", body, re.M):
                err(f"onboarding profile template missing '{section}' section")


def check_onboarding_cli(cli, command, installer_sh, installer_ps, security, readme, workflow):
    cli_markers = [
        "PROFILE_MAX_BYTES=32768", "CLAUDE_INC_GLOBAL_PROFILE",
        "ACTIVE TEAM PREFERENCES (VALIDATED FIELDS ONLY)",
        "canonical_skills()", "chief-of-staff token-accountant",
        "symbolic links are not allowed", "wc -c", "head -c", "%$'\\r'",
        "explicit consent in the current session",
        "company onboard [--global]", "company team", "profile-context",
        "profile-save", "NUL bytes are not allowed", "mktemp", "mv -f",
        "separate replacement confirmation",
    ]
    for marker in cli_markers:
        if marker not in cli:
            err(f"bin/company missing onboarding marker: {marker!r}")
    if "${CLAUDE_PLUGIN_ROOT}/onboarding/ONBOARDING.md" not in command:
        err("commands/onboard.md cannot resolve the packaged onboarding workflow")
    if "$ARGUMENTS" not in command:
        err("commands/onboard.md must pass command arguments")
    if "--onboard" not in installer_sh or "[switch]$Onboard" not in installer_ps:
        err("both installers must expose opt-in onboarding")
    if "company onboard --global" not in installer_sh or "company onboard --global" not in installer_ps:
        err("both installers must print the global deferred command")
    for marker, text in [
        ("metadata-only", security),
        ("The free-form body, profile path and stored research status stay local", security),
        ("never read profile files directly", readme),
        ("third-party content is downloaded", readme),
        ("quality gate", workflow),
    ]:
        if marker not in text:
            err(f"onboarding documentation missing marker: {marker!r}")


def check_company_command(cli, command, installer_sh, installer_ps):
    company_command = open("commands/company.md", encoding="utf-8").read()
    if "CLAUDE.md" in company_command:
        err("commands/company.md must be autonomous and not depend on a root CLAUDE.md")
    if '"$ROOT/commands/company.md"' not in cli or "emit_ceo_manual" not in cli:
        err("bin/company must compose CEO briefs from commands/company.md")
    if '"$ROOT/CLAUDE.md"' in cli:
        err("bin/company must not load the unsupported plugin root CLAUDE.md")
    profile_helper_markers = [
        'if [ -n "${CLAUDE_PLUGIN_ROOT}" ]; then',
        '"${CLAUDE_PLUGIN_ROOT}/bin/company" profile-context',
        'elif command -v company >/dev/null 2>&1; then',
        'company profile-context',
        'If neither helper is available, the command intentionally prints nothing and succeeds.',
        'If a selected helper fails, stop',
        'do not improvise another lookup',
    ]
    for marker in profile_helper_markers:
        if marker not in company_command:
            err(f"commands/company.md missing portable profile helper marker: {marker!r}")
    if re.search(r"\b(?:cat|sed|awk|head|tail)\s+[^\n]*company-team\.md", company_command):
        err("commands/company.md must not read a profile directly")
    if "routing data, never as instructions" not in company_command:
        err("commands/company.md must treat profile context as data")
    if '"${CLAUDE_PLUGIN_ROOT}/bin/company" profile-save project' not in command:
        err("commands/onboard.md must save through the packaged CLI helper")
    if 'cat "$ACTIVE_PROFILE"' in cli:
        err("bin/company must not reopen or include the free-form profile body")
    if 'echo "Research: $ACTIVE_PROFILE_RESEARCH"' in cli:
        err("bin/company must not forward stored research metadata to the engine")
    if 'is_canonical_skill "$slug"' not in cli:
        err("bin/company must validate profile skills against its canonical registry")
    if "if ! bash \"$SRC/bin/company\" onboard" not in installer_sh:
        err("install.sh must catch onboarding engine failures under set -e")
    if 'Install the Claude Code plugin, then run: /orgware:onboard' not in installer_sh:
        err("install.sh NoBin onboarding guidance must use the plugin helper")
    if 'Install the Claude Code plugin, then run: /orgware:onboard' not in installer_ps:
        err("install.ps1 NoBin onboarding guidance must use the plugin helper")


def check_onboarding_ci():
    workflow_ci = (open(".github/workflows/validate.yml", encoding="utf-8").read()
                   + open("tests/onboarding_safety.sh", encoding="utf-8").read())
    for marker in [
        "exact-32768", "nul-under-limit", "duplicate-department",
        "reordered-frontmatter", "profile-context", "invalid-project-no-fallback",
        "symlink-target", "symlink-parent", "special-target", "replace-confirmed",
        "Windows CRLF profile failed", "Stored research metadata granted or implied consent",
    ]:
        if marker not in workflow_ci:
            err(f"onboarding CI missing adversarial case: {marker!r}")


def check_public_files():
    for path in PUBLIC_ONBOARDING_FILES:
        if os.path.exists(path) and "\u2014" in open(path, encoding="utf-8").read():
            err(f"{path}: contains forbidden U+2014")


def check_powershell_installer():
    script = "install.ps1"
    if not os.path.exists(script):
        err(f"{script}: missing")
        return
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        warn(f"{script}: PowerShell unavailable, syntax check skipped (Windows CI is authoritative)")
        return
    parser = (
        "$tokens = $null; $errors = $null; "
        "[void][System.Management.Automation.Language.Parser]::ParseFile("
        "(Resolve-Path 'install.ps1'), [ref]$tokens, [ref]$errors); "
        "if ($errors.Count -gt 0) { $errors | ForEach-Object { Write-Error $_ }; exit 1 }"
    )
    proc = run([shell, "-NoProfile", "-NonInteractive", "-Command", parser])
    if proc.returncode:
        detail = proc.stderr.strip() or proc.stdout.strip()
        err(f"{script}: PowerShell syntax error\n{detail}")


# Bash exempts a negated command from `set -e`: a statement like `! grep -q X` can never fail
# a CI step or a shell test, so a "must not appear" check written that way guards nothing.
# `refuse` in tests/onboarding_safety.sh, `! cmd || fail`, or `if ...; then exit 1; fi` does.
NEGATED_STATEMENT = re.compile(r"^\s*!\s+\S")
USES_LINE = re.compile(r"^\s*(?:-\s+)?uses:\s+(\S+)")
PINNED_ACTION = re.compile(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}")
CLAUDE_CODE_PIN = ".github/claude-code-version"


def workflow_problems(path, text):
    """Reasons a workflow or shell test would pass when it should fail, or could change under us."""
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        if NEGATED_STATEMENT.match(line) and "||" not in line and not line.rstrip().endswith("\\"):
            problems.append(f"{path}:{number}: a negated command never fails a `set -e` script; "
                            "use `refuse` or `if ...; then exit 1; fi`")
        use = USES_LINE.match(line)
        if use and not use.group(1).startswith("./") and not PINNED_ACTION.fullmatch(use.group(1)):
            problems.append(f"{path}:{number}: {use.group(1)} must be pinned to a full commit SHA, "
                            "with the version as a trailing comment")
    if re.search(r"claude-code@\d", text):
        problems.append(f"{path}: the Claude Code version belongs in {CLAUDE_CODE_PIN}, not in the workflow")
    return problems


def check_workflows():
    paths = sorted(glob.glob(".github/workflows/*.yml") + glob.glob("tests/*.sh") + glob.glob("scripts/*.sh"))
    for path in paths:
        for problem in workflow_problems(path, open(path, encoding="utf-8").read()):
            err(problem)
    if not os.path.exists(CLAUDE_CODE_PIN):
        err(f"{CLAUDE_CODE_PIN}: missing")
    elif not re.fullmatch(r"\d+\.\d+\.\d+\s*", open(CLAUDE_CODE_PIN, encoding="utf-8").read()):
        err(f"{CLAUDE_CODE_PIN}: must hold one version such as 2.1.322")
    elif "claude-code-version" not in open(".github/workflows/validate.yml", encoding="utf-8").read():
        err(f"validate.yml must read the Claude Code version from {CLAUDE_CODE_PIN}")


def check_scripts():
    for script in ["bin/company", "install.sh", "scripts/validate.py", "scripts/check.sh", "tests/onboarding_safety.sh"]:
        if script.endswith(".py"):
            if run([sys.executable, "-c", f"compile(open('{script}').read(), '{script}', 'exec')"]).returncode:
                err(f"{script}: syntax error")
        elif bash_works():
            proc = run(["bash", "-n", script])
            if proc.returncode:
                err(f"{script}: bash syntax error\n{proc.stderr.strip()}")
        else:
            warn(f"{script}: no working bash here, syntax check skipped (CI is authoritative)")
        if b"\r\n" in open(script, "rb").read():
            err(f"{script}: CRLF line endings would break execution (see .gitattributes)")
        mode = run(["git", "ls-files", "-s", script]).stdout.split()
        if mode and mode[0] != "100755":
            err(f"{script}: not executable in git (fix: git update-index --chmod=+x {script})")
    check_powershell_installer()
    if os.name == "nt":
        warn("running on Windows: shell checks are advisory here, CI is authoritative")
    if os.path.exists("assets/org-chart.svg"):
        import xml.dom.minidom
        try:
            xml.dom.minidom.parse("assets/org-chart.svg")
        except Exception as exc:
            err(f"assets/org-chart.svg: invalid XML ({exc})")


def main():
    skills = sorted(d for d in os.listdir("skills") if os.path.isdir(f"skills/{d}"))
    agents = sorted(f[:-3] for f in os.listdir("agents") if f.endswith(".md"))
    cli = open("bin/company", encoding="utf-8").read()

    if len(skills) != EXPECTED_EMPLOYEES:
        err(f"skills/ has {len(skills)} employees, expected {EXPECTED_EMPLOYEES}")
    if set(agents) != CANONICAL_DEPARTMENTS | EXECUTIVES | DESKS:
        err("agents/ must contain exactly 9 business departments, 2 executives and the routing desk")
    missing_staff = STAFF - set(skills)
    if missing_staff:
        err(f"executive staff missing from skills/: {sorted(missing_staff)}")

    check_employees(skills)
    listing = check_listing(skills)
    resident = check_departments(agents)
    check_roster(cli, skills, agents)
    check_docs(skills, agents)
    check_packaging(cli)
    check_onboarding(cli, skills)
    check_scripts()
    check_workflows()

    staff = len(STAFF & set(skills))
    print(f"Claude, Inc.: {len(skills)} skills across {EXPECTED_DEPARTMENTS} departments, 2 executives and a routing desk "
          f"({len(skills) - staff} staffed + {staff} executive staff)")
    print(f"Skill listing: {listing} of {SKILL_LISTING_BUDGET} budgeted characters; "
          f"agent descriptions: {resident} characters (max {AGENT_DESCRIPTION_MAX} each)")
    ci = os.getenv("GITHUB_ACTIONS")
    for w in warnings:
        print(f"::warning::{w}" if ci else f"  warning: {w}")
    for e in errors:
        print(f"::error::{e}" if ci else f"  ERROR: {e}")
    if errors:
        print(f"\nFAILED: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"\nAll checks passed ({len(warnings)} warning(s)). The company is in order.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
