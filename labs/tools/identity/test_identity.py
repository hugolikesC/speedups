import unittest

from . import call_key, validate_json

FIELDS = ("example", "v1", "local", "demo", "test")


def key(value, **options):
    return call_key(*FIELDS, value, **options)


class IdentityTests(unittest.TestCase):
    def test_distinct_values(self):
        values = [None, False, True, 0, 1, -1, 0.0, -0.0, 1.0, -1.0, "", "0",
                  "é", "e\u0301", [], {}, [0], ["xy", "z"], ["x", "yz"],
                  {"x": "y"}, ["x", "y"], 1 << 20000, -(1 << 20000)]
        self.assertEqual(len({key(x) for x in values}), len(values))
        for x in values:
            self.assertIsNone(validate_json(x))

    def test_scope_and_boundaries(self):
        for i in range(5):
            changed = list(FIELDS)
            changed[i] += "x"
            self.assertNotEqual(key(None), call_key(*changed, None))
            for bad in ("", None, 1, "\ud800"):
                changed[i] = bad
                with self.assertRaises(ValueError):
                    call_key(*changed, None)
        self.assertNotEqual(call_key("ab", "c", *FIELDS[2:], 1),
                            call_key("a", "bc", *FIELDS[2:], 1))

    def test_wire_and_mutation(self):
        # Exact framing for five one-byte identifiers and binary64 negative zero.
        field = b"s" + (1).to_bytes(8, "big") + b"x"
        expected = b"TK\x01\x00" + field * 5 + b"d\x80" + bytes(7)
        self.assertEqual(call_key(*(["x"] * 5), -0.0), expected)

        data = {"b": [1], "a": None}
        before = key(data)
        self.assertEqual(before, key(data, order_insensitive=False))
        key(data, order_insensitive=True)
        self.assertEqual(list(data), ["b", "a"])
        data["b"].append(2)
        self.assertNotEqual(before, key(data))
        self.assertEqual(before, key({"b": [1], "a": None}))

    def test_order(self):
        a, b = [{"b": 1, "a": 2}], [{"a": 2, "b": 1}]
        self.assertNotEqual(key(a), key(b))
        self.assertEqual(key(a, order_insensitive=True), key(b, order_insensitive=True))
        self.assertNotEqual(key(b), key(b, order_insensitive=True))
        self.assertNotEqual(key([2, 1], order_insensitive=True),
                            key([1, 2], order_insensitive=True))
        with self.assertRaises(ValueError):
            key(0, order_insensitive=1)

    def test_invalid_and_no_hooks(self):
        class Foreign(str):
            def __lt__(self, other):
                raise AssertionError("custom comparison")

            def encode(self, *args):
                raise AssertionError("custom encoder")

        class ForeignList(list):
            def __iter__(self):
                raise AssertionError("custom iterator")

        cycle = []
        cycle.append({"back": cycle})
        for bad in (cycle, ForeignList(), b"bytes", (1,), {1}, object(), {1: None},
                    {"a": 1, Foreign("b"): 2}, Foreign("a"), "\ud800",
                    {"\udfff": 1}, float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(ValueError):
                validate_json(bad)
            with self.assertRaises(ValueError):
                key(bad, order_insensitive=True)

    def test_shared_and_deep(self):
        item = {"a": 2}
        self.assertEqual(key([item, item]), key([{"a": 2}, {"a": 2}]))
        value = 0
        for _ in range(1500):
            value = [value]
        self.assertIsNone(validate_json(value))
        self.assertEqual(key(value), key(value))


if __name__ == "__main__":
    unittest.main()
