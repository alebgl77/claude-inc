"""The compliance gate has to fail when the rule it enforces is broken.

`scripts/validate.py` is the repository's gatekeeper, and CI only ever runs it on a repository
that passes. Each case here copies the repository, breaks one rule and requires the gate to
exit 1 with the message that names it, so a rule that silently stops matching cannot go unseen.
"""

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ValidatorGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.copy = Path(cls.temp.name) / "company"
        shutil.copytree(ROOT, cls.copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules"))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def validate(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("GITHUB_ACTIONS", None)
        result = subprocess.run([sys.executable, "scripts/validate.py"], cwd=self.copy, env=env, capture_output=True, text=True, timeout=120)
        return result.returncode, result.stdout + result.stderr

    def mutate(self, name, change):
        path = self.copy / name
        original = path.read_bytes()
        self.addCleanup(path.write_bytes, original)
        changed = change(original.decode("utf-8"))
        self.assertNotEqual(changed, original.decode("utf-8"), name + ": the mutation changed nothing")
        path.write_bytes(changed.encode("utf-8"))

    def assertGateFails(self, message):
        code, output = self.validate()
        self.assertEqual(code, 1, output)
        self.assertIn(message, output)

    def test_the_repository_itself_passes(self):
        code, output = self.validate()
        self.assertEqual(code, 0, output)
        self.assertIn("The company is in order.", output)

    def test_plugin_identity_and_version(self):
        self.mutate(".claude-plugin/plugin.json", lambda text: text.replace('"orgware"', '"claude-extra"'))
        self.assertGateFails("must both name the plugin 'orgware'")

    def test_plugin_version_must_match(self):
        self.mutate(".claude-plugin/plugin.json", lambda text: text.replace("1.6.0-dev.0", "1.7.0"))
        self.assertGateFails("plugin.json version '1.7.0' != required 1.6.0-dev.0")

    def test_marketplace_must_keep_the_rename(self):
        self.mutate(".claude-plugin/marketplace.json", lambda text: re.sub(r'"renames":\s*\{[^}]*\}', '"renames": {}', text))
        self.assertGateFails("marketplace.json renames must map 'claude-inc' to 'orgware'")

    def test_skill_description_budget(self):
        self.mutate("skills/copywriting/SKILL.md", lambda text: re.sub(r"^description:.*$", "description: " + "x" * 150, text, count=1, flags=re.M))
        self.assertGateFails("copywriting: description is 150 chars (max 100)")

    def test_agent_description_budget(self):
        self.mutate("agents/marketing.md", lambda text: re.sub(r"^description:.*$", "description: Use for " + "y" * 200, text, count=1, flags=re.M))
        self.assertGateFails("agent marketing: description is 208 chars (max 180)")

    def test_skill_sections_are_required(self):
        self.mutate("skills/taste/SKILL.md", lambda text: text.replace("## Quality bar", "## Standards", 1))
        self.assertGateFails("taste: missing '## Quality bar' section")

    def test_employee_count(self):
        shutil.rmtree(self.copy / "skills/taste")
        self.addCleanup(shutil.copytree, ROOT / "skills/taste", self.copy / "skills/taste")
        self.assertGateFails("skills/ has 63 employees, expected 64")

    def test_a_negated_statement_in_a_workflow(self):
        self.mutate(".github/workflows/missions.yml", lambda text: text.replace("run: python scripts/validate.py", "run: |\n          ! grep -q x <<< y", 1))
        self.assertGateFails("a negated command never fails a `set -e` script")

    def test_an_unpinned_action(self):
        self.mutate(".github/workflows/missions.yml", lambda text: re.sub(r"actions/checkout@[0-9a-f]{40} # v\d+", "actions/checkout@v7", text, count=1))
        self.assertGateFails("must be pinned to a full commit SHA")

    def test_the_claude_code_version_stays_in_its_pin_file(self):
        self.mutate(".github/workflows/validate.yml", lambda text: re.sub(r"@anthropic-ai/claude-code@\$\(tr[^)]*\)", "@anthropic-ai/claude-code@2.1.330", text, count=1))
        self.assertGateFails("the Claude Code version belongs in .github/claude-code-version")

    def test_the_pin_file_is_required(self):
        (self.copy / ".github/claude-code-version").unlink()
        self.addCleanup(shutil.copy, ROOT / ".github/claude-code-version", self.copy / ".github/claude-code-version")
        self.assertGateFails(".github/claude-code-version: missing")

    def test_onboarding_safety_markers(self):
        self.mutate("onboarding/ONBOARDING.md", lambda text: text.replace("Stars alone never determine rank", "Stars decide"))
        self.assertGateFails("onboarding workflow missing safety or quality marker: 'Stars alone never determine rank'")

    def test_onboarding_ci_must_keep_its_adversarial_cases(self):
        self.mutate("tests/onboarding_safety.sh", lambda text: text.replace("symlink-parent", "link-parent"))
        self.assertGateFails("onboarding CI missing adversarial case: 'symlink-parent'")

    def test_public_files_carry_no_em_dash(self):
        self.mutate("README.md", lambda text: text + "\nA dash — here.\n")
        self.assertGateFails("README.md: contains forbidden U+2014")

    def test_the_cli_must_keep_lf_endings(self):
        self.mutate("bin/company", lambda text: text.replace("\n", "\r\n", 3))
        self.assertGateFails("bin/company: CRLF line endings would break execution")


if __name__ == "__main__":
    unittest.main()
