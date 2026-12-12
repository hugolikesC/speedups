"""Standalone checks for the ordered scalar object writer."""

import json
from itertools import product
from pathlib import Path
from random import Random
import sys
import unittest

if __name__ == "__main__" and sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from objects import make


LO, HI = -(1 << 63), (1 << 63) - 1


def reference(record):
    return json.dumps(record, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def touched(*args, **kwargs):
    raise AssertionError("invoked a rejected object's hook")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = __repr__ = touched


class Number(int, metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = touched
    __hash__ = __index__ = __int__ = __str__ = __repr__ = __bool__ = touched


class Text(str, metaclass=HostileMeta):
    __eq__ = __ne__ = __str__ = __repr__ = __len__ = encode = touched

    def __hash__(self):
        if self.armed:
            touched()
        return str.__hash__(self)


class Mapping(dict):
    items = keys = values = __len__ = __bool__ = __iter__ = __getitem__ = touched


class Pretender(metaclass=HostileMeta):
    __class__ = property(touched)
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = __repr__ = touched


def hot_start(writer):
    # Enough completely different values to also exercise direct serialization.
    for i in range(3):
        record = {"a": i, "b": str(i), "c": -i}
        if writer.encode(record) != reference(record):
            raise AssertionError("wrong dense reply")


class Checks(unittest.TestCase):
    def check(self, writer, record):
        before = tuple(record.items())
        expected = reference(record)
        got = writer.encode(record)
        self.assertIs(type(got), bytes)
        self.assertEqual(got, expected)
        self.assertEqual(len(record), len(before))
        for (k, v), (old_k, old_v) in zip(record.items(), before):
            self.assertIs(k, old_k)
            self.assertIs(v, old_v)
        return got

    def test_literal_and_unicode(self):
        writer = make()
        self.assertEqual(self.check(writer, {}), b"{}")
        record = {"": "/", "z": '\0"\\\n', "é": True, "α": False, "🌊": None, "1": -9}
        wire = r'{"":"/","z":"\u0000\"\\\n","é":true,"α":false,"🌊":null,"1":-9}'
        self.assertEqual(self.check(writer, record), wire.encode("utf-8"))
        text = "".join(map(chr, range(256))) + "\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff"
        extra = {"é": "e\u0301", "e\u0301": "é", text: text[::-1],
                 "\u2028\u2029": r"\ud800", "limits": LO, "\t": HI}
        self.check(writer, extra)
        self.check(writer, dict(reversed(extra.items())))

    def test_same_dict_and_equal_collisions(self):
        writer = make()
        record = {"a": 1, "b": False}
        saved = self.check(writer, record)
        record.update(a=True, b=0)
        self.assertEqual(self.check(writer, record), b'{"a":true,"b":0}')
        record["a"] = record.pop("a")
        self.assertEqual(self.check(writer, record), b'{"b":0,"a":true}')
        for value in (False, 0, "0", True, 1, "1", "null", None, -1, -2, -1, "", LO, HI):
            record["a"] = value
            self.check(writer, record)
        record.clear()
        self.check(writer, record)
        self.assertEqual(saved, b'{"a":1,"b":false}')

    def test_all_two_field_transitions(self):
        values = (None, False, True, 0, 1, "", "0", "🌊")
        pairs = list(product(values, repeat=2))
        for start, end in product(pairs, repeat=2):
            writer = make()
            data = {"a": start[0], "b": start[1]}
            saved = self.check(writer, data)
            data.update(a=end[0], b=end[1])
            self.check(writer, data)
            data["a"] = data.pop("a")
            self.check(writer, data)
            self.assertEqual(saved, reference({"a": start[0], "b": start[1]}))

    def test_sparse_groups_and_late_reordering(self):
        for n in (15, 16, 17, 31, 32, 33, 63, 64, 65, 95, 96, 97, 128, 257, 400):
            writer = make()
            keys = [f"key/{i}" for i in range(n)]
            record = dict(zip(keys, range(n)))
            self.check(writer, record)
            for step, indices in enumerate(((0,), (1,), (2, 3), (15, 16), (31, 32), (0, n - 1),
                                            (16, 33, 64), (n - 1,), (7,), (1, 2))):
                for i in indices:
                    record[keys[i % n]] = "雪\n" * (step + 1)
                self.check(writer, record)
                self.check(writer, record.copy())
            record[keys[0]] = "first value patched before a key mismatch"
            record[keys[-2]] = record.pop(keys[-2])
            self.check(writer, record)
            record["new"] = record.pop(keys[-1])
            self.check(writer, record)
            self.check(writer, dict(reversed(record.items())))

    def test_dormant_cache_and_snapshots(self):
        writer = make()
        other = make()
        self.assertIsNot(writer, other)
        record = {"a": 1, "b": "x", "c": 0}
        held = []
        for i in range(66):
            if i % 16 == 0:
                record.update(a=True, b=None, c=0)
            else:
                record.update(a=i, b=str(i), c=-i)
            if i % 7 == 2:
                record["a"] = record.pop("a")
            held.append((self.check(writer, record), reference(record)))
            self.check(other, {"a": i, "b": "other"})
            if i % 13 == 0:
                self.assertIsNone(other.clear())
        self.assertIsNone(writer.clear())
        self.assertIsNone(writer.clear())
        self.check(writer, record)
        del writer
        for answer, expected in held:
            self.assertEqual(answer, expected)

    def test_size_shift_after_churn(self):
        writer = make()
        hot_start(writer)
        data = {"a": "Ω" * 2048, "b": "雪" * 2048, "c": True}
        saved = self.check(writer, data)
        for i in range(40):
            data["c"] = i
            self.check(writer, data)
        self.check(writer, {"a": 2, "b": "2", "c": -2})
        data["c"] = True
        self.assertEqual(self.check(writer, data), saved)

    def test_rejection_without_hooks(self):
        key = Text("a")
        key.armed = False
        wrong_key = {key: 1}
        key.armed = True
        bad_records = (None, [], Mapping(a=1), wrong_key, {0: 1}, {False: 1}, {b"x": 1})
        bad_values = (1.0, 0.0, float("nan"), float("inf"), Number(1), Text("x"), Pretender(),
                      (), {}, [], b"x", bytearray(), {1}, complex(1, 2))
        good = {"a": 1, "b": "x", "c": 0}
        for dense in (False, True):
            for bad in (*bad_records, *({"a": x, "b": "x", "c": 0} for x in bad_values)):
                writer = make()
                if dense:
                    hot_start(writer)
                else:
                    self.check(writer, good)
                self.assertRaises(TypeError, writer.encode, bad)
                self.check(writer, good)
        cyclic = {}
        cyclic["loop"] = cyclic
        self.assertRaises(TypeError, make().encode, cyclic)
        cyclic.clear()

    def test_invalid_ranges_and_surrogates(self):
        strings = ("\ud800", "\udfff", "start\udc00end", "\ud800\udc00")
        wrong = [{"a": 2, "b": "ok", "c": x} for x in (*strings, LO - 1, HI + 1, 1 << 10000)]
        wrong.extend({"a": 2, "b": "ok", x: 3} for x in strings)
        for dense in (False, True):
            for bad in wrong:
                writer = make()
                original = {"a": 1, "b": "x", "c": False}
                saved = self.check(writer, original)
                if dense:
                    writer.clear()
                    hot_start(writer)
                self.assertRaises(ValueError, writer.encode, bad)
                self.check(writer, original)
                self.check(writer, {"a": 2, "b": "ok", "c": "repaired"})
                self.assertEqual(saved, reference(original))

    def test_late_bad_value_after_partial_updates(self):
        writer = make()
        original = {f"k{i}": i for i in range(128)}
        self.check(writer, original)
        original["k64"] = None
        old = self.check(writer, original)
        for bad in (Number(127), 127.0, Text("x"), Pretender()):
            attempt = dict(original)
            attempt.update(k0="edited", k16=False, k127=bad)
            self.assertRaises(TypeError, writer.encode, attempt)
            self.assertEqual(self.check(writer, original), old)
            attempt["k127"] = 127
            self.check(writer, attempt)
            self.check(writer, original)

    def test_generated_transitions(self):
        for seed in (1, 2):
            rng = Random(seed)
            writer = make()
            pool = (None, False, True, 0, 1, -1, -2, LO, HI, "", "\\", "\n", '"', "東京", "🙂")
            keys = [f'{i}/"\n{rng.choice(pool)}' for i in range(110)]
            data = {k: rng.choice(pool) for k in keys[:80]}
            held = []
            for t in range(180):
                if t % 29 == 0:
                    writer.clear()
                if t % 11 == 7:
                    data.clear()
                for _ in range((1, 8, 0, 90, 2)[t % 5]):
                    key = rng.choice(keys)
                    if rng.randrange(4) == 0:
                        data.pop(key, None)
                    else:
                        data[key] = rng.choice(pool)
                if t % 3 == 0:
                    data = {("!" + k)[1:]: v for k, v in data.items()}
                ans = self.check(writer, data)
                if t % 9 == 0:
                    held.append((ans, reference(data)))
            writer.clear()
            self.assertTrue(all(ans == want for ans, want in held))

    @unittest.skipUnless(hasattr(sys, "getrefcount"), "reference counts unavailable")
    def test_release(self):
        writer = make()
        rows = [{f"label {j} / {i}": f"value {j} / {i}" * 5 for i in range(64)}
                for j in range(40)]
        items = [x for row in rows for kv in row.items() for x in kv]

        def counts(objects):
            return tuple(sys.getrefcount(x) for x in objects)

        originals = counts(items)
        before = counts(rows)
        outputs = list(map(writer.encode, rows))
        self.assertEqual(counts(rows), before)
        # At most one cached set of keys and values from these disjoint rows.
        held = sum(a > b for a, b in zip(counts(items), originals))
        self.assertLessEqual(held, 128)
        self.assertIsNone(writer.clear())
        self.assertEqual(counts(items), originals)
        self.assertEqual(counts(outputs), counts([bytes(bytearray(x)) for x in outputs]))
        self.check(writer, rows[0])
        del writer
        self.assertEqual(counts(items), originals)


if __name__ == "__main__":
    unittest.main()
