"""Self-tests for the probe. The broken caches deliberately violate LRU."""
from collections import OrderedDict
from functools import partial
from itertools import permutations
import unittest

if __package__:
    from .probe import _continuations, audit
else:
    from probe import _continuations, audit


def strict(evaluate, batches, max_entries):
    """Compulsory admission and eviction in request order."""
    cache = OrderedDict()

    def process(ids):
        out = []
        for q in ids:
            if q in cache:
                cache.move_to_end(q)
            else:
                if len(cache) == max_entries:
                    cache.popitem(last=False)
                cache[q] = evaluate(q)
            out.append(cache[q])
        return out

    return map(process, batches)


def batched(evaluate, batches, max_entries, *, fault=None):
    """Allow scratch within each batch and evaluate cold keys in reverse order."""
    cache, previous = {}, None

    def process(ids):
        nonlocal cache, previous
        if fault == "reuse":
            if ids is previous:
                cache.clear()
            previous = ids
        values = cache.copy()
        for q in reversed(ids):
            if q not in values:
                ask = q
                if fault == "wrong key" and q.rstrip("\x00") in ids:
                    # Same number of calls. Empty and NUL both return None here.
                    ask = q.rstrip("\x00")
                values[q] = evaluate(ask)
        out = [values[q] for q in ids]
        # Increasing last-occurrence order, preceded by untouched survivors.
        recent = list(reversed(dict.fromkeys(reversed(ids))))
        untouched = [q for q in cache if q not in recent]
        order = untouched + recent
        if fault == "ignore hits":
            order = list(cache) + [q for q in recent if q not in cache]
        if fault == "first occurrence":
            order = untouched + list(dict.fromkeys(ids))
        if fault == "permutation" and len(ids) == max_entries and set(ids) == cache.keys():
            order = list(cache)
        if fault == "short batch" and 0 < len(ids) < max_entries:
            order = recent
        if fault == "overload" and len(recent) > max_entries:
            order = recent[:max_entries]
        if fault == "clear on empty" and not ids:
            order = []
        if fault == "bulk" and 1 < len(ids) < max_entries == len(untouched):
            order = untouched[::-1] + recent
        if fault == "middle" and len(recent) == max_entries > 32:
            order[31], order[32] = order[32], order[31]
        limit = max_entries + (fault == "extra entry")
        keep = order[-limit:]
        if (fault == "split" and len(cache) == max_entries < len(recent)
                and cache.keys().isdisjoint(recent)):
            keep.append(next(reversed(cache)))  # An extra hit from the previous batch.
        cache = {q: values[q] for q in keep}
        return out

    return map(process, batches)


def prefetch(evaluate, batches, max_entries):
    return strict(evaluate, list(batches), max_entries)


def alias(evaluate, batches, max_entries):
    reused = []
    for out in strict(evaluate, batches, max_entries):
        reused[:] = out
        yield reused


def changes_history(evaluate, batches, max_entries):
    for out in strict(evaluate, batches, max_entries):
        yield out
        out.append(0)


def wrong_type(evaluate, batches, max_entries):
    for out in strict(evaluate, batches, max_entries):
        yield [False if x == 0 else x for x in out]


class Checks(unittest.TestCase):
    def test_valid_tracks(self):
        first, second = audit(strict), audit(batched)
        self.assertTrue(first["ok"] and second["ok"])
        self.assertGreater(first["calls"], second["calls"])
        self.assertEqual(first["runs"], second["runs"])

    def test_four_slot_hypotheses(self):
        # All 206 ordered subsets of zero to four IDs drawn from five seen IDs.
        seen = tuple("abcde")
        states = [p for size in range(5) for p in permutations(seen, size)]

        def consistent(prior, probes):
            for _, _, steps in probes:
                state = OrderedDict.fromkeys(prior)
                for step in steps[:-1]:
                    for q in step.ids:  # Every insertion here is fresh.
                        state[q] = None
                        if len(state) > 4:
                            state.popitem(last=False)
                target = steps[-1]
                if (target.ids[0] not in state) != bool(target.missing):
                    return False
            return True

        for order in states:
            probes = list(_continuations(4, order, seen))
            self.assertEqual([p for p in states if consistent(p, probes)], [order])

    def test_hidden_cache_faults(self):
        for fault in ("extra entry", "ignore hits", "first occurrence", "permutation",
                      "short batch", "overload", "clear on empty"):
            with self.subTest(fault=fault), self.assertRaisesRegex(AssertionError, "calls"):
                audit(partial(batched, fault=fault))

    def test_split_and_deep_rank(self):
        with self.assertRaisesRegex(AssertionError, "split prefix 2.*observed 0"):
            audit(partial(batched, fault="split"))
        with self.assertRaisesRegex(AssertionError, "grouped.*calls"):
            audit(partial(batched, fault="bulk"))
        with self.assertRaisesRegex(AssertionError, "with caller edits.*calls"):
            audit(partial(batched, fault="reuse"))
        # Every ID is right. Only two interior positions in a large cache differ.
        with self.assertRaisesRegex(AssertionError, "K=64.*rank 31.*observed 0"):
            audit(partial(batched, fault="middle"))

    def test_equal_values_wrong_id(self):
        calls = []
        values = list(batched(calls.append, [["", "\x00"]], 2, fault="wrong key"))
        self.assertEqual(values, [[None, None]])
        self.assertEqual(calls, ["", ""])  # Two calls, but neither asks for NUL.
        with self.assertRaisesRegex(AssertionError, "missing first evaluations"):
            audit(partial(batched, fault="wrong key"))

    def test_iterator_and_output_faults(self):
        for fn, why in ((prefetch, "before yielding"), (alias, "fresh plain"),
                        (changes_history, "earlier output"), (wrong_type, "wrong output type")):
            with self.subTest(fn=fn.__name__), self.assertRaisesRegex(AssertionError, why):
                audit(fn)


if __name__ == "__main__":
    unittest.main()
