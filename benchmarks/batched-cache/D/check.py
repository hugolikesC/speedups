"""Independent checks for the one-request lookahead cache."""

from itertools import product
from random import Random
from sys import getrefcount
import unittest

if __package__:
    from .candidate import run
else:
    from candidate import run


def _value(key):
    if key == "":
        return None
    if key == "a":
        return 0
    if key == "b":
        return b""
    return "result/" + key


def _step(order, key, capacity, ahead=None):
    """Slow list model. Service exactly one request, with no fusion."""
    if key in order:
        order.remove(key)
        order.append(key)
        return False
    if len(order) == capacity:
        skip = capacity > 1 and ahead == order[0]
        order.pop(1 if skip else 0)
    order.append(key)
    return True


class Checks(unittest.TestCase):
    def trace(self, capacity, batches):
        ordinary, policy, expected, calls = [], [], [], []
        misses = pairs = 0

        def evaluate(key):
            calls.append(key)
            return _value(key)

        # A single mutable input list is overwritten between yields.
        current, returned = [], []
        permitted = 0

        def source():
            for index, ids in enumerate(batches):
                self.assertEqual(index, permitted, "read ahead")
                current[:] = ids
                yield current

        stream = run(evaluate, source(), capacity)
        self.assertIs(iter(stream), stream)
        for permitted, ids in enumerate(batches):
            # Maximum number of nonoverlapping eligible pairs in ordinary
            # LRU. Either skip this start or use it and skip its neighbour.
            older = best = 0
            for i, key in enumerate(ids):
                ahead = ids[i + 1] if i + 1 < len(ids) else None
                eligible = (len(ordinary) == capacity > 1 and key not in ordinary
                            and ahead == ordinary[0])
                older, best = best, max(best, older + eligible)
                misses += _step(ordinary, key, capacity)
                if _step(policy, key, capacity, ahead):
                    expected.append(key)
            pairs += best
            self.assertEqual(policy, ordinary)
            out = next(stream)
            self.assertEqual(calls, expected)
            self.assertEqual(len(calls), misses - pairs)
            self.assertEqual(current, ids)
            self.assertIs(type(out), list)
            self.assertIsNot(out, current)
            self.assertTrue(all(out is not prior for prior in returned))
            self.assertEqual(out, [_value(key) for key in ids])
            for item, key in zip(out, ids):
                self.assertIs(type(item), type(_value(key)))
            returned.append(out)
            out[:] = ["edited"]
            current.clear()
        end = object()
        self.assertIs(next(stream, end), end)
        self.assertEqual(calls, expected)
        self.assertTrue(all(row == ["edited"] for row in returned))
        self.assertGreaterEqual(len(calls), misses - max(0, misses - capacity) // 2)
        return misses, calls

    def test_short_traces(self):
        for word in product(("", "a", "b", "c"), repeat=5):
            for split in range(6):
                batches = [list(word[:split]), list(word[split:])]
                for capacity in (1, 2, 3):
                    self.trace(capacity, batches)

    def test_boundaries_and_losses(self):
        self.assertEqual(self.trace(2, []), (0, []))
        self.assertEqual(self.trace(1, [list("ababa")]), (5, list("ababa")))
        self.assertEqual(self.trace(2, [list("abc"), [], ["a"]]), (4, list("abca")))
        self.assertEqual(self.trace(3, [list("abc"), list("xca")]), (5, list("abcxa")))
        self.assertEqual(self.trace(2, [list("ab"), list("cab")]), (5, list("abcb")))
        self.assertEqual(self.trace(2, [list("ab"), list("abab")]), (2, list("ab")))
        self.assertEqual(self.trace(3, [list("abcdef")]), (6, list("abcdef")))

    def test_cycles_and_mixed_batches(self):
        rng = Random(478)
        for capacity in (2, 3, 16, 64):
            keys = [str(i) for i in range(capacity + 1)]
            cycle = (keys * 12)[:capacity + 20]
            misses, calls = self.trace(capacity, [cycle])
            self.assertEqual(misses, capacity + 20)
            self.assertEqual(len(calls), capacity + 10)
            pool = keys + ["", "a", "b", "é", "e\u0301", "a\0b", "0"] * 2
            self.trace(capacity, [rng.choices(pool, k=rng.randrange(31)) for _ in range(45)])

    def test_order_by_eviction(self):
        # Distinguish every final rank. After i new misses the key at
        # zero-based rank i still hits. After i + 1 it must miss.
        for capacity in (2, 3, 5):
            prefix = [list("abcab"), list("dacbeda"), [], list("efgaec")]
            order = []
            for ids in prefix:
                for key in ids:
                    _step(order, key, capacity)
            for i, target in enumerate(order):
                for count in (i, i + 1):
                    fresh = [str(n) for n in range(count)]
                    self.trace(capacity, prefix + [fresh, [target]])

    def test_held_slot(self):
        # Clear the public answers, then track references to distinct
        # byte strings. The protected pair c,a must release b before c.
        data = {k: ("payload/" + k).encode() for k in "abcd"}
        base = {k: getrefcount(data[k]) for k in data}

        def held():
            return {k for k in data if getrefcount(data[k]) > base[k]}

        def evaluate(key):
            if key in ("c", "d"):
                self.assertEqual(held(), {"a"})
            return data[key]

        stream = run(evaluate, [list("ab"), list("ca"), ["d"]], 2)
        for wanted in ("ab", "ca", "ad"):
            next(stream).clear()
            self.assertEqual(held(), set(wanted))

    def test_release_at_yield(self):
        current = list("abc")
        stream = run(_value, map(lambda _: current, range(2)), 2)
        before = getrefcount(current)
        out = next(stream)
        self.assertEqual(getrefcount(current), before)
        other = []
        self.assertEqual(getrefcount(out), getrefcount(other))


if __name__ == "__main__":
    unittest.main()
