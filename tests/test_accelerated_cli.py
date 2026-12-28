"""Try the installed-package entry point with the local interpreter."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from speedups.accelerator import Accelerator


class CommandTests(unittest.TestCase):
    def call(self, *args):
        root = Path(__file__).resolve().parents[1]
        # A release verification directory may hold only the tests. In that
        # case resolve the wheel in the interpreter's isolated environment.
        mode = "-S" if (root / "speedups" / "__main__.py").is_file() else "-I"
        return subprocess.check_output([sys.executable, "-B", mode, "-m", "speedups", *args],
                                       text=True, cwd=root)

    def check_demo(self, result, expected):
        self.assertEqual(result["integer_backend"], expected)
        self.assertEqual(result["orders"], "ABCA")
        self.assertEqual([f["positions"] for f in result["frames"]], [[0, 3], [2, 0], [2, 0]])
        self.assertEqual([f["evaluations"] for f in result["frames"]], [3, 1, 0])

    def test_demo(self):
        self.check_demo(json.loads(self.call("demo")), "python")

    def test_first(self):
        row = json.loads(self.call("first"))
        self.assertEqual(row["positions"], [1, 5, 9])
        self.assertEqual(row["labels"], ["café"] * 3)
        self.assertEqual(row["training_jobs"], 0)
        self.assertTrue(row["checked"])
        self.assertEqual(row["items"], 16384)
        self.assertEqual(row["backend"], "python")
        self.assertEqual(row["total_ns"],
                         row["setup_ns"] + row["map_ns"] + row["lookup_and_rank_ns"])
        for name in ("setup_ns", "map_ns", "lookup_and_rank_ns"):
            self.assertGreaterEqual(row[name], 0)

    def check_plan(self, result):
        self.assertEqual(result["methods"], ["reference", "configured", "integers", "table"])
        self.assertGreater(result["profile_bytes"], 0)
        self.assertGreaterEqual(result["calibration_ns"], 0)
        rows = result["reports"]
        self.assertEqual([(r["group"], r["frames"], r["items"]) for r in rows],
                         [("short", 1, 12), ("long", 10, 384)])
        self.assertEqual([r["last"] for r in rows],
                         [{"first": 0, "second": 10}, {"first": 15, "second": 47}])
        for row in rows:
            self.assertIn(row["choice"], result["methods"])

    def test_plan(self):
        self.check_plan(json.loads(self.call("plan")))

    def test_compare(self):
        data = json.loads(self.call("compare", "--json"))
        self.assertGreaterEqual(data["calibration_ns"], 0)
        self.assertEqual([r["bytes"] for r in data["jobs"]], [11, 16387])
        for row in data["jobs"]:
            self.assertIn(row["choice"], ["reference", "table"])
            self.assertGreaterEqual(row["reference_ns"], 0)
            self.assertGreaterEqual(row["selected_ns"], 0)
            if row["selected_ns"]:
                self.assertEqual(row["ratio"], row["reference_ns"] / row["selected_ns"])
            else:
                self.assertIsNone(row["ratio"])
        self.assertIn("Calibration took", self.call("compare"))

    @unittest.skipUnless(os.environ.get("SPEEDUPS_BUILD_CLI") == "1", "optional local C builds")
    def test_native_and_build(self):
        self.check_demo(json.loads(self.call("demo", "--native")), "native")
        self.check_plan(json.loads(self.call("plan", "--native")))
        with TemporaryDirectory() as directory:
            paths = json.loads(self.call("build", directory))
            for path in paths.values():
                self.assertTrue(Path(path).is_file())
                self.assertTrue(Path(path).is_relative_to(Path(directory).resolve()))
            engine = Accelerator.from_native(**paths, verify=True)
            op = engine.integers(abs, abs)
            self.assertEqual(op.backend, "native")
            self.assertEqual(op((-3, 4, -3)), (3, 4, 3))


if __name__ == "__main__":
    unittest.main()
