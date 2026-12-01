"""CI guards: a "must not appear" check has to be able to fail, and what CI runs has to be pinned."""

import importlib.util
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_validator():
    spec = importlib.util.spec_from_file_location("company_validate_ci_guard", ROOT / "scripts/validate.py")
    module = importlib.util.module_from_spec(spec)
    previous, directory = sys.dont_write_bytecode, os.getcwd()
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
        os.chdir(directory)
    return module


validate = load_validator()
SHA = "11d5960a326750d5838078e36cf38b85af677262"


class WorkflowGuardTests(unittest.TestCase):
    def test_negated_statement_is_reported_with_its_line(self):
        text = "steps:\n  - run: |\n      grep -q a <<< a\n      ! grep -q SECRET <<< \"$out\"\n"
        problems = validate.workflow_problems("w.yml", text)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("w.yml:4: a negated command never fails a `set -e` script"))

    def test_effective_forms_are_not_reported(self):
        text = "\n".join(["if ! grep -q a <<< a; then echo no; fi", "[ ! -e file ]", "# ! grep -q a <<< a",
                          "refuse grep -q a <<< a", 'if grep -q a <<< a; then exit 1; fi', "while ! ready; do sleep 1; done",
                          '! grep -q a <<< a || fail "found a"', "! grep -q a <<< a \\"])
        self.assertEqual(validate.workflow_problems("w.sh", text), [])

    def test_third_party_actions_need_a_full_sha(self):
        for line in ("      - uses: actions/checkout@v4", "        uses: actions/setup-node@main", "      - uses: actions/checkout@" + SHA[:39],
                     "      - uses: owner/repo/sub@" + SHA.upper()):
            with self.subTest(line=line):
                self.assertEqual(len(validate.workflow_problems("w.yml", line)), 1)
        for line in ("      - uses: actions/checkout@" + SHA + " # v4", "        uses: owner/repo/sub-action@" + SHA,
                     "      - uses: ./.github/actions/local", "      - name: uses: appears in text"):
            with self.subTest(line=line):
                self.assertEqual(validate.workflow_problems("w.yml", line), [])

    def test_claude_code_version_lives_in_the_pin_file(self):
        self.assertEqual(len(validate.workflow_problems("w.yml", "npm install -g @anthropic-ai/claude-code@2.1.322")), 1)
        self.assertEqual(validate.workflow_problems("w.yml", 'npm install -g "@anthropic-ai/claude-code@$pin"'), [])

    def test_the_repository_passes_its_own_guards(self):
        paths = sorted((ROOT / ".github/workflows").glob("*.yml")) + sorted((ROOT / "tests").glob("*.sh")) + sorted((ROOT / "scripts").glob("*.sh"))
        self.assertGreaterEqual(len(paths), 5)
        for path in paths:
            with self.subTest(path=path.name):
                self.assertEqual(validate.workflow_problems(path.name, path.read_text(encoding="utf-8")), [])
        pin = (ROOT / ".github/claude-code-version").read_text(encoding="utf-8")
        self.assertRegex(pin, r"\A\d+\.\d+\.\d+\n\Z")


if __name__ == "__main__":
    unittest.main()
