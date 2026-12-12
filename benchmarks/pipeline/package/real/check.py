"""Independent reconstruction, shape, order and input checks. No timings."""

from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys
import unittest


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


PROJECTS = ("requests", "flask", "pytest", "speedups")
COLUMNS = ("project", "revision", "paths", "checks", "payload_bytes",
           "trees_read", "tree_bytes", "trees_held", "structure_ns", "lines_ns")
EXPECTED = "7f8ee5d16164f2a12a7c0cb6b5788be479840478404d79662fc619fa07ef21fa"


def digest(value, *, sort=False):
    raw = json.dumps(value, sort_keys=sort, separators=(",", ":"), ensure_ascii=True)
    return sha256(raw.encode("ascii")).hexdigest()


def valid(value):
    return (value is None or type(value) is str
            or (type(value) is int and -10**18 <= value <= 10**18))


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = HERE.parents[3] / "labs" / "history" / "live"
        cls.counts = json.loads((folder / "counts.json").read_bytes())
        cls.results = json.loads((folder / "results.json").read_bytes())
        cls.cases = workload.cases()

    def test_sources(self):
        data = self.results
        self.assertEqual(tuple(data["projects"]), PROJECTS)
        self.assertEqual(set(data["runs"]), set(PROJECTS))
        self.assertEqual(set(self.counts), set(PROJECTS))
        self.assertEqual(data["sha256"],
                         digest({k: v for k, v in data.items() if k != "sha256"}, sort=True))
        for name in PROJECTS:
            run = data["runs"][name]
            self.assertEqual(len(run["revisions"]), 16)
            self.assertEqual(len(set(run["revisions"])), 16)
            self.assertEqual(len(self.counts[name]), 16)
            for revision, work in zip(run["revisions"], self.counts[name], strict=True):
                self.assertTrue(re.fullmatch("[0-9a-f]{40}", revision))
                self.assertEqual(set(work), set(COLUMNS[2:8]))
                self.assertTrue(all(type(x) is int and x >= 0 for x in work.values()))
            for job in ("structure", "lines"):
                source = run["jobs"][job]
                self.assertEqual(len(source["snapshots"]), 16)
                self.assertEqual(len(source["rounds"]), 9)
                for trial in source["rounds"]:
                    row = trial["observations"]["tree"]
                    self.assertEqual(row["all"], source["all"])
                    self.assertEqual(row["snapshots_sha256"], digest(source["snapshots"]))
                    intervals = row["intervals_ns"]
                    self.assertEqual(len(intervals), 17)
                    self.assertTrue(all(type(x) is int and x > 0 for x in intervals))
                    self.assertEqual(sum(intervals), row["total_ns"])

    def test_contract_and_order(self):
        names = [f"{p}_{kind}" for p in PROJECTS for kind in ("history", "current")]
        self.assertEqual(list(self.cases), names)
        self.assertEqual(digest(self.cases), EXPECTED)
        self.assertEqual(digest(workload.cases()), EXPECTED)
        for pair in self.cases.values():
            self.assertIs(type(pair), tuple)
            labels, rows = pair
            self.assertIs(type(labels), tuple)
            self.assertEqual(len(labels), len(set(labels)))
            self.assertTrue(all(type(label) is str and label for label in labels))
            self.assertIs(type(rows), list)
            self.assertEqual(len(rows), 16)
            for row in rows:
                self.assertIs(type(row), tuple)
                self.assertEqual(len(row), len(labels))
                self.assertTrue(all(map(valid, row)))

    def test_every_cell(self):
        for name in PROJECTS:
            run = self.results["runs"][name]
            labels, current = self.cases[name + "_current"]
            self.assertEqual(labels, COLUMNS)
            wide_labels, history = self.cases[name + "_history"]
            dashboard = {"project": name}
            for i in range(1, 17):
                for key in COLUMNS[1:]:
                    dashboard[f"r{i:02d}_{key}"] = None
            self.assertEqual(wide_labels, tuple(dashboard))

            for i, revision in enumerate(run["revisions"]):
                values = {"project": name, "revision": revision, **self.counts[name][i]}
                for job in ("structure", "lines"):
                    sample = [Fraction(r["observations"]["tree"]["intervals_ns"][i])
                              for r in run["jobs"][job]["rounds"][-8:]]
                    values[f"{job}_ns"] = int(median(sample))
                self.assertEqual(current[i], tuple(values[key] for key in COLUMNS))
                for key in COLUMNS[1:]:
                    dashboard[f"r{i+1:02d}_{key}"] = values[key]
                self.assertEqual(history[i], tuple(dashboard.values()))

    def test_neighbor_changes(self):
        for name, changed in zip(PROJECTS, (77, 90, 101, 120), strict=True):
            for view in ("history", "current"):
                _, rows = self.cases[f"{name}_{view}"]
                changes = [sum(x != y for x, y in zip(a, b, strict=True))
                           for a, b in zip(rows, rows[1:])]
                if view == "history":
                    self.assertEqual(changes, [9] * 15)
                else:
                    self.assertEqual(sum(changes), changed)


if __name__ == "__main__":
    unittest.main()
