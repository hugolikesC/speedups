"""Protocol regression tests. All numeric clock fields here are invented in memory."""
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import permutations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tables
import study


def artificial():
    sources, old = study.archive("project")
    builds = {m: dict(binary_sha256=f"{i:064x}", build_ns=i, load_ns=i)
              for i, m in enumerate(study.NATIVE, 1)}
    (key, _, info, _, _), = study.samples("project", old)
    rounds = []
    for j, order in enumerate(study.orders(key)):
        ns = {m: (9999 if not j else 100 + j + i) for i, m in enumerate(study.METHODS)}
        rounds.append(dict(order=order, ns=ns, checked=info["output_sha256"]))
    record = dict(schema=study.SCHEMA, stage="project", sources=sources, builds=builds,
                  implementation="CPython", python="3.13.0", machine="artificial", system="test",
                  hash_seed=study.t.HASH_SEED, cases={key: dict(info=info, rounds=rounds)})
    record["sha256"] = study.checksum(record)
    return key, record


class TestStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key, cls.data = artificial()

    def test_schedule(self):
        warm, *scored = study.orders(self.key)
        methods = study.METHODS
        self.assertEqual(warm, list(methods))
        self.assertEqual(len(scored), 8)
        for column in zip(*scored, strict=True):
            self.assertCountEqual(column, methods)
        pairs = Counter(p for row in scored for p in zip(row, row[1:]))
        self.assertEqual(pairs, Counter(permutations(methods, 2)))

    def test_record(self):
        self.assertIs(study.verify(self.data), self.data)
        with self.assertRaises(ValueError):
            study.verify(dict(self.data, sha256="0" * 64))

    def test_resigned_errors(self):
        for fault in ("calls", "control", "scalar", "answer", "order", "clock", "duplicate",
                      "rounds", "pins", "key", "build"):
            with self.subTest(fault=fault):
                record = deepcopy(self.data)
                item = record["cases"][self.key]
                row = item["rounds"][2]
                if fault == "calls":
                    item["info"]["calls"]["Hybrid"] += 1
                elif fault == "control":
                    item["info"]["calls"]["Control"] += 1
                elif fault == "scalar":
                    item["info"]["calls"]["Control"] = False
                elif fault == "answer":
                    row["checked"] = "0" * 64
                elif fault == "order":
                    row["order"].reverse()
                elif fault == "clock":
                    row["ns"]["Hybrid"] = True
                elif fault == "duplicate":
                    record["builds"]["Hybrid"] = record["builds"]["E"]
                elif fault == "rounds":
                    item["rounds"].pop()
                elif fault == "pins":
                    record["sources"]["local"]["queries.c"] = "0" * 64
                elif fault == "key":
                    record["cases"].clear()
                elif fault == "build":
                    record["builds"]["Hybrid"]["load_ns"] = 0
                record["sha256"] = study.checksum(record)
                with self.assertRaises(ValueError):
                    study.verify(record)

    def test_equal_counts_wrong_order(self):
        class Echo:
            def __init__(self, initial, count, compute):
                self.compute = compute

            def apply(self, edits, requests):
                return tuple(self.compute(q, None, None) for q in requests)

        class Reverse(Echo):
            def apply(self, edits, requests):
                return super().apply(edits, requests[::-1])[::-1]

        sample = (), 2, lambda q, read, ask: q, [({}, (1, 0)), ({}, (0, 1))]
        with self.assertRaisesRegex(ValueError, "call trace"):
            study.instrument({"E": Echo, "Hybrid": Reverse}, sample,
                             [(1, 0), (0, 1)], {"E": 4, "Hybrid": 4})

    def test_report(self):
        item = self.data["cases"][self.key]
        self.assertEqual(tables.medians(item)["Hybrid"], 221)
        rows = [dict(Hybrid=3, E=x) for x in (2, 3, 4)]
        self.assertEqual(tables.contrast(rows, "E")[2:5], [1, 1, 1])
        out = StringIO()
        with redirect_stdout(out):
            tables.render([("artificial", self.data, {self.key: item["info"]})])
        self.assertIn("110.5", out.getvalue())
        self.assertIn("NativeDirect by 6", out.getvalue())
        self.assertNotIn("Control by", out.getvalue())


if __name__ == "__main__":
    unittest.main()
