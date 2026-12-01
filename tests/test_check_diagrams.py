"""Regression test for scripts/check_diagrams.py label rules. Run: python3 tests/test_check_diagrams.py

The examples folder is the checker's known-good fixture; this covers rules the examples don't exercise.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "check_diagrams.py"


def check(markdown):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "doc.md").write_text(markdown)
        return subprocess.run([sys.executable, str(SCRIPT), tmp], capture_output=True, text=True).stdout


class LabelRulesTest(unittest.TestCase):
    def test_decision_node_may_end_in_question_mark(self):
        """F40: a flowchart decision {...?} is a question, not a sentence."""
        out = check('```mermaid\nflowchart TD\n  p["terraform plan"] --> v{"Plan clean?"}\n```\n')
        self.assertNotIn("reads like a sentence", out)

    def test_box_ending_in_question_mark_is_still_a_sentence(self):
        out = check('```mermaid\nflowchart TD\n  p["terraform plan"] --> v["Plan clean?"]\n```\n')
        self.assertIn('label "Plan clean?" reads like a sentence', out)

    def test_stadium_node_label_has_no_stray_bracket(self):
        """F48: ([...]) is one node shape, so its label doesn't start with '['."""
        out = check('```mermaid\nflowchart TD\n  s(["Check the result by hand now"]) --> p["terraform plan"]\n```\n')
        self.assertIn('label "Check the result by hand now" is over', out)
        self.assertNotIn('"[', out)


if __name__ == "__main__":
    unittest.main()
