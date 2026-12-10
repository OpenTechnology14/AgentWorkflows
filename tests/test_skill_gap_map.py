"""Skill gap map: shape rules, evidence against a repo, area coverage, and a read-only scan."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import skill_gap_map as sg  # noqa: E402


def skill(**kw):
    base = {"id": "s", "source": "project", "status": "covered", "appliesTo": ["src/**"], "why": "w", "evidence": ["docs/a.md"]}
    base.update(kw)
    return base


class GapMap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "docs").mkdir()
        (self.repo / "docs/a.md").write_text("x")
        (self.repo / "src").mkdir()
        (self.repo / ".claude/skills/local").mkdir(parents=True)
        (self.repo / ".claude/skills/local/SKILL.md").write_text("x")
        (self.repo / "package.json").write_text("{}")

    def tearDown(self):
        self.tmp.cleanup()

    def test_template_shape_is_valid(self):
        self.assertEqual(sg.shape(json.loads((ROOT / "templates/skill-gap-map.json").read_text())), [])

    def test_shape_rules(self):
        m = {"schema": 1, "skills": [
            skill(id="a", status="deferred"), skill(id="b", source="candidate"),
            skill(id="c", status="covered", source="plugin"), skill(id="d", why="", evidence=[])]}
        text = " ".join(sg.shape(m))
        for expected in ("a: a deferred skill", "b: a candidate records licence", "c: covered/partial needs coveredBy", "d: why is required", "d: evidence is required"):
            self.assertIn(expected, text)

    def test_evidence_must_exist_and_stay_inside_repo(self):
        m = {"schema": 1, "skills": [skill(evidence=["docs/missing.md"]), skill(id="t", evidence=["../outside.md"])]}
        text = " ".join(sg.against_repo(m, self.repo))
        self.assertIn("evidence not found: docs/missing.md", text)
        self.assertIn("escapes the repo", text)

    def test_unclaimed_area_is_reported_unless_ignored(self):
        m = {"schema": 1, "skills": [skill(appliesTo=["src/**"])]}
        self.assertIn("area 'docs' is claimed by no skill", " ".join(sg.against_repo(m, self.repo)))
        m["ignoreAreas"] = {"docs": "prose only"}
        self.assertEqual(sg.against_repo(m, self.repo), [])

    def test_scan_reads_only(self):
        before = sorted(p.name for p in self.repo.rglob("*"))
        found = sg.scan(self.repo)
        self.assertEqual(found["found"]["repoSkills"], ["local"])
        self.assertIn("package.json", found["found"]["markers"])
        self.assertEqual(before, sorted(p.name for p in self.repo.rglob("*")))

    def test_render_orders_gaps_first(self):
        m = {"schema": 1, "project": "P", "skills": [skill(id="z"), skill(id="a", status="gap")]}
        self.assertLess(sg.render(m).index("| a |"), sg.render(m).index("| z |"))


if __name__ == "__main__":
    unittest.main()
