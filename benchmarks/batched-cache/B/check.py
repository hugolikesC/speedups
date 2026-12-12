"""Check ordered values, exact miss traces and LRU eviction sequences."""

from collections import OrderedDict
from itertools import product
from random import Random
import sys

from candidate import run


def value(key):
    # Equal outputs for different keys and falsey results are intentional.
    return (None, 0, b"", "", -3, key.encode(), key.upper())[sum(map(ord, key)) % 7]


def audit(batches, capacity):
    """Use ordinary LRU for survivors and a separate set for allowed hits."""
    calls = []
    scratch = []
    history = []
    expected = []
    resident = OrderedDict()
    step = 0

    def source():
        for i, requests in enumerate(batches):
            assert i == step
            scratch[:] = requests
            yield scratch
            assert step == i + 1

    def evaluate(key):
        calls.append(key)
        return value(key)

    stream = iter(run(evaluate, source(), capacity))
    for requests in batches:
        seen = set(resident)
        misses = []
        for key in requests:
            if key not in seen:
                misses.append(key)
                seen.add(key)
            resident[key] = None
            resident.move_to_end(key)
            if len(resident) > capacity:
                resident.popitem(last=False)

        row = next(stream)
        assert type(row) is list and row is not scratch
        assert scratch == requests and calls == misses
        calls.clear()
        scratch.clear()
        want = [value(key) for key in requests]
        assert row == want and all(type(a) is type(b) for a, b in zip(row, want))
        if step % 3 == 0:
            row[:] = want[:] = ["caller edit"]
        history.append(row)
        expected.append(want)
        step += 1

    end = object()
    assert next(stream, end) is end and not calls
    assert len({id(row) for row in history}) == len(history)
    assert history == expected


def main():
    keys = ["", "a", "b", "c", "d", "e", "f", "é", "水"]
    # Cover a repeated full cache, a hot subset, a miss on the very last
    # lookup and a return to short batches with untouched survivors.
    audit([list("abcd"), list("abcd"), ["a"] * 8 + ["d"],
           ["a"] * 8 + ["e"], ["e"] * 12, [], list("bf"), keys], 4)
    audit([list("abcabc"), ["a"], ["c"], ["b"]], 2)
    journal = [[], list("abbc"), list("daabecb"), [], ["d", "", "d", "水"],
               list("faebbb"), ["é"] * 20, keys[::-1]]
    # Probe the previous cache after each possible number of fresh insertions.
    # This distinguishes identical resident sets with different recency orders.
    for capacity in range(1, 6):
        for stop in range(len(journal) + 1):
            for insertions in range(capacity + 1):
                extra = [f"new{i}" for i in range(insertions)]
                audit(journal[:stop] + [extra, keys], capacity)

    rng = Random(831)
    for capacity in (1, 2, 3, 7, 16, 64):
        audit([], capacity)
        pool = [str(i) for i in range(3 * capacity)] + keys
        batches = []
        for _ in range(100):
            n = rng.choice([0, 1, 2, capacity, capacity + 1, 4 * capacity])
            batch = rng.choices(pool, k=n)
            batches.extend([batch, batch.copy(), list(reversed(batch))])
        audit(batches, capacity)
        audit([pool, [pool[0]] * 513, [], pool], capacity)
    print("OK. Ordered outputs, minimum calls, input reuse and LRU probes passed.")


def exhaustive():
    count = 0
    for capacity in (1, 2, 3):
        fill = list("abc")[:capacity]
        for start in ([], fill, fill * 3, ["b"] * (2 * capacity + 1)):
            for size in range(8):
                for word in product("abc", repeat=size):
                    for j in range(capacity):
                        audit([start, list(word), list("xyz")[:j], list("abcxyz")],
                              capacity)
                        count += 1
    print("OK.", count, "small streams passed.")


if __name__ == "__main__":
    main()
    if "--exhaustive" in sys.argv[1:]:
        exhaustive()
