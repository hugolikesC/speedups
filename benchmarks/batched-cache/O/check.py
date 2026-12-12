"""Check request order, LRU boundaries and empirical allocation accounting."""

import csv
from pathlib import Path
from random import Random
import sys

if __package__:
    from .bench import POLICIES, designs, empty_value
else:
    from bench import POLICIES, designs, empty_value


class Feed:
    """Permit exactly one source read per externally supplied list."""
    waiting = object()
    slot = waiting

    def __iter__(self):
        return self

    def __next__(self):
        value, self.slot = self.slot, self.waiting
        assert value is not self.waiting, "prefetched a batch"
        if value is None:
            raise StopIteration
        return value


def value(key):
    return (None, key.encode(), -len(key), "text/" + key)[len(key) % 4]


def advance(keys, live, limit, scratch):
    """List-based oracle for the miss sequence and surviving request order."""
    seen = set(live)
    calls = []
    for key in keys:
        if key in live:
            live.remove(key)
        else:
            if not scratch or key not in seen:
                calls.append(key)
            if len(live) == limit:
                live.pop(0)
        live.append(key)
        seen.add(key)
    return calls


def batches(name, policy, limit, source):
    calls, live, work, previous = [], [], [], []
    feed = Feed()

    def counted(key):
        calls.append(key)
        return value(key)

    stream = policy(counted, feed, limit)
    for batch in source:
        planned = advance(batch, live, limit, name == "scratch")
        work[:] = batch
        before = sys.getrefcount(work)
        feed.slot = work
        result = next(stream)
        assert work == batch and sys.getrefcount(work) == before
        assert calls == planned
        calls.clear()
        assert type(result) is list and len(result) == len(batch)
        assert all(type(a) is type(value(b)) and a == value(b) for a, b in zip(result, batch))
        assert all(result is not old and old == ["caller"] for old in previous)
        # Hold and edit each result while reusing the same source list.
        work.clear()
        result[:] = ["caller"]
        previous.append(result)
    feed.slot = None
    end = object()
    assert next(stream, end) is end


def boundaries(policy, limit):
    # A disjoint suffix of single misses reveals the survivors in eviction order.
    pool = [f"code-{i:06d}" for i in range(3 * limit + 2)]
    pattern = [list(range(limit)), [], list(range(0, limit, 2)) + [0],
               [limit, limit + 1, 0, limit], []]
    pattern.extend([[2 * limit + i + 2] for i in range(limit)])
    data = [[pool[i] for i in block] for block in pattern]

    def refs():
        return [sys.getrefcount(x) for x in pool]

    initial = refs()
    stream = policy(empty_value, iter(data), limit)
    live = []
    for block in pattern:
        advance(block, live, limit, False)
        assert next(stream) == [None] * len(block)
        resident = {i for i, (new, old) in enumerate(zip(refs(), initial)) if new > old}
        assert resident == set(live)
    end = object()
    assert next(stream, end) is end
    assert refs() == initial


def accounting(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    expected = [(*design, policy) for design in designs() for policy, _ in POLICIES]
    assert len(rows) == len(expected)
    for row, design in zip(rows, expected):
        k, primed, n, d, policy = design
        r = {key: int(v) for key, v in row.items() if key != "policy"}
        assert (r["K"], r["primed"], r["N"], r["D"], row["policy"]) == design
        scratch = policy == "scratch"
        calls = d if scratch or d <= k else n
        resident = k if primed else min(k, d)
        unit = r["answer_B"]
        assert unit >= 2048 and r["calls"] == calls
        assert (r["scratch_dict_B"] > 0) == scratch
        assert r["scratch_ids"] == (d + primed * k if scratch else 0)
        assert r["scratch_only_answers_B"] == (primed * min(k, d) * unit if scratch else 0)
        assert r["cached_answers_B"] == resident * unit
        assert r["output_only_answers_B"] == (calls - min(k, d)) * unit
        assert r["bytes_drop_B"] == r["none_drop_B"] + r["cached_answers_B"]
        assert r["bytes_yield_B"] == r["bytes_drop_B"] + r["list_B"] + r["output_only_answers_B"]
        assert r["none_yield_B"] == r["none_drop_B"] + r["list_B"]
        assert r["bytes_peak_B"] >= r["bytes_yield_B"]
        assert r["none_peak_B"] >= r["none_yield_B"]
    return len(rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    rng = Random(2391)
    ids = ["", "x", "Ø", "雪", "a\0b", "large key" * 128] + [f"tag-{i}" for i in range(94)]
    tests = [[], ["x", "x", "", "a\0b"], [], ids + ids[::-1]]
    tests += [rng.choices(ids, k=rng.randrange(120)) for _ in range(25)]
    for policy_name, method in POLICIES:
        for capacity in (1, 2, 16, 64):
            batches(policy_name, method, capacity, tests)
            boundaries(method, capacity)
            assert list(method(value, iter([]), capacity)) == []
    stats = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("results.csv")
    verified = accounting(stats)
    print("All policy checks passed. Verified allocation rows", verified)
