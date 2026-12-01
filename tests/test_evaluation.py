"""The routing and triggering figures the documentation publishes reproduce from the stored results."""

import contextlib
import importlib.util
import io
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVALUATION = ROOT / "tests/evaluation"


def load(name):
    spec = importlib.util.spec_from_file_location(name, EVALUATION / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


analyze = load("analyze")


def quietly(call, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return call(*args, **kwargs)


class PublishedFigureTests(unittest.TestCase):
    def test_the_held_out_requests_are_what_their_generator_writes(self):
        result = subprocess.run([sys.executable, str(EVALUATION / "make_heldout.py"), "--check"], capture_output=True, text=True, timeout=60)
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_routing_before_the_office_owner_was_allowed(self):
        figures = quietly(analyze.routing, "routing-before-fix.jsonl", verbose=False)
        self.assertEqual((figures["decisions"], figures["accepted"]), (143, 123))

    def test_routing_first_replies(self):
        figures = quietly(analyze.routing, "routing-first-reply.jsonl", verbose=False)
        scored = figures["scored"]
        self.assertEqual((figures["decisions"], figures["accepted"]), (144, 141))
        self.assertEqual((scored["groups"]["english"]["skill"]["correct"], scored["groups"]["english"]["skill"]["scored"]), (62, 64))
        self.assertEqual((scored["groups"]["french"]["skill"]["correct"], scored["groups"]["french"]["skill"]["scored"]), (63, 64))
        self.assertEqual(figures["bothOwners"], 10)
        self.assertEqual((scored["unowned"]["correct"], scored["unowned"]["scored"]), (5, 6))

    def test_routing_after_one_correction_round(self):
        figures = quietly(analyze.routing, "routing-after-correction.jsonl", verbose=False)
        self.assertEqual((figures["decisions"], figures["accepted"]), (144, 144))
        self.assertEqual((figures["scored"]["skill"]["correct"], figures["scored"]["skill"]["scored"]), (148, 148))
        self.assertEqual(figures["scored"]["invalidDecisions"], 0)

    def test_triggering_by_version_of_the_descriptions(self):
        arms = quietly(analyze.triggering, analyze.TRIGGERING)
        reached = {label: sum(1 for row in rows.values() if analyze.outcome(row) in ("skill", "department")) for label, rows in arms.items()}
        self.assertEqual({label: len(rows) for label, rows in arms.items()}, {"original": 64, "skills": 64, "names": 53, "agents": 64})
        self.assertEqual(reached, {"original": 13, "skills": 18, "names": 7, "agents": 25})
        shared = sorted(set(arms["original"]) & set(arms["agents"]))
        gained = sum(1 for key in shared if analyze.outcome(arms["original"][key]) not in ("skill", "department") and analyze.outcome(arms["agents"][key]) in ("skill", "department"))
        lost = sum(1 for key in shared if analyze.outcome(arms["original"][key]) in ("skill", "department") and analyze.outcome(arms["agents"][key]) not in ("skill", "department"))
        self.assertEqual((gained, lost), (18, 6))
        self.assertAlmostEqual(analyze.sign_test(gained, lost), 0.023, places=3)

    def test_stored_results_carry_no_identity_path_or_model_identifier(self):
        forbidden = re.compile(r"claude-(?:haiku|sonnet|opus|fable|mythos)|@gmail|/tmp/|/home/|session_0|C:\\\\Users")
        for path in sorted((EVALUATION / "results").glob("*.jsonl")):
            with self.subTest(path=path.name):
                self.assertIsNone(forbidden.search(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
