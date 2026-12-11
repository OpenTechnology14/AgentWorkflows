"""Human Tasks: labels are validated, the order is priority then difficulty, and Start-here is the first quick urgent row."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import human_tasks as ht  # noqa: E402

HEAD = "| ID | Priority | Difficulty | Needs | Task | Canonical parent | Done |\n|---|---|---|---|---|---|---|\n"


def table(*rows):
    return HEAD + "\n".join(rows) + "\n"


class HumanTasks(unittest.TestCase):
    def test_template_is_valid(self):
        rows = ht.parse((ROOT / "templates/HUMAN_TASKS.md").read_text())
        self.assertEqual(ht.problems(rows), [])

    def test_sorted_by_priority_then_difficulty_and_start_here(self):
        rows = ht.parse(table("| A | P1 | easy | review | a | X | |", "| B | P0 | hard | editor | b | X | |", "| C | P0 | trivial | machine | c | X | |"))
        out = ht.render(rows).splitlines()
        self.assertTrue(out[1].startswith("Start here: C"))
        self.assertEqual([l.split()[1] for l in out[2:5]], ["C", "B", "A"])

    def test_missing_labels_and_parent_are_reported_and_sorted_last(self):
        rows = ht.parse(table("| A | P9 | easy | review | a | X | |", "| B | P2 | easy | review | b | | |", "| C | P3 | easy | review | c | X | |"))
        text = " ".join(ht.problems(rows))
        self.assertIn("A: priority", text)
        self.assertIn("B: no canonical parent", text)
        self.assertIn("[unlabeled]", ht.render(rows))

    def test_duplicate_id_and_done_needs_no_start(self):
        rows = ht.parse(table("| A | P0 | easy | review | a | X | e |", "| A | P0 | easy | review | a | X | |"))
        self.assertIn("duplicate", " ".join(ht.problems(rows)))
        self.assertIn("1 of 2 done", ht.render(rows))

    def test_no_table(self):
        self.assertTrue(ht.problems(ht.parse("nothing here")))


if __name__ == "__main__":
    unittest.main()
