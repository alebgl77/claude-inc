#!/usr/bin/env python3
"""Measure routing decisions and first-turn skill triggering by running `claude -p` on labelled requests.

    python3 tests/evaluation/run.py route   --arm DIR --labels tests/routing-heldout.jsonl --groups english,french,composite,unowned --out routing.jsonl
    python3 tests/evaluation/run.py trigger --arm DIR --labels tests/routing-heldout.jsonl --groups english --out triggering.jsonl

`--arm` is a checkout of the plugin version under test (for example `git worktree add ../arm <commit>`).
Every nested run uses a clean environment (no plugin sync, no inherited effort, no remote-session variables),
an empty working directory and an empty configuration directory unless `--config-dir` names one. A fresh
configuration has no login: export ANTHROPIC_API_KEY, or point `--config-dir` at a configuration that is
signed in (it then also loads that configuration's own settings). Linux or macOS only. Each run is a model
call that your account is billed for. Runs are resumable (a row already written is skipped) and stop when the
rate-limit events report 85% of the 5-hour or 90% of the 7-day window.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WORK = None    # an empty working directory, created by main()
CONFIG = None  # the Claude Code configuration directory every nested run uses
KEEP = ("HOME", "PATH", "HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy", "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE", "ANTHROPIC_BASE_URL",
        "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")
STOP = threading.Event()
LOCK = threading.Lock()
QUOTA = {"five_hour": None, "seven_day": None, "status": None}
LIMITS = {"five_hour": 0.85, "seven_day": 0.90}


def clean_env(extra=None):
    env = {key: os.environ[key] for key in KEEP if key in os.environ}
    env.update(TERM="dumb", DISABLE_AUTOUPDATER="1", CLAUDE_CONFIG_DIR=str(CONFIG), PYTHONDONTWRITEBYTECODE="1")
    env.update(extra or {})
    return env


def note_quota(event):
    info = event.get("rate_limit_info") or {}
    windows = info.get("unifiedWindows") or {}
    with LOCK:
        QUOTA["status"] = info.get("status")
        for name in ("five_hour", "seven_day"):
            value = (windows.get(name) or {}).get("utilization")
            if value is not None:
                QUOTA[name] = value
        if info.get("status") not in (None, "allowed", "allowed_warning") or any(
                QUOTA[name] is not None and QUOTA[name] >= LIMITS[name] for name in LIMITS):
            STOP.set()


def claude(arguments, prompt, env, on_event, timeout=240):
    """Run one print-mode session, feed each stream event to on_event; on_event returns a delay (seconds) to end the run early."""
    process = subprocess.Popen(["claude", "-p", *arguments, "--strict-mcp-config", "--no-session-persistence", "--output-format", "stream-json", "--verbose"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                               cwd=str(WORK), env=env, start_new_session=True)

    def kill():
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    watchdog = threading.Timer(timeout, kill)
    watchdog.start()
    early = None
    try:
        process.stdin.write(prompt)
        process.stdin.close()
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") == "rate_limit_event":
                note_quota(event)
            delay = on_event(event)
            if delay is not None and early is None:
                early = threading.Timer(delay, kill)
                early.start()
    finally:
        watchdog.cancel()
        kill()
        process.wait()
    return early is not None


def extract_decision(text):
    candidates = [text.strip()]
    candidates += [match.group(1) for match in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)]
    if "{" in text and "}" in text:
        candidates.append(text[text.index("{"):text.rindex("}") + 1])
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return None


def route_item(item, arm, model, effort):
    started = time.time()
    composed = subprocess.run([str(arm / "bin/company"), "route", item["request"], "--print"], capture_output=True, text=True, encoding="utf-8",
                              cwd=str(WORK), env=clean_env())
    if composed.returncode:
        return {"ok": False, "error": "compose: " + composed.stderr[:300]}
    if item.get("previous"):  # one correction round, as the desk's charter prescribes after a rejected check
        composed = subprocess.CompletedProcess(composed.args, 0, composed.stdout + "\nYour previous reply was:\n" + item["previous"] + "\n\n`company route check` rejected it:\n"
                                               + "\n".join("- " + problem for problem in item["rejected"]) + "\n\nReply with the corrected decision JSON only.\n", "")
    final = {}

    def on_event(event):
        if event.get("type") == "result":
            final.update(event)
        return None

    arguments = ["--model", model, "--tools", ""] + (["--effort", effort] if effort else [])
    claude(arguments, composed.stdout, clean_env(), on_event)
    if not final or final.get("is_error"):
        return {"ok": False, "error": str(final.get("result") or final.get("subtype") or "no result")[:300]}
    text = final.get("result") or ""
    decision = extract_decision(text)
    problems = ["no JSON object in the reply"]
    if decision is not None:
        checked = subprocess.run([sys.executable, str(arm / "skills/chief-of-staff/scripts/route.py"), "check"], input=json.dumps(decision), capture_output=True,
                                 text=True, encoding="utf-8", cwd=str(WORK), env=clean_env())
        problems = [line[2:] for line in checked.stderr.splitlines() if line.startswith("- ")] if checked.returncode else []
        if checked.returncode and not problems:
            problems = [checked.stderr.strip()[:300]]
    usage = final.get("usage") or {}
    return {"ok": True, "decision": decision, "raw": None if decision is not None else text[:2000], "problems": problems,
            "replyIsJsonOnly": decision is not None and text.strip().startswith("{") and text.strip().endswith("}"),
            "cost": final.get("total_cost_usd"), "outputTokens": usage.get("output_tokens"), "thinkingTokens": (usage.get("output_tokens_details") or {}).get("thinking_tokens"),
            "promptTokens": sum(usage.get(key) or 0 for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "models": sorted(final.get("modelUsage") or {}), "seconds": round(time.time() - started, 1)}


def trigger_item(item, arm, model, effort, budget, turns, tools):
    started = time.time()
    seen = {"messages": [], "calls": [], "text": [], "init": None, "result": None}

    def on_event(event):
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            seen["init"] = {"skills": len(event.get("skills") or []), "agents": len(event.get("agents") or []), "model": event.get("model"),
                            "plugins": [plugin.get("name") for plugin in event.get("plugins") or []], "tools": event.get("tools")}
        elif kind == "assistant":
            message = event.get("message") or {}
            if message.get("id") not in seen["messages"]:
                seen["messages"].append(message.get("id"))
                if len(seen["messages"]) > turns:
                    return 0.0
            turn = len(seen["messages"])
            for block in message.get("content") or []:
                if block.get("type") == "text" and block.get("text", "").strip():
                    seen["text"].append([turn, block["text"].strip()[:240]])
                elif block.get("type") == "tool_use":
                    data = block.get("input") or {}
                    target = data.get("skill") if block["name"] == "Skill" else data.get("subagent_type") if block["name"] in ("Task", "Agent") else None
                    seen["calls"].append([turn, block["name"], target])
                    if block["name"] in ("Skill", "Task", "Agent"):
                        return 1.0  # short grace for parallel calls in the same message, then stop before the work itself runs
        elif kind == "result":
            seen["result"] = {"subtype": event.get("subtype"), "cost": event.get("total_cost_usd"), "error": event.get("is_error"),
                              "text": str(event.get("result") or "")[:200]}
        return None

    arguments = ["--model", model, "--plugin-dir", str(arm), "--tools", tools, "--max-turns", str(turns + 1)] + (["--effort", effort] if effort else [])
    stopped = claude(arguments, item["request"], clean_env({"SLASH_COMMAND_TOOL_CHAR_BUDGET": str(budget)} if budget else None), on_event, timeout=200)
    result = seen["result"] or {}
    if not stopped and (not seen["result"] or (result.get("error") and result.get("subtype") not in ("error_max_turns",))):
        return {"ok": False, "error": str(result.get("text") or result.get("subtype") or "no result")[:300], "calls": seen["calls"]}
    return {"ok": True, "calls": seen["calls"], "turns": len(seen["messages"]), "text": seen["text"][:3], "init": seen["init"],
            "cost": result.get("cost"), "stoppedEarly": stopped, "seconds": round(time.time() - started, 1)}


def load_items(labels, groups):
    items = {}
    for line in Path(labels).read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["group"] not in groups:
            continue
        item = items.setdefault(row["request"], {"request": row["request"], "group": row["group"], "expected": []})
        if row["skill"] or row["department"]:
            item["expected"].append({"skill": row["skill"], "department": row["department"]})
    result = []
    for index, item in enumerate(items.values()):
        item["id"] = item["group"] + "-" + (item["expected"][0]["skill"] if item["group"] in ("english", "french") else "%02d" % index)
        result.append(item)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["route", "trigger"])
    parser.add_argument("--arm", required=True)
    parser.add_argument("--labels", required=True)
    parser.add_argument("--groups", default="english")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--effort", default="")
    parser.add_argument("--budget", type=int, default=0)
    parser.add_argument("--turns", type=int, default=2)
    parser.add_argument("--tools", default="Skill,Task")
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--correct", default="", help="a routing results file: re-ask only its rejected decisions, once, with the check's problems")
    parser.add_argument("--config-dir", default="", help="Claude Code configuration directory (default: a new empty one)")
    args = parser.parse_args()
    global WORK, CONFIG
    WORK = Path(tempfile.mkdtemp(prefix="evaluation-work."))
    CONFIG = Path(args.config_dir).resolve() if args.config_dir else Path(tempfile.mkdtemp(prefix="evaluation-config."))
    arm = Path(args.arm).resolve()
    out = Path(args.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("ok"):
                done.add(row["id"])
    items = [item for item in load_items(args.labels, args.groups.split(",")) if item["id"] not in done]
    if args.correct:
        rejected = {row["id"]: row for row in map(json.loads, Path(args.correct).read_text(encoding="utf-8").splitlines()) if row.get("ok") and row["problems"]}
        items = [dict(item, previous=json.dumps(rejected[item["id"]]["decision"], ensure_ascii=False, indent=2) if rejected[item["id"]]["decision"] is not None
                      else rejected[item["id"]]["raw"], rejected=rejected[item["id"]]["problems"]) for item in items if item["id"] in rejected]
    if args.limit:
        items = items[:args.limit]
    print(f"{args.mode} arm={arm.name} model={args.model} pending={len(items)} already={len(done)}", flush=True)

    def work(item):
        if STOP.is_set():
            return
        try:
            row = route_item(item, arm, args.model, args.effort) if args.mode == "route" else trigger_item(item, arm, args.model, args.effort, args.budget, args.turns, args.tools)
        except Exception as exc:  # a failed run is recorded and the next one continues
            row = {"ok": False, "error": repr(exc)[:300]}
        if not row.get("ok") and re.search(r"limit|rate|overloaded|quota", str(row.get("error")), re.I):
            STOP.set()
        row = {"id": item["id"], "group": item["group"], "request": item["request"], "expected": item["expected"], **row}
        with LOCK:
            with out.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(("ok  " if row.get("ok") else "FAIL") + " " + item["id"] + " " + str(row.get("seconds", "")) + "s " + str(row.get("error", ""))[:120]
                  + f" | quota 5h={QUOTA['five_hour']} 7d={QUOTA['seven_day']}", flush=True)

    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(work, items))
    finally:
        shutil.rmtree(WORK, ignore_errors=True)
        if not args.config_dir:
            shutil.rmtree(CONFIG, ignore_errors=True)
    print("stopped early on quota or errors" if STOP.is_set() else "complete", "| quota", QUOTA, flush=True)


if __name__ == "__main__":
    main()
