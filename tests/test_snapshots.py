"""Compare complete snapshots with independent, uncached JSON output."""
from copy import deepcopy
import json
from random import Random
import unittest

from speedups import SnapshotEncoder


def full(table, values):
    rows = [[name, values[table[name]]] for name in sorted(table)]
    text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return (text + "\n").encode("ascii")


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.encoder = SnapshotEncoder()
        self.retained = []

    def visit(self, table, values):
        before = json.dumps([table, values])
        expected = full(table, values)
        actual = self.encoder.encode(table, values)
        self.assertIs(type(actual), bytes)
        self.assertEqual(actual, expected)
        self.assertEqual(json.dumps([table, values]), before)
        self.retained.append((actual, expected))

    def tearDown(self):
        self.encoder.clear()
        for actual, expected in self.retained:
            self.assertEqual(actual, expected)

    def test_strings_scalars_and_depth(self):
        self.visit({}, {})
        self.visit({"": 9}, {9: None})
        deep = "\udfff"
        for level in range(32):
            deep = [deep] if level % 2 else {"\ud800": deep}
        names = ["🙂", "", "e\u0301", "é", "\ud83d\ude42", '\n"\\\0', "\ud800", "北", "z"]
        data = [False, 0, True, 1, None, -10**18, 10**18, deep, '\t"\\\0\udfff']
        table = dict(zip(names, range(len(names))))
        self.visit(table, dict(enumerate(data)))
        self.visit(dict(reversed(list(table.items()))), dict(enumerate(deepcopy(data))))
        self.visit({}, {})

    def test_alias_move_recycle_and_revert(self):
        item = {"ready": True, "units": [4, 6]}
        original = deepcopy(item)
        table = {"orders/east": 0, "orders/west": 0, "returns": 1}
        values = {0: item, 1: []}
        self.visit(table, values)
        table["orders/north"] = table.pop("orders/east")
        table["returns"] = 2  # A distinct ID can have the same payload.
        values[2] = values.pop(1)
        self.visit(table, values)
        del values[0]
        item["ready"] = 1  # Python equality hides the JSON change.
        values[3] = item
        table.update({"orders/north": 3, "orders/west": 3})
        self.visit(table, values)
        del values[3]
        item["ready"] = item.pop("ready")  # Only member order changes.
        values[4] = item
        table.update({"orders/north": 4, "orders/west": 4})
        self.visit(table, values)
        table.clear()
        values.clear()
        self.visit(table, values)
        table.update({"orders/east": 0, "returns": 1})
        values.update({0: original, 1: []})
        self.visit(table, values)

    def test_namespaces(self):
        table = {"ticket": 2**80}
        other = SnapshotEncoder()
        self.visit(table, {2**80: "open"})
        self.assertEqual(other.encode(table, {2**80: "closed"}), b'[["ticket","closed"]]\n')
        self.visit(table, {2**80: "open"})
        self.encoder.clear()
        self.encoder.clear()
        self.visit(table, {2**80: "closed"})

    def test_failure_resets_namespace(self):
        for exc, invalid in [(KeyError, {}), (TypeError, {4: [object()]})]:
            with self.subTest(error=exc):
                self.encoder.clear()
                table = {"a": 0, "b": 1, "c": 2}
                self.visit(table, {0: "old", 1: "same", 2: [2]})
                bad = {"a": 0, "b": 3, "c": 4}
                with self.assertRaises(exc):
                    self.encoder.encode(bad, {0: "old", 3: "pending", **invalid})
                self.visit(table, {0: "new", 1: False, 2: []})
                self.visit(bad, {0: "new", 3: "recovered", 4: None})

    def test_mixed_edits_with_reused_mappings(self):
        rng = Random(569318)
        names = [f"report/{n}" for n in range(128)]
        catalog = {i: {"sample": i, "data": [None, i % 3, bool(i % 2)]} for i in range(85)}
        table = dict.fromkeys(names, 0)
        values = {}
        for step in range(160):
            count = (0, 1, 5, 12, 128)[step % 5]
            for name in rng.sample(names, count):
                if rng.randrange(5):
                    table[name] = rng.randrange(len(catalog))
                else:
                    table.pop(name, None)
            if step % 3 == 0:
                items = list(table.items())
                rng.shuffle(items)
                table.clear()
                table.update(items)
            values.clear()
            values.update({i: deepcopy(catalog[i]) for i in set(table.values())})
            self.visit(table, values)


if __name__ == "__main__":
    unittest.main()
