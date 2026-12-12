"""Independent generated inputs for verification and optional calibration."""
from copy import deepcopy
import gc
from itertools import permutations
import json
from random import Random
import sys
import unittest
from unittest.mock import patch

import plain


def direct(snapshot):
    rows = [[k, snapshot[k]] for k in sorted(snapshot)]
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


class Checks(unittest.TestCase):
    def setUp(self):
        self.encoder = plain.make()

    def visit(self, snapshot):
        before = json.dumps(snapshot)
        result = self.encoder.encode(snapshot)
        self.assertIs(type(result), bytes)
        self.assertEqual(result, direct(snapshot))
        self.assertEqual(before, json.dumps(snapshot))
        return result

    def test_sizes_and_root_order(self):
        for n in (0, 1, 2, 7, 8, 9, 15, 16, 17, 63, 96, 4096, 32, 1, 0):
            snap = {str(i): [i, True] for i in range(n)}
            if n:
                snap["0"] = None
            self.visit(snap)
            self.visit(dict(reversed(list(snap.items()))))
            self.visit(deepcopy(snap))

    def test_nested_changes(self):
        record = {"one": 1, "two": 2}
        nested = [record, record]
        snap = {"": nested, "\ud800": "\udfff", "😀": ["\x00", "💡"],
                "\ud83d\ude00": "\\", "Ω": nested, "n": 10**18, "m": -(10**18)}
        first = self.visit(snap)
        record["one"] = True  # Equal under Python ==, different JSON.
        second = self.visit(snap)
        self.assertNotEqual(first, second)
        record["one"] = record.pop("one")
        self.assertNotEqual(second, self.visit(snap))
        for i in range(30):
            nested = [nested] if i % 2 else {str(i): nested}
        self.visit({"": nested})
        record.clear()
        self.visit({"": nested})
        self.visit({})

    def test_missed_probe_and_recovery(self):
        snap = {f"{i:03}": [0, {"x": i}] for i in range(128)}
        self.visit(snap)
        for value in snap.values():
            value[0] = 1
        self.visit(snap)
        self.assertIsNotNone(self.encoder.probe)
        # Changes between sampled positions must still reach the wire.
        snap["003"][1]["x"] = True
        snap["097"][0] = 2
        wire = self.visit(snap)
        self.assertIsNone(self.encoder.probe)
        self.assertIs(wire, self.visit(deepcopy(snap)))
        snap["moved"] = snap.pop("012")
        self.visit(snap)
        for value in snap.values():
            value[0] = 42
        self.visit(snap)
        self.visit({})
        self.assertFalse(self.encoder.keys or self.encoder.parts or self.encoder.probe)

    def test_text_and_failure(self):
        snap = {str(i): "💬\n" * 80 for i in range(70)}
        saved = self.visit(snap)
        with self.assertRaises(ValueError):
            self.encoder.encode({**snap, "1": float("nan")})
        self.assertIs(saved, self.visit(snap))
        snap["69"] = [None, "\ud800"]
        self.visit(snap)
        with patch.object(plain, "_NATIVE", False):
            self.visit(snap)
            snap["69"][0] = False
            self.visit(snap)
            snap["69"][0] = 0
            self.visit(snap)

    @unittest.skipUnless(hasattr(sys, "getrefcount"), "CPython reference counts")
    def test_no_mutable_inputs_retained(self):
        shared = {"nested": []}
        snap = {str(i): [shared] for i in range(32)}
        inputs = (snap, snap["1"], shared, shared["nested"])
        gc.collect()
        before = list(map(sys.getrefcount, inputs))
        for i in range(3):
            shared["nested"].append(i)
            self.visit(snap)
            gc.collect()
            self.assertEqual(list(map(sys.getrefcount, inputs)), before)

    def test_random_walk(self):
        rng = Random(15074)
        pool = [[{"a": i, "b": [None]}] for i in range(13)]
        names = ["", "\udfff", "Α"] + [str(i) for i in range(50)]
        atoms = [False, 0, True, 1, -1, None, "a\t", "\ud800", "☀"]
        snap = {}
        for _ in range(400):
            item = rng.choice(pool)[0]
            item["b"][:] = [rng.choice(atoms)]
            k = rng.choice(["a", "b"])
            item[k] = item.pop(k)
            name = rng.choice(names)
            if rng.randrange(4):
                snap[name] = rng.choice(pool + atoms)
            else:
                snap.pop(name, None)
            self.visit(snap)
            self.visit(deepcopy(snap))


def calibrate():
    """Alternate all six orders. Include construction, full replies and disposal."""
    from statistics import median
    from time import perf_counter_ns
    compact = json.JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode

    def bound(snapshot):
        return (compact(sorted(snapshot.items())) + "\n").encode("ascii")

    cases = {
        "short": lambda i: [i, 2, None],
        "objects": lambda i: [{"q": i * j, "r": j, "s": "a☀"} for j in range(8)],
        "text": lambda i: str(i) + "x" * 2048,
    }
    print(sys.version.split()[0], "median microseconds for eight snapshots")
    print("payload, edits, direct, bound, cache")
    for label, make in cases.items():
        for width in (0, 1, 6, 48, 192):
            rng = Random(32014)
            state = list(range(192))
            stream = []
            for _ in range(8):
                for i in rng.sample(range(192), width):
                    state[i] += 193
                stream.append({f"item{i:04}": make(v) for i, v in enumerate(state)})
            expected = list(map(direct, stream))
            times = [[], [], []]
            factories = (lambda: direct, lambda: bound, lambda: plain.make().encode)
            for order in [(0, 1, 2), *permutations(range(3))]:
                for i in order:
                    start = perf_counter_ns()
                    encode = factories[i]()
                    replies = list(map(encode, stream))
                    del encode
                    elapsed = perf_counter_ns() - start
                    if replies != expected:
                        raise ValueError("incorrect output")
                    del replies
                    times[i].append(elapsed)
            print(label, width, *(round(median(t[1:]) / 1000) for t in times), sep=", ")


if __name__ == "__main__":
    if sys.argv[1:] == ["--calibrate"]:
        calibrate()
    else:
        unittest.main()
