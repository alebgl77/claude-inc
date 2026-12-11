# Try one skill

[Open the interactive examples](https://alebgl77.github.io/claude-inc/#one-skill).
Pick a task and an assistant. **Load sample answer** and **Check answer** work
without an account. Change a field and check again to see what the checker catches.

Each example uses a single `SKILL.md` from the
[reviewed revision](https://github.com/alebgl77/claude-inc/tree/043aa337c60a5430b706b18354c220b654f39d6c/skills).
There is no company installer, CEO routing, project history or background service
in this path. The full plugin and its release cycle are independent.

| Choose a task | Manual | What to look for |
| --- | --- | --- |
| [Check an AI budget](https://alebgl77.github.io/claude-inc/?skill=token-accountant&agent=claude-code#one-skill) | [token-accountant](../skills/token-accountant/SKILL.md) | USD 8 of 10 spent. The 70% alert fires, the 90% alert stays off. |
| [Plan a paired evaluation](https://alebgl77.github.io/claude-inc/?skill=agent-evaluation&agent=codex#one-skill) | [agent-evaluation](../skills/agent-evaluation/SKILL.md) | Six runs planned, zero completed. The candidate still needs approval and improvement is unproven. |
| [Resolve conflicting records](https://alebgl77.github.io/claude-inc/?skill=ai-data-steward&agent=gemini-cli#one-skill) | [ai-data-steward](../skills/ai-data-steward/SKILL.md) | Keep both the 14-day and 7-day sources. Leave the duration unresolved until the owner decides. |
| [Review a technical tradeoff](https://alebgl77.github.io/claude-inc/?skill=cto-advisor&agent=codex#one-skill) | [cto-advisor](../skills/cto-advisor/SKILL.md) | Neither setup meets both constraints. The queue exceeds budget by USD 15 per month. |

## Install only the manual you want

Start in a fresh local Git repository. This isolates the trial from your other
skills and makes cleanup easy.

```sh
git init skill-trial
cd skill-trial
gh skill install --help
```

Use a [GitHub CLI with skill support](https://cli.github.com/manual/gh_skill_install)
and GitHub access. Review the pinned source first. Choose **one** command below
for the budget case, or copy the exact command for your task from the page.
The pin matters because a default install can select an older tagged release.

**Claude Code**

```sh
gh skill install alebgl77/claude-inc token-accountant --pin 043aa337c60a5430b706b18354c220b654f39d6c --agent claude-code --scope project
gh skill list --agent claude-code --scope project
```

**Codex**

```sh
gh skill install alebgl77/claude-inc token-accountant --pin 043aa337c60a5430b706b18354c220b654f39d6c --agent codex --scope project
gh skill list --agent codex --scope project
```

**Gemini CLI**

```sh
gh skill install alebgl77/claude-inc token-accountant --pin 043aa337c60a5430b706b18354c220b654f39d6c --agent gemini-cli --scope project
gh skill list --agent gemini-cli --scope project
```

Check the project path below. Codex and Gemini CLI share a directory, so one
installation covers both. Stop if the target already exists. Avoid `--force`.

| Assistant | Budget example file | How to start in the assistant's input box |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/token-accountant/SKILL.md` | `/token-accountant` followed by the request |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/token-accountant/SKILL.md` | `$token-accountant` followed by the request |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills/token-accountant/SKILL.md` | `Use the token-accountant skill.` followed by the request |

If you already have this revision in a neighboring folder named `claude-inc`,
you can install from that checkout without contacting GitHub. From the
`skill-trial` repository, use the short skill name.

```sh
gh skill install ../claude-inc token-accountant --from-local --agent codex --scope project
```

Local installs can include your source path in tracking metadata. Keep the trial
private. If your CLI lacks `gh skill`, copy just the reviewed skill folder from
`skills/` into the corresponding project directory. Keep the folder name and
`SKILL.md` together. Manual copies have no GitHub CLI tracking metadata.

## Run a case

Open a new session in that repository with a client that supports project skills.
Use your own authorized account and review any trust or activation request.
Paste the page's **prompt into the assistant**, including its prefix. A shell
can expand the dollar sign or interpret a slash as a path. You can also use
the prefix from the table followed by this request.

```text
Two invoice lines, USD 3 and USD 5, are all spend so far this month. Budget is USD 10.
Report evidence (EXACT or ESTIMATED), total USD, whole percent used and which alert
thresholds have been reached. Use only these fictional facts. No commands or file changes.
Reply with one bare JSON object using exactly these keys in any order
(evidence, spent_usd, used_pct, alert_70, alert_90). Use numbers and booleans without quotes.
```

Paste the JSON into the matching example and choose **Check answer**. The expected
budget reply is

```json
{"evidence":"EXACT","spent_usd":8,"used_pct":80,"alert_70":true,"alert_90":false}
```

The checker compares field names, types and values locally. It cannot tell
whether a client activated the skill or whether the skill improved the result.
Check your client's activity for activation. The client can contact its model
provider and incur charges. The page itself sends no prompts or answers.

For your own work, use **Copy template**, replace the brackets with approved
inputs and review the result with your team. The fixed checker only applies to
the fictional case.

## Reproduce the check offline

From a checkout containing [the example](../examples/one-skill.cjs), use Node.js
22 or newer. No package install is needed. The first command prints instructions.
The second pipes a known sample through the checker. The third tests each setup
with a sample and an altered answer. None of these commands installs anything
or starts an assistant.

```sh
node examples/one-skill.cjs token-accountant codex
node examples/one-skill.cjs token-accountant codex --sample | node examples/one-skill.cjs token-accountant codex --check
node examples/one-skill.cjs --self-test
```

To check a saved reply, pipe the contents of the JSON file into `--check`.
Use a single flat object up to 4096 characters. Exit code 0 means the fields
match, 1 means the reply failed the check and 2 means the command failed.
Run `node examples/one-skill.cjs --help` for all names.

## Remove the trial

Close the session. Verify the path, check for edits, and remove only the
skill folder you created inside the trial repository. Other clients can use
the same `.agents/skills` folder. Keep it if another client still needs it.
Run the matching `gh skill list` command again and reopen the client.
