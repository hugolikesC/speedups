"""Offline checks. No installed wheel, execution clocks or child launches needed."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import try_first as app


class TryFirstTests(unittest.TestCase):
    def test_order_balance(self):
        for methods in [("direct", "map_once"), ("direct", "map_once", "map_bundled")]:
            rows = app.orders(methods, 17)
            self.assertEqual(rows, app.orders(methods, 17))
            self.assertEqual(len(set(rows)), 2 if len(methods) == 2 else 6)
            for col in zip(*rows):
                for method in methods:
                    self.assertEqual(col.count(method), len(rows) // len(methods))

    def test_builtin_shapes(self):
        for kind in ("text", "number"):
            for unique in (True, False):
                items, convert, direct = app.workload(kind, 512, 7, unique, "-")
                self.assertIs(type(items), tuple)
                self.assertEqual(len(items), 512)
                self.assertEqual(len(set(items)), 512 if unique else 32)
                self.assertIs(type(convert(items[0])), str if kind == "text" else int)
                self.assertIsNone(direct)

    def test_typed_comparison(self):
        a = "one two three"
        b = " ".join(["one", "two", "three"])
        self.assertEqual(app.checked_bytes((a, a)), app.checked_bytes((a, b)))
        for left, right in [((1,), (True,)), ((0.0,), (-0.0,)), (("x",), (b"x",)),
                            (((3, 4),), ((4, 3),))]:
            self.assertNotEqual(app.checked_bytes(left), app.checked_bytes(right))
        with self.assertRaises(app.Problem):
            app.checked_bytes(([],))

    def run_worker(self, source):
        with TemporaryDirectory() as temp:
            script = Path(temp) / "local job.py"
            script.write_text(source, encoding="utf8")
            argv = ["tool", "_worker", temp, "direct", "file", "2", "8", "0", str(script)]
            reply = io.TextIOWrapper(io.BytesIO())
            parent = io.TextIOWrapper(io.BytesIO(b"+"))
            with parent, reply, patch.object(sys, "path", list(sys.path)), \
                    patch.object(sys, "argv", argv), patch.object(sys, "stdin", parent), \
                    patch.object(sys, "stdout", reply), redirect_stderr(io.StringIO()), \
                    patch("time.perf_counter_ns", side_effect=(10, 16)):
                status = app.worker()
                return status, reply.buffer.getvalue()

    def test_custom_success(self):
        source = ("def make(n, seed): return (seed,)*n\n"
                  "def convert(x): return (x+1, 'secret app value')\n"
                  "def direct(items): return tuple(map(convert, items))\n")
        status, data = self.run_worker(source)
        self.assertEqual(status, 0)
        self.assertEqual(data[:1], b"!")
        self.assertNotIn(b"secret", data)
        elapsed, count, _, _, custom = json.loads(data[1:])
        self.assertEqual((elapsed, count, custom), (6, 1, True))

    def test_custom_failures(self):
        good = "def make(n,seed): return (0,)*n\ndef convert(x): return x\n"
        for code in ["", good + "direct = 5\n", good + "def direct(items): return (False,)*2\n",
                     good + "def direct(items): return (0,)\n",
                     good + "def direct(items): return [0,0]\n",
                     good + "def make(n,seed): return [0,0]\n",
                     good + "def convert(x): raise RuntimeError('sensitive detail')\n"]:
            status, data = self.run_worker(code)
            self.assertEqual(status, 1)
            self.assertIn(b"?Failed while", data)
            self.assertNotIn(b"sensitive", data)

    def test_paired_results_and_privacy(self):
        def sample(site, args, n, seed, method):
            cost = {"direct": 30, "map_once": 50}[method]
            return (dict(method=method, launch_ns=cost, import_to_result_ns=10),
                    (3, "private input", "secret answer", True))
        with TemporaryDirectory() as temp, patch.object(app, "installed", return_value="site"), \
                patch.object(app, "observe", side_effect=sample):
            out = Path(temp) / "report.json"
            argv = ["--file", __file__, "--rounds", "1", "--size", "6", "--json", str(out)]
            with redirect_stdout(io.StringIO()):
                app.main(argv)
            raw = out.read_text(encoding="utf8")
            for key in ("private input", "secret answer", __file__):
                self.assertNotIn(key, raw)
            data = json.loads(raw)
            self.assertEqual(len(data["blocks"]), 2)
            launch, inner = [s for s in data["summary"] if s["method"] == "map_once"]
            self.assertEqual((launch["losses"], launch["direct_over_method"]), (2, 0.6))
            self.assertEqual((inner["wins"], inner["ties"]), (0, 2))
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                app.main(argv)
            self.assertEqual(raw, out.read_text(encoding="utf8"))

    def test_inconsistent_job(self):
        def sample(site, args, n, seed, method):
            return {}, (1, method, "same", False)
        with patch.object(app, "installed", return_value="site"), \
                patch.object(app, "observe", side_effect=sample), self.assertRaises(app.Problem):
            app.main(["--size", "1", "--rounds", "1"])


if __name__ == "__main__":
    unittest.main()
