"""seed_sweep.py --check must accept the committed sweep and reject edited copies. No SUMO needed."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "sumo"))
from seed_sweep import OUTPUT, check, verdict  # noqa: E402


class SeedSweepTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.sweep = self.tmp / "sweep"
        shutil.copytree(OUTPUT, self.sweep)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, name, old, new):
        path = self.sweep / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

    def assertRejected(self, words):
        problems = check(self.sweep)
        self.assertTrue(any(words in p for p in problems), problems)

    def test_the_committed_sweep_passes(self):
        self.assertEqual(check(self.sweep), [])

    def test_a_changed_seed_42_measurement_fails(self):
        self.edit("seed_sweep.csv", "42,peak,vsl_up,184815.0", "42,peak,vsl_up,184815.1")
        self.assertRejected("seed 42 peak_vsl_up")

    def test_a_changed_measurement_of_another_seed_fails(self):
        rows = (self.sweep / "seed_sweep.csv").read_text(encoding="utf-8").splitlines()
        line = next(r for r in rows if r.startswith("3,offpeak,vsl_up,"))
        fields = line.split(",")
        fields[3] = str(float(fields[3]) + 1000)
        self.edit("seed_sweep.csv", line, ",".join(fields))
        self.assertRejected("do not follow from its measured columns")

    def test_a_missing_run_fails(self):
        rows = (self.sweep / "seed_sweep.csv").read_text(encoding="utf-8").splitlines(keepends=True)
        (self.sweep / "seed_sweep.csv").write_text("".join(rows[:-1]), encoding="utf-8", newline="\n")
        self.assertRejected("exactly one row")

    def test_an_edited_verdict_in_the_summary_fails(self):
        self.edit("summary.md", "`rm` | higher in all 6", "`rm` | lower in all 6")
        self.assertRejected("summary.md does not follow")

    def test_changed_control_code_makes_the_sweep_stale(self):
        self.edit("sweep_manifest.json", '"scripts/sumo/control.py": "', '"scripts/sumo/control.py": "0')
        self.assertRejected("run it again")

    def test_verdict_needs_every_seed(self):
        self.assertEqual(verdict([-1.0, -2.0]), "lower in all 2")
        self.assertEqual(verdict([1.0, 2.0]), "higher in all 2")
        self.assertEqual(verdict([-1.0, 2.0]), "mixed: lower in 1, higher in 1")


if __name__ == "__main__":
    unittest.main()
