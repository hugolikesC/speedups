"""Synthetic checks of the stable-ID contract, using JSON as an independent oracle."""
from copy import deepcopy
import json
from random import Random
import sys
import unittest
from unittest.mock import patch

import discover


def wire(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")


class Checks(unittest.TestCase):
    def setUp(self):
        self.tracker = discover.Tracker()
        self.history = {}  # Deliberately kept by the test only.

    def visit(self, snapshot):
        before = wire(snapshot)
        expected = wire([[k, snapshot[k]] for k in sorted(snapshot)]) + b"\n"
        table, values = self.tracker.prepare(snapshot)
        self.assertEqual(wire(snapshot), before)
        self.assertEqual(table.keys(), snapshot.keys())
        self.assertEqual(set(table.values()), values.keys())
        self.assertEqual(len(self.tracker._live), len(values))
        for name, ident in table.items():
            self.assertIs(type(ident), int)
            self.assertGreaterEqual(ident, 0)
            payload = wire(snapshot[name])
            self.assertEqual(self.history.setdefault(ident, payload), payload)
        self.assertEqual(wire([[k, values[table[k]]] for k in sorted(table)]) + b"\n", expected)
        return table, values

    def test_mixed_types(self):
        # -1 and -2 even share a hash in CPython. True and 1 compare equal.
        items = [None, "null", 0, False, 1, True, -1, -2, 10**18, -(10**18),
                 "[]", [], "{}", {}, [0], [False], [1], [True], {"a": 1}, {"a": True},
                 "", "a\0b", "Ω", "e\u0301", "é", "😃", "\ud800", "\udfff"]
        snapshot = {str(i): v for i, v in enumerate(items)}
        table, _ = self.visit(snapshot)
        self.assertEqual(len(set(table.values())), len(items))
        rebuilt = deepcopy(dict(reversed(list(snapshot.items()))))
        self.assertEqual(self.visit(rebuilt)[0], table)
        self.visit({"": "\ud83d\ude03", "😃": "\udfff", "\ud83d\ude03": {"\ud800": 0}})

    def test_reuse_with_mutation(self):
        leaf = {"first": True, "second": 20}
        payload = [leaf, leaf]
        snap = {"one": payload, "two": [leaf.copy(), leaf.copy()]}
        original, values = self.visit(snap)
        old = original["one"]
        self.assertEqual(old, original["two"])
        original.clear()
        values.clear()
        leaf["first"] = 1
        table, _ = self.visit(snap)
        self.assertNotEqual(table["one"], old)
        self.assertEqual(table["two"], old)
        leaf["first"] = leaf.pop("first")  # Only member order changes.
        ordered, _ = self.visit(snap)
        self.assertNotEqual(ordered["one"], table["one"])
        snap["new"] = snap.pop("two")
        self.assertEqual(self.visit(snap)[0]["new"], old)
        snap.clear()
        self.visit(snap)
        self.assertEqual(self.tracker._live, {})
        snap["one"] = payload
        self.assertNotIn(self.visit(snap)[0]["one"], ordered.values())

    def test_depth_and_fallback(self):
        core = [None]
        value = core
        for i in range(31):
            value = [value] if i % 2 else {"\ud800": value}
        table, _ = self.visit({"": value})
        core[0] = False
        self.assertNotEqual(table, self.visit({"": value})[0])
        with patch.object(discover, "_NATIVE", False):
            snap = {"a": [False], "b": [0], "c": "[false]", "d": {"x": 1, "y": 1}}
            before = self.visit(snap)[0]
            snap["d"]["x"] = snap["d"].pop("x")
            after = self.visit(snap)[0]
            self.assertNotEqual(before["d"], after["d"])
            self.assertEqual(before["a"], after["a"])

    def test_random_edits(self):
        rng = Random(572163)
        names = ["", "\udffe", "♥"] + [f"k{i}" for i in range(15)]
        atoms = [None, True, 1, False, 0, -1, -2, "😃", "\ud83d\ude03", "a\n\0b"]
        leaves = [{"q": [i], "k": i} for i in range(7)]
        snap = {}
        for _ in range(500):
            leaf = rng.choice(leaves)
            leaf["q"][:] = [rng.choice(atoms), rng.choice(atoms)]
            key = rng.choice(["q", "k"])
            leaf[key] = leaf.pop(key)
            name = rng.choice(names)
            if rng.randrange(5):
                snap[name] = rng.choice([leaf, [leaf, leaf], rng.choice(atoms), deepcopy(leaf)])
            else:
                snap.pop(name, None)
            table, _ = self.visit(snap)
            self.assertEqual(self.visit(deepcopy(snap))[0], table)


def calibrate():
    """Optional diagnostic. Discovery alone and complete output do different work."""
    from itertools import permutations
    from statistics import median
    from time import perf_counter_ns

    cases = {
        "empty arrays": lambda i: [],
        "small records": lambda i: {"a": i, "b": True, "c": "x"},
        "numeric arrays": lambda i: [list(range(i, i + 32)) for _ in range(5)],
        "Unicode text": lambda i: {"a": i, "b": "Ω" * 2000},
    }
    encode = json.JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode
    print(sys.version.split()[0], "median microseconds for eight snapshots")
    print("shape, changed rows, prepare, JSON-key prepare, direct output")
    for name, make in cases.items():
        for width in ([0] if name == "empty arrays" else [1, 96]):
            stream = [{f"key{i:03}": make(i + 1000 * (r if width == 96 else int(i < r)))
                       for i in range(96)} for r in range(8)]

            def prepare():
                tracker = discover.Tracker()
                for snap in stream:
                    tracker.prepare(snap)

            def direct():
                for snap in stream:
                    (encode([[k, snap[k]] for k in sorted(snap)]) + "\n").encode("ascii")

            for native in (discover._NATIVE, False):
                with patch.object(discover, "_NATIVE", native):
                    check = Checks()
                    check.setUp()
                    for snap in stream:
                        check.visit(snap)

            times = [[], [], []]
            for order in [(0, 1, 2), *permutations(range(3))]:
                for i in order:
                    with patch.object(discover, "_NATIVE", discover._NATIVE and i == 0):
                        run = direct if i == 2 else prepare
                        start = perf_counter_ns()
                        run()
                        times[i].append(perf_counter_ns() - start)
            print(name, width, *(round(median(t[1:]) / 1000) for t in times), sep=", ")


if __name__ == "__main__":
    if sys.argv[1:] == ["--calibrate"]:
        calibrate()
    else:
        unittest.main()
