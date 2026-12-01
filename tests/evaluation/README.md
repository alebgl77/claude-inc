# Routing and triggering evaluation

The measurements behind the routing and triggering figures in `docs/routing-desk.md` and
`CHANGELOG.md`: the held-out requests, the harness that ran them, the raw results and the
analysis that turns them into the published numbers.

| File | What it is |
|---|---|
| `../routing-heldout.jsonl` | 144 requests no manual quotes: one English and one French paraphrase per manual, ten with two owners, six that nobody owns |
| `make_heldout.py` | Generates that file (`--check` fails unless the committed file is exactly its output) |
| `run.py` | Runs `claude -p` on each request, for routing decisions (`route`) or first-turn skill triggering (`trigger`) |
| `analyze.py` | Scores the stored results; `python3 tests/evaluation/analyze.py` prints every figure |
| `results/` | The raw rows of the runs made on 2026-11-11 with Claude Code 2.1.322 |

`python3 -m unittest discover -s tests -p test_evaluation.py` reproduces the published figures
from `results/`, so a change to the scoring or to the stored files cannot move them unnoticed.

## What was measured

- **Routing.** The prompt `company route "<request>" --print` composes goes to Claude Code's smallest
  model tier with no tools; the reply goes through `company route check`. `routing-first-reply.jsonl`
  holds the first replies, `routing-after-correction.jsonl` the same requests after the rejected
  decisions were sent back once with the check's problems, and `routing-before-fix.jsonl` an earlier
  pass on the contract before an office could own staff-only work.
- **Triggering.** The request is sent as the first user message to a session whose tools are `Skill`
  and `Task`; the run stops at the first call to either. Four plugin versions are compared on the 64
  English requests: the original descriptions, after the skill rewrite, after the agent rewrite, and
  with names only (a listing budget that leaves no description).

## Rerunning

```bash
git worktree add ../arm HEAD            # a checkout of the plugin version under test
export ANTHROPIC_API_KEY=...            # a clean configuration has no login
python3 tests/evaluation/run.py route --arm ../arm --labels tests/routing-heldout.jsonl \
  --groups english,french,composite,unowned --out first.jsonl
python3 tests/evaluation/run.py route --arm ../arm --labels tests/routing-heldout.jsonl \
  --groups english,french,composite,unowned --correct first.jsonl --out corrected.jsonl
python3 tests/evaluation/run.py trigger --arm ../arm --labels tests/routing-heldout.jsonl --out triggering.jsonl
python3 tests/evaluation/analyze.py first.jsonl corrected.jsonl
```

Each run is a model call your account is billed for: about $0.0025 per routing decision at list
prices (the stored `cost` field), under a dollar for the whole stored set. Runs are resumable and stop
near the account's rate limits. Linux or macOS only.

## Reading the numbers

- The `problems` field stored in a routing row is the check's verdict when the run was made. `analyze.py`
  counts first-reply acceptance from it, and scores correctness with today's contract, so
  `routing-before-fix.jsonl` scores differently now than it did then.
- The identifier of the measured model was removed from the stored rows (`smallest-tier`). Nothing
  else was edited.
- One model tier, one run per request, and requests written for this test, each with a clear owner by
  construction. Real requests are vaguer, and another assistant may behave differently: rerun the test
  on yours. With six comparisons between versions, a single p-value of 0.023 does not survive a
  correction for multiple comparisons.
