"""Memoize pure per-block work without reading, copying or retaining key bytes."""

from collections import Counter
from functools import lru_cache
from struct import iter_unpack, pack
from weakref import ref


def _empty():
    return None


class _Slot:
    __slots__ = ("live", "ghost", "value", "hot")

    def __init__(self):
        self.live = self.ghost = _empty
        self.value = None
        self.hot = False


class Memo:
    """One pure function on stable immutable views. The hint only routes probes."""

    def __init__(self, fn, slots=8, minimum=64, window=32, protect=True):
        self.fn = fn
        self.table = [_Slot() for _ in range(slots)]
        self.minimum = minimum
        self.window = window
        self.protect = protect
        self.wait = self.streak = 0
        self.event = None  # Last decision, for the demonstration.

    def __call__(self, hint, view):
        if len(view) < self.minimum:
            self.event = "tiny"
            return self.fn(view)
        slot = self.table[hint % len(self.table)]
        owner = slot.live()
        if owner is view:
            self.wait = self.streak = 0
            slot.hot = self.protect
            slot.ghost = _empty
            self.event = "hit"
            return slot.value

        # Suspend admissions, keeping previously earned hits available.
        if self.wait:
            self.wait -= 1
            self.event = "skip"
            return self.fn(view)

        value = self.fn(view)
        if self.window:
            self.streak += 1
            if self.streak == self.window:
                self.wait = 3 * self.window
                self.streak = 0

        if owner is None:
            slot.live, slot.value = ref(view), value
            slot.ghost, slot.hot = _empty, False
            self.event = "fill"
        elif slot.ghost() is not view:
            slot.ghost = ref(view)
            self.event = "stage"
        elif slot.hot:
            slot.ghost, slot.hot = _empty, False
            self.event = "veto"
        else:
            slot.live, slot.value = slot.ghost, value
            slot.ghost = _empty
            self.event = "replace"
        return value


def direct(fn, batches):
    return tuple(tuple(fn(view) for _, view in batch) for batch in batches)


def mean_gray(view):
    return sum(view) // len(view)


def line_breaks(view):
    return sum(b == 10 for b in view)


def net_cents(view):
    return sum(x for x, in iter_unpack("<i", view))


def pages(fn, count, size=1024):
    """Make persistent views on a single already-loaded buffer."""
    def block(i):
        if fn is mean_gray:
            return bytes((17 * i + j // 32 + j % 32) % 256 for j in range(size))
        if fn is line_breaks:
            line = (f"row {i} " + "x" * (i % 39) + "\n").encode("ascii")
            return (line * (size // len(line) + 1))[:size]
        return b"".join(pack("<i", (i * 37 + j * 47) % 997 - 410)
                        for j in range(size // 4))

    data = memoryview(b"".join(block(i) for i in range(count)))
    return tuple(data[i:i + size] for i in range(0, len(data), size))


def browse(fn, rounds, repeats):
    data = pages(fn, 8 * (rounds + 1))
    hot = tuple(enumerate(data[:8]))
    yield hot
    for j in range(1, rounds + 1):
        yield tuple((i, data[i]) for i in range(8 * j, 8 * j + 8))
        for k in range(repeats):
            yield hot[k:] + hot[:k]


def revisions():
    data = pages(net_cents, 16)
    current = list(data[:8])
    yield tuple(enumerate(current))
    yield tuple(enumerate(current))
    for i in range(8):
        current[i] = data[i + 8]
        for _ in range(6):
            yield tuple(enumerate(current))


def cases():
    yield "document", line_breaks, tuple(browse(line_breaks, 12, 1))
    yield "image", mean_gray, tuple(browse(mean_gray, 8, 4))
    yield "ledger", net_cents, tuple(revisions())
    data = pages(mean_gray, 256)
    a = (0, data[0])
    pairs = ((a, a),) + tuple(((8 * i, data[i]), (8 * i, data[i]), a)
                              for i in range(1, 17))
    yield "pairs", mean_gray, pairs
    yield "conflict", mean_gray, ((a, a),) + (((8, data[1]), (16, data[2])),) * 64
    yield "scan", mean_gray, (tuple(enumerate(data)),)
    yield "rewrap", mean_gray, tuple(tuple((i, data[i][:]) for i in range(8))
                                     for _ in range(32))
    yield "old-hot", mean_gray, (tuple(enumerate(data[:32])), (a,) * 96)
    yield "new-hot", mean_gray, (tuple(enumerate(data[:32])), ((32, data[32]),) * 96)
    yield "small", mean_gray, (tuple(enumerate(pages(mean_gray, 8, 32))),) * 8


class Meter:
    def __init__(self, fn):
        self.fn, self.calls, self.size = fn, 0, 0

    def __call__(self, view):
        self.calls += 1
        self.size += len(view)
        return self.fn(view)


def compare(fn, batches, **options):
    plain = Meter(fn)
    expected = direct(plain, batches)
    work = Meter(fn)
    memo = Memo(work, **options)
    counts = Counter()

    def query(hint, view):
        value = memo(hint, view)
        counts[memo.event] += 1
        return value

    actual = tuple(tuple(query(*item) for item in batch) for batch in batches)
    assert actual == expected
    assert sum(counts.values()) == plain.calls == work.calls + counts["hit"]
    assert counts["veto"] + counts["replace"] <= counts["stage"]
    assert counts["veto"] <= counts["hit"]
    misses = work.calls - counts["tiny"]
    maintained = misses - counts["skip"]
    if memo.window:
        assert 4 * maintained <= misses + 3 * memo.window * (counts["hit"] + 1)
    return plain, work, counts


def content(fn, batches, copy):
    """Conventional content LRU, optionally materializing every key."""
    work = Meter(fn)
    cached = lru_cache(maxsize=8)(work)
    key_bytes = 0

    def query(view):
        nonlocal key_bytes
        if copy:
            view = view.tobytes()
            key_bytes += len(view)
        return cached(view)

    result = direct(query, batches)
    assert result == direct(fn, batches)
    return work.calls, key_bytes


def main():
    print("case direct memo direct_B memo_B view_lru copy_lru copied_B "
          "tiny skip hit fill stage veto replace")
    for name, fn, batches in cases():
        plain, work, counts = compare(fn, batches)
        view_calls, _ = content(fn, batches, False)
        copy_calls, copied = content(fn, batches, True)
        assert copied == plain.size
        print(name, plain.calls, work.calls, plain.size, work.size,
              view_calls, copy_calls, copied, *(counts[k] for k in
              ("tiny", "skip", "hit", "fill", "stage", "veto", "replace")))
        if name in ("pairs", "scan", "new-hot"):
            change = {"protect": False} if name == "pairs" else {"window": 0}
            _, alt, events = compare(fn, batches, **change)
            print("  ablation", name, alt.calls, dict(events))
        if name == "conflict":
            folded = tuple(tuple((i ^ (i >> 3), v) for i, v in batch)
                           for batch in batches)
            _, alt, events = compare(fn, folded)
            print("  folded hints", name, alt.calls, dict(events))


if __name__ == "__main__":
    main()
