"""Synthetic TSV, wheel metadata, worker receipts and artificial clocks only."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from importlib.machinery import EXTENSION_SUFFIXES
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import try_stages as app


ROWS = b"2019-12-30\tPRIVATE-A\r\n2021-01-01\tPRIVATE-B\n2019-12-30\tPRIVATE-C"


class TryStagesTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.file = self.home / "private name.tsv"
        self.file.write_bytes(ROWS)

    def test_calendar_boundaries(self):
        rows = app.local_rows(self.file)
        self.assertEqual(rows, tuple(ROWS.decode().splitlines()))
        expected = {"week": ("2020-W01", "2020-W53", "2020-W01"),
                    "month": ("2019-12", "2021-01", "2019-12")}
        for job, wanted in expected.items():
            for method in app.BASE[:2]:
                answer = app.evaluate(method, app.functions(job), rows)
                self.assertEqual(answer, wanted)
                self.assertEqual(app.checked(job, rows, answer)[:3], (3, 3, 2))
        for bad in ((), ["a"]*3, (True,)*3, expected["week"][1:]+expected["week"][:1]):
            with self.assertRaises(app.Problem):
                app.checked("week", rows, bad)

    def test_synthetic_events(self):
        for n in (1, 16, 4096):
            for unique in (False, True):
                rows = app.workload(n, 73, unique, "")
                self.assertEqual(len(rows), n)
                self.assertEqual(len(set(rows)), n)
                self.assertEqual(len(set(map(app.prepare, rows))),
                                 n if unique else max(1, min(64, n//16)))
                self.assertEqual(rows, app.workload(n, 73, unique, ""))
                self.assertNotEqual(rows, app.workload(n, 74, unique, ""))
                self.file.write_bytes("\n".join(rows).encode())
                self.assertEqual(app.local_rows(self.file), rows)

    def test_input_limits_and_data_only(self):
        first = b"2024-02-29\t"
        for raw in (b"", b"\n", b"date\tid", b"20240101\tA", b"2024-01-01 A", first,
                    first+b"X Y", first+b"X\tY", first+b"Y\r", first+b"\x00", first+b"\xff",
                    first+b"A"*97, first+b"Z\n\n", b"raise RuntimeError('PRIVATE')"):
            self.file.write_bytes(raw)
            with self.assertRaises(app.Problem):
                app.local_rows(self.file)
        self.file.write_bytes(first+b"A"*96+b"\r\n")
        self.assertEqual(len(app.local_rows(self.file)), 1)
        self.file.write_bytes(ROWS)
        with patch.object(app, "LIMIT", 2), self.assertRaises(app.Problem):
            app.local_rows(self.file)
        bad_day = ("2023-02-29\tZ",)
        with self.assertRaises(ValueError):
            app.checked("month", bad_day, ("2023-02",))

    def test_balanced_orders(self):
        for methods in (app.BASE, app.BASE + (app.NATIVE,)):
            rows = app.orders(methods, 71)
            self.assertEqual(rows, app.orders(methods, 71))
            self.assertEqual(len(set(rows)), 6 if len(methods) == 3 else 4)
            for column in zip(*rows):
                self.assertEqual(set(column), set(methods))
                self.assertEqual(len(set(Counter(column).values())), 1)
            neighbors = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
            self.assertEqual(len(neighbors), len(methods) * (len(methods)-1))
            self.assertEqual(len(set(neighbors.values())), 1)

    def test_installation_and_native_guard(self):
        base = self.home / "speedups"
        base.mkdir()
        (base / "first.py").touch()
        metadata = self.home / "speedups_lab-0.21.0.dist-info"
        metadata.mkdir()
        info = metadata / "METADATA"
        with patch("site.getsitepackages", return_value=[str(self.home)]):
            info.write_text("Name: speedups-lab\nVersion: 0.20.0\n")
            with self.assertRaises(app.Problem):
                app.installed(False)
            info.write_text("Name: speedups-lab\nVersion: 0.21.0\n")
            self.assertEqual(app.installed(False), str(self.home.resolve()))
            with self.assertRaises(app.Problem):
                app.installed(True)
            (base / ("_fused"+EXTENSION_SUFFIXES[0])).touch()
            self.assertEqual(app.installed(True), str(self.home.resolve()))

    def worker(self, method, job="week", wrong=False):
        from types import SimpleNamespace

        def fake(name, finish, items):
            result = app.dictionary(finish, items)
            if name not in app.BASE[:2]:
                package = self.home / "speedups"
                sys.modules["speedups.first"] = SimpleNamespace(__file__=str(package / "first.py"))
                if name == app.NATIVE:
                    path = package / ("_fused"+EXTENSION_SUFFIXES[0])
                    sys.modules["speedups._fused"] = SimpleNamespace(__file__=str(path))
            return result[:-1] if wrong else result

        argv = ["tool", "_worker", str(self.home), method, job, "0", "73", "0", str(self.file)]
        answer = io.TextIOWrapper(io.BytesIO())
        request = io.TextIOWrapper(io.BytesIO(b"+"))
        with answer, request, patch.dict(sys.modules), patch.object(sys, "path", list(sys.path)), \
                patch.object(sys, "argv", argv), patch.object(sys, "stdin", request), \
                patch.object(sys, "stdout", answer), redirect_stderr(io.StringIO()), \
                patch.object(app, "evaluate", side_effect=fake), \
                patch("time.perf_counter_ns", side_effect=(120, 129)):
            for key in ("speedups", "speedups.first", "speedups._fused"):
                sys.modules.pop(key, None)
            code = app.worker()
            return code, answer.buffer.getvalue()

    def test_worker_receipts_and_redaction(self):
        replies = []
        for method in (*app.BASE, app.NATIVE):
            code, data = self.worker(method)
            self.assertEqual((code, data[:1]), (0, b"!"))
            self.assertNotIn(b"PRIVATE", data)
            replies.append(json.loads(data[1:]))
        self.assertEqual(replies[0][:4], [9, 3, 3, 2])
        self.assertTrue(all(r == replies[0] for r in replies))
        code, data = self.worker("direct", wrong=True)
        self.assertEqual(code, 1)
        self.assertIn(b"!?Failure", data)
        for raw in (b"PRIVATE", b"2024-04-31\tPRIVATE"):
            self.file.write_bytes(raw)
            for job in ("month", "week"):
                code, data = self.worker("direct", job)
                self.assertEqual(code, 1)
                self.assertNotIn(b"PRIVATE", data)
                self.assertNotIn(str(self.home).encode(), data)

    def test_file_drift_after_one_round(self):
        def fake(site, args, size, seed, method):
            return {}, (3, 3, 2, seed, "same")

        with patch.object(app, "installed", return_value="site"), \
                patch.object(app, "observe", side_effect=fake), self.assertRaises(app.Problem):
            app.main(["--file", str(self.file), "--rounds", "2"])

    def test_loss_report_and_exclusive_output(self):
        def fake(site, args, size, seed, method):
            cost = {"direct": 30, "dictionary": 20, "map_stages": 50}[method]
            return (dict(method=method, launch_ns=cost, import_to_result_ns=10),
                    (3, 3, 2, "input digest", "answer digest"))

        path = self.home / "example.json"
        argv = ["--file", str(self.file), "--json", str(path)]
        with patch.object(app, "installed", return_value="site"), \
                patch.object(app, "observe", side_effect=fake), redirect_stdout(io.StringIO()):
            app.main(argv)
        raw = path.read_text(encoding="utf8")
        for s in ("PRIVATE", "2019-12-30", "digest", str(self.file), self.file.name):
            self.assertNotIn(s, raw)
        report = json.loads(raw)
        self.assertEqual(len(report["blocks"]), 6)
        launch, inner = [r["comparisons"] for r in report["summary"] if r["method"] == "map_stages"]
        self.assertEqual(launch["direct"]["ratio"], 0.6)
        self.assertEqual(launch["dictionary"]["ratio"], 0.4)
        self.assertEqual(launch["dictionary"]["losses"], 6)
        self.assertEqual(inner["direct"]["ties"], 6)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            app.main(argv)
        self.assertEqual(raw, path.read_text(encoding="utf8"))

    def test_invalid_options(self):
        for args in (["--size", "1", "1"], ["--size", "0"], ["--size", "100001"],
                     ["--timeout", "0"], ["--rounds", "0"], ["--file", __file__],
                     ["--file", str(self.file), "--unique"], ["--file", str(self.file), "--size", "2"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                app.main(args)


if __name__ == "__main__":
    unittest.main()
