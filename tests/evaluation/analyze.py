#!/usr/bin/env python3
"""Summarise the measurement runs stored in tests/evaluation/results.

    python3 tests/evaluation/analyze.py                   every stored run
    python3 tests/evaluation/analyze.py my-routing.jsonl  also a routing file of your own (a path)

Routing decisions are re-scored with `company route eval --score --labels` under the contract of the
checkout this script sits in. The `problems` stored in each row are the check's verdict when the run was
made, which is what "accepted at the first reply" counts; a run made before the contract allowed an office
to own staff-only work can therefore score differently here.
"""
import collections
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / "skills/chief-of-staff/scripts"))
import route  # noqa: E402

KB = route.compile_kb(REPO)
OWNER = {item["id"]: item["owner"] for item in KB["skills"]}
OFFICE = {item["id"]: item["office"] for item in KB["skills"]}
CI = route.binomial_interval


def rows(name):
    path = Path(name) if Path(name).is_file() else HERE / "results" / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def pct(hits, total):
    if not total:
        return "n/a"
    low, high = CI(hits, total)
    return f"{hits}/{total} = {hits / total:.0%} [{low:.0%}-{high:.0%}]"


def sign_test(better, worse):
    n = better + worse
    if not n:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(better, worse) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def routing(name, labels="tests/routing-heldout.jsonl", verbose=True):
    data = [row for row in rows(name) if row.get("ok")]
    if not data:
        print(name, "no rows")
        return
    with tempfile.TemporaryDirectory(prefix="evaluation-answers.") as directory:
        directory = str(Path(directory).resolve())  # the scorer refuses a path that goes through a symbolic link, as /var does on macOS
        answers = Path(directory) / "answers.jsonl"
        answers.write_text("".join(json.dumps({"request": row["request"], "decision": row["decision"]}, ensure_ascii=False) + "\n" for row in data), encoding="utf-8")
        scored = json.loads(subprocess.run([sys.executable, str(REPO / "skills/chief-of-staff/scripts/route.py"), "eval", "--score", str(answers), "--labels", str(REPO / labels)],
                                           capture_output=True, text=True, check=True, cwd=directory).stdout)
    print(f"\n=== ROUTING {name}: {len(data)} decisions, models {sorted({m for row in data for m in row['models']})}")
    print("first-pass valid:", pct(sum(1 for row in data if not row["problems"]), len(data)), "| reply is JSON only:", sum(1 for row in data if row.get("replyIsJsonOnly")),
          "| mean cost $%.4f, total $%.2f, mean %.1fs" % (sum(row["cost"] or 0 for row in data) / len(data), sum(row["cost"] or 0 for row in data), sum(row["seconds"] for row in data) / len(data)))
    print("rejections:", collections.Counter(problem.split(";")[0][:64] for row in data for problem in row["problems"]).most_common(8))
    for group, cells in scored["groups"].items():
        print(f"  {group:10s} " + " | ".join(f"{key}: {pct(cell['correct'], cell['scored'])}" for key, cell in cells.items()))
    print("  overall    " + " | ".join(f"{key}: {pct(scored[key]['correct'], scored[key]['scored'])}" for key in ("skill", "department", "unowned")),
          "| modes", scored["modes"], "| manuals per route", scored["manualsPerRoute"], "| invalid", scored["invalidDecisions"])
    by_group = collections.defaultdict(lambda: collections.Counter())
    calibration = collections.defaultdict(lambda: [0, 0])
    shortlist = collections.defaultdict(lambda: [0, 0])
    first = collections.defaultdict(lambda: [0, 0])
    wrong = []
    for row in data:
        decision = row["decision"] if not row["problems"] else None
        group = row["group"]
        by_group[group]["mode:" + (decision["mode"] if decision else "invalid")] += 1
        chosen = [skill for item in (decision or {}).get("assignments", []) for skill in item["skills"]]
        by_group[group]["manuals"] += len(chosen)
        by_group[group]["routes"] += bool(chosen)
        if group in ("english", "french"):
            expected = row["expected"][0]["skill"]
            hit = expected in chosen
            if decision:
                calibration[(group, decision["confidence"])][0] += hit
                calibration[(group, decision["confidence"])][1] += 1
            ranked = route.rank(KB, row["request"])[:6]
            cell = shortlist[(group, expected in ranked)]
            cell[0] += hit
            cell[1] += 1
            first[group][0] += chosen[:1] == [expected]
            first[group][1] += 1
            if not hit:
                wrong.append((row["id"], expected, decision["mode"] if decision else "invalid", chosen, (decision or {}).get("confidence"),
                              [alt["skills"] for alt in (decision or {}).get("alternatives", [])], row["problems"][:1]))
        elif group == "composite":
            both = all(item["skill"] in chosen for item in row["expected"])
            by_group[group]["both owners"] += both
            if not both:
                wrong.append((row["id"], [item["skill"] for item in row["expected"]], decision["mode"] if decision else "invalid", chosen, None, None, row["problems"][:1]))
        else:
            if chosen or not decision:
                wrong.append((row["id"], None, decision["mode"] if decision else "invalid", chosen, None, None, row["problems"][:1]))
    for group, counter in by_group.items():
        print(f"  {group:10s} " + ", ".join(f"{key}={value}" for key, value in sorted(counter.items()) if key.startswith("mode:") or key == "both owners"),
              "| manuals per route %.2f" % (counter["manuals"] / counter["routes"]) if counter["routes"] else "")
    print("  expected manual listed first:", {group: pct(*cell) for group, cell in first.items()})
    print("  by stated confidence:", {key: pct(*cell) for key, cell in sorted(calibration.items())})
    print("  by shortlist (expected manual inside the six?):", {key: pct(*cell) for key, cell in sorted(shortlist.items())})
    if verbose:
        for item in wrong:
            print("   WRONG", item)
    return {"decisions": len(data), "accepted": sum(1 for row in data if not row["problems"]), "scored": scored,
            "bothOwners": by_group["composite"]["both owners"]}
    return {row["id"]: row for row in data}


def outcome(row):
    """Classify the first Skill or agent call seen in the observation window."""
    expected = row["expected"][0]["skill"]
    department = OWNER[expected] if OWNER[expected] != "staff" else OFFICE[expected]
    targets = [(name, (target or "").split(":")[-1], ":" in (target or "")) for _, name, target in row["calls"] if name in ("Skill", "Task", "Agent") and target]
    if any(name == "Skill" and target == expected for name, target, _ in targets):
        return "skill"
    if any(name != "Skill" and target == department and plugin for name, target, plugin in targets):
        return "department"
    if any(name != "Skill" and target == "router" and plugin for name, target, plugin in targets):
        return "router"
    if any(plugin for _, _, plugin in targets):
        return "other-company"
    if targets:
        return "built-in"
    return "none"


def triggering(names):
    arms = {}
    for label, name in names:
        data = {row["id"]: row for row in rows(name) if row.get("ok")}
        if data:
            arms[label] = data
    print("\n=== TRIGGERING (first two assistant turns, tools limited to Skill and Task)")
    for label, data in arms.items():
        tally = collections.Counter(outcome(row) for row in data.values())
        total = len(data)
        right = tally["skill"] + tally["department"]
        company = right + tally["router"] + tally["other-company"]
        init = next(iter(data.values())).get("init") or {}
        print(f"  {label:8s} n={total} right owner {pct(right, total)} (skill {tally['skill']}, department agent {tally['department']}) | any company entry {pct(company, total)}"
              f" | router {tally['router']} other {tally['other-company']} built-in {tally['built-in']} none {tally['none']} | skills listed {init.get('skills')} agents {init.get('agents')}"
              f" | cost ${sum((row.get('cost') or 0) for row in data.values()):.2f}")
    labels = list(arms)
    for index, left in enumerate(labels):
        for right_label in labels[index + 1:]:
            shared = sorted(set(arms[left]) & set(arms[right_label]))
            for metric, test in (("right owner", lambda row: outcome(row) in ("skill", "department")),
                                 ("any company entry", lambda row: outcome(row) in ("skill", "department", "router", "other-company"))):
                gained = sum(1 for key in shared if not test(arms[left][key]) and test(arms[right_label][key]))
                lost = sum(1 for key in shared if test(arms[left][key]) and not test(arms[right_label][key]))
                print(f"  {left} -> {right_label} [{metric}] n={len(shared)} gained {gained}, lost {lost}, exact sign test p={sign_test(gained, lost):.3f}")
    return arms


ROUTING = ["routing-before-fix.jsonl", "routing-first-reply.jsonl", "routing-after-correction.jsonl"]
TRIGGERING = [("original", "triggering-original-descriptions.jsonl"), ("skills", "triggering-after-skill-rewrite.jsonl"),
              ("names", "triggering-names-only.jsonl"), ("agents", "triggering-after-agent-rewrite.jsonl")]


if __name__ == "__main__":
    for routing_file in sys.argv[1:] or ROUTING:
        routing(routing_file, verbose=False)
    triggering(TRIGGERING)
