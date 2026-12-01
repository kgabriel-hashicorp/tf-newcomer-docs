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
        p = subprocess.run([sys.executable, str(SCRIPT), tmp], capture_output=True, text=True)
        # A crash must not look like a clean result: the summary line is always printed.
        assert "check_diagrams:" in p.stdout and p.returncode in (0, 1), p.stdout + p.stderr
        return p.stdout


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

    def test_decision_block_is_found(self):
        """Guards the test above: the block is parsed, so a long decision label still warns."""
        out = check('```mermaid\nflowchart TD\n  p["terraform plan"] --> v{"Is the plan clean and ready now?"}\n```\n')
        self.assertIn("is over 3 words", out)

    def test_indented_fence_is_checked(self):
        """A Mermaid block nested in a list item is indented; it must still be checked."""
        out = check('1. Step\n\n   ```mermaid\n   sequenceDiagram\n     A->>B: this is a long sentence that should warn.\n   ```\n')
        self.assertIn("reads like a sentence", out)
        self.assertIn("without autonumber", out)

    def test_sequence_participants_with_hyphens_and_undeclared(self):
        src = "sequenceDiagram\n  autonumber 1\n" + "".join(f"  tfc-agent->>svc-{i}: Call\n" for i in range(6))
        out = check(f"```mermaid\n{src}```\n")
        self.assertIn("7 participants (budget 5)", out)
        self.assertNotIn("without autonumber", out)

    def test_bad_cells_are_errors_not_crashes(self):
        cell = '<mxCell value="x" style="rounded=1;" vertex="1" parent="1"><mxGeometry x="0" y="0" width="160" height="60" as="geometry"/></mxCell>'
        xml = ('<mxfile><diagram id="d" name="d"><mxGraphModel background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
               + cell + cell + '</root></mxGraphModel></diagram></mxfile>')
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f.drawio").write_text(xml)
            p = subprocess.run([sys.executable, str(SCRIPT), tmp], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("2 cell(s) have no id", p.stdout)
        self.assertNotIn("Traceback", p.stderr)

    def run_drawio(self, xml):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f.drawio").write_text(xml)
            return subprocess.run([sys.executable, str(SCRIPT), tmp], capture_output=True, text=True, timeout=30)

    def test_decompression_bomb_is_refused(self):
        """200 MB of zeros compresses to about 200 KB; the checker must stop at its limit, not inflate it."""
        import base64, zlib
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        data = c.compress(b"0" * (200 * 1024 * 1024)) + c.flush()
        p = self.run_drawio('<mxfile><diagram id="d" name="d">' + base64.b64encode(data).decode() + "</diagram></mxfile>")
        self.assertIn("inflates to more than 20 MB", p.stdout)
        self.assertEqual(p.returncode, 1)

    def test_entity_declarations_are_refused(self):
        p = self.run_drawio('<?xml version="1.0"?><!DOCTYPE m [<!ENTITY x SYSTEM "file:///etc/hosts">]>'
                            '<mxfile><diagram id="d" name="&x;"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>')
        self.assertIn("entity declarations are not allowed", p.stdout)
        self.assertEqual(p.returncode, 1)

    def test_examples_are_clean(self):
        """The examples folder is the checker's known-good fixture."""
        p = subprocess.run([sys.executable, str(SCRIPT), str(HERE.parent / "examples"), str(HERE.parent / "diagrams")],
                           capture_output=True, text=True)
        self.assertIn("0 error(s), 0 warning(s)", p.stdout, p.stdout)


if __name__ == "__main__":
    unittest.main()
