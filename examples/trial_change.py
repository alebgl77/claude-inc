"""Replay a synthetic release change using the real project CLI. Python 3.9+."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile


HELPER = Path(__file__).resolve().parents[1] / "skills/chief-of-staff/scripts/project.py"


def replay(folder):
    def run(*args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(HELPER), *args],
            cwd=folder, capture_output=True, timeout=30,
        )
        if result.returncode != expected:
            details = (result.stderr or result.stdout).decode("utf-8", "replace")
            raise RuntimeError(f"{args} returned {result.returncode}, expected {expected}\n{details}")
        return result.stdout

    def deliver(task, team, text, dependency=None):
        path = folder / (task + ".md")
        deps = ["--depends-on", dependency] if dependency else []
        run("task", "add", "--id", task, "--department", team,
            "--title", f"Prepare {task}", "--acceptance", text, *deps)
        run("task", "start", task)
        path.write_text(text, encoding="utf-8")
        run("task", "submit", task, "--artifact", path.name, "--summary", "Synthetic example")
        if path.read_text(encoding="utf-8") != text:
            raise RuntimeError(f"Unexpected content in {path.name}")
        run("task", "review", task, "--decision", "accept", "--reviewer", "ceo",
            "--note", "Simulated review. File matches the example text.")
        return path

    run("init", "--name", "Trial launch", "--brief", "Prepare a free trial for a scheduling app.")
    trial = deliver("trial", "developers", "Free trial length is 14 days.")
    deliver("offer", "marketing", "Start your 14-day trial.", "trial")
    deliver("banner", "designers", "Use the approved offer on the homepage.", "offer")
    deliver("quote", "sales", "Your first 14 days are free.", "trial")
    deliver("login", "developers", "Sign in with your email.")

    print("Five sample files accepted. The review decisions are simulated.")
    run("impact", "--check")
    print("1. Baseline passed. All files match their accepted versions.")

    original = trial.read_bytes()
    trial.write_text("Free trial length is 7 days.", encoding="utf-8")
    print("2. Trial changed from 14 to 7 days. What needs another review?")
    report = json.loads(run("impact", "--check", "--format", "json", expected=2))
    for task in report["tasks"]:
        print(f"   {task['id']}.md  {task['evidence']}")
    print("   Confirm the new trial, then review the offer and quote.")
    print("   Revisit the banner if the offer changes. The login instructions can stand.")

    trial.write_bytes(original)
    run("impact", "--check")
    print("3. Original trial restored. The check passes again.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="claude-inc-trial-") as directory:
        replay(Path(directory).resolve())
