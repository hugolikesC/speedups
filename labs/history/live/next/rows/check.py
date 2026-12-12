"""Compare every snapshot with full serialization using only generated data."""
import json
from random import Random
import unittest

from rows import RowCache


def full(table, values):
    rows = [[p.hex(), values[table[p]]] for p in sorted(table)]
    text = json.dumps(rows, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return (text + "\n").encode("ascii")


class Observed(dict):
    """Count lookups to check reuse even when several paths share one ID."""

    def __getitem__(self, key):
        self.reads.append(key)
        return super().__getitem__(key)


class Checks(unittest.TestCase):
    def exercise(self, sequence, values):
        cache = RowCache()
        observed = Observed(values)
        previous = set()
        for table in sequence:
            observed.reads = []
            wire = cache.encode(table, observed)
            self.assertEqual(wire, full(table, values))
            self.assertIs(type(wire), bytes)
            active = set(table.values())
            self.assertCountEqual(observed.reads, active - previous)
            self.assertEqual(set(cache._payloads), active)
            self.assertEqual(set(cache._positions), set(table))
            previous = active

    def test_alias_move_delete_and_revert(self):
        values = {b"1": None, b"2": ["café", -7], b"3": "⚙️", b"4": 10**300}
        self.exercise([
            {}, {b"y": b"1"}, {b"y": b"1", b"a": b"1", b"z": b"2"},
            {b"a": b"3", b"y": b"1", b"z": b"2"},
            {b"a": b"1", b"y": b"2", b"z": b"3"},
            {b"": b"1", b"y": b"2", b"z": b"3"},
            {b"y": b"2", b"z": b"3"}, {b"z": b"4", b"y": b"4"},
            {b"z": b"3", b"y": b"2"}, {}, {b"": b"1"}, {},
        ], values)

    def test_strings_and_batch_boundaries(self):
        deep = [None, -9, [], "a\x00\t\n", "\ud800🎨\udfff", '"\\/']
        for _ in range(120):
            deep = [deep]
        texts = ["", "false", ",false", "false,", ",false,", ",false,false,",
                 ",false," * 1000, '",false,"', "[],null", "Ω"]
        values = {bytes([i]): text for i, text in enumerate(texts)}
        values[b""] = deep
        self.exercise([{b"first": b"", b"x": k} for k in values] +
                      [{k: k for k in values}, {}, {b"\x00": b"", b"\xff": b"\x00"}], values)
        for marker in values:
            self.exercise([{b"p": marker, b"q": b"", b"r": b"\x01"}], values)

    def test_in_place_and_failure(self):
        cache = RowCache()
        table = {b"b": b"1", b"a": b"1"}
        values = {b"1": ["old"], b"2": [2]}
        prior = cache.encode(table, values)
        self.assertIs(prior, cache.encode(dict(reversed(list(table.items()))), values))
        table[b"a"] = b"2"
        current = cache.encode(table, values)
        self.assertEqual(current, full(table, values))
        self.assertNotEqual(prior, current)
        with self.assertRaises(KeyError):
            cache.encode({b"b": b"1", b"a": b"missing"}, values)
        with self.assertRaises(ValueError):
            cache.encode({b"x": b"bad", b"y": b"new"}, {b"bad": float("nan"), b"new": 0})
        self.assertIs(current, cache.encode(table, values))
        table.clear()
        self.assertEqual(cache.encode(table, {}), b"[]\n")
        self.assertFalse(cache._parts)

    def test_many_rows(self):
        values = {i.to_bytes(2, "big"): [i, 3 * i] for i in range(4096)}
        table = {key: key for key in reversed(values)}
        self.exercise([table, dict.fromkeys(table, b"\0\0"), table], values)

    def test_random_edits(self):
        rng = Random(98765)
        paths = [b"", b"\0\0", b"\xff"] + [rng.randbytes(i) for i in range(1, 42)]
        ids = [bytes([i]) for i in range(25)]
        values = {k: [rng.randrange(-100, 100), [k.hex(), None, rng.choice(["", ",false,", "🙂"])]]
                  for k in ids}

        def snapshots():
            table = {}
            for _ in range(1000):
                for _ in range(rng.randrange(9)):
                    key = rng.choice(paths)
                    if rng.randrange(3):
                        table[key] = rng.choice(ids)
                    else:
                        table.pop(key, None)
                yield table

        self.exercise(snapshots(), values)


if __name__ == "__main__":
    unittest.main()
