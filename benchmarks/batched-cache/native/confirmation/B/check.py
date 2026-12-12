"""Compare the one-pass analysis with explicit caches on generated inputs."""

from collections import OrderedDict
from itertools import product
from random import Random

from bounds import analyze


def misses(trace, capacity):
    cache = OrderedDict()
    count = 0
    for key in trace:
        if key in cache:
            cache.move_to_end(key)
        else:
            count += 1
            cache[key] = None
            if len(cache) > capacity:
                cache.popitem(last=False)
    return count


def verify(rows, k):
    trace = []
    peak = calls = 0
    for row in rows:
        incoming = set(list(dict.fromkeys(reversed(trace)))[:k])
        group = set(row)
        peak = max(peak, len(incoming | group))
        calls += len(group - incoming)
        trace.extend(row)

    sizes = range(1, max(1, len(set(trace))) + 1)
    required = next(c for c in sizes if misses(trace, c) <= calls)
    expected = dict(peak=peak, required=required, calls=calls, lru=misses(trace, k))
    assert misses(trace, max(1, peak)) <= calls <= expected["lru"]

    def once():
        buffer = []
        for row in rows:
            buffer[:] = row
            yield buffer
            assert buffer == row
        buffer.clear()

    result = analyze(once(), k)
    assert result == expected, (rows, k, result, expected)
    assert all(type(x) is int for x in result.values())


def main():
    assert analyze([], 2) == dict(peak=0, required=1, calls=0, lru=0)
    # The miss count jumps from six to three. Four is unattainable.
    assert analyze([list("abc")] * 2, 2) == dict(peak=3, required=3, calls=4, lru=6)
    # Earlier savings at capacity two offset extra misses in the last batch.
    assert analyze([list("ab")] * 3 + [list("abcabc")], 1) == dict(
        peak=3, required=2, calls=6, lru=12)
    verify([[], [], []], 1)
    verify([list("abcdef"), [], list("ghijk")], 64)
    verify([["a\x00b", "", "é"], [], ["é", "e\u0301", "a\x00b"]], 2)
    verify([["one"] * 129, ["one"]], 10**30)

    # Every five-letter word on three IDs, with every batch partition.
    for word in product("abc", repeat=5):
        for cuts in range(16):
            rows = [[word[0]]]
            for i, key in enumerate(word[1:]):
                if cuts & (1 << i):
                    rows.append([])
                rows[-1].append(key)
            for k in (1, 2, 3, 6):
                verify(rows, k)

    rng = Random(7409)
    for _ in range(10):
        rows = [[f"id-{rng.randrange(97)}" for _ in range(rng.randrange(40))]
                for _ in range(15)]
        for k in (1, 16, 64):
            verify(rows, k)
    print("OK. Explicit LRU simulations and scratch union counts agree.")


if __name__ == "__main__":
    main()
