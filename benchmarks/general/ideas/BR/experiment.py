"""Ordered sliding queries on a fixed snapshot with an additive interval score."""

from itertools import accumulate, chain, islice, repeat, tee
from operator import sub


def direct(score, key, cuts, width):
    """Answer each window separately with a native map loop."""
    return list(map(score, repeat(key), cuts, cuts[width:]))


def coalesced(score, key, cuts, width):
    """Score each active gap once. Subtract staggered prefixes in queue order."""
    q = len(cuts) - width
    if width > q:
        # No result uses any cut strictly between the last start and first end.
        tail = cuts[width:]
        starts = chain(islice(cuts, q), tail)
        ends = chain(islice(cuts, 1, q), tail)
        width = q
    else:
        starts, ends = cuts, islice(cuts, 1, None)

    gaps = map(score, repeat(key), starts, ends)
    low, high = tee(accumulate(gaps, initial=0))
    return list(map(sub, islice(high, width, None), low))


def repeated(score, key, cuts, width):
    """All starts coincide and all ends coincide. Integer replies are immutable."""
    return [score(key, cuts[0], cuts[-1])] * (len(cuts) - width)


def choose(cuts, width, budget):
    """A constant-work decision, with budget in scan units per reply."""
    q = len(cuts) - width
    if budget is None or q == 1:
        return direct
    if cuts[0] == cuts[q - 1] and cuts[width] == cuts[-1]:
        return repeated
    if width == 1:
        return direct
    if isinstance(cuts, range):
        saved = (width - 1) * (q - 1) * cuts.step
    else:
        r = min(width, q)
        mid = r // 2
        saved = max((r - 1) * (cuts[-r] - cuts[r - 1]),
                    mid * (cuts[-1 - mid] - cuts[mid]))
    return coalesced if saved > budget * q else direct


def queued(score, key, cuts, width, budget):
    return choose(cuts, width, budget)(score, key, cuts, width)


class _Meter:
    """Test-only counter for interval calls and their input lengths."""
    def __init__(self, score):
        self.score = score
        self.calls = self.units = 0

    def __call__(self, key, left, right):
        self.calls += 1
        self.units += right - left
        return self.score(key, left, right)


def _samples():
    yield "log lines", b"get\nput\npost\n", b"\n", range(0, 160 * 1536 + 1, 1536), 32
    yield "image bands", b"\x00\x04\x00\x80\x17\xff\x01", b"\x00", range(0, 256 * 512 + 1, 512), 224
    bins = tuple(accumulate(((i * 37) % 113 for i in range(128)), initial=0))
    yield "sensor alarms", ".!.?.", "!", bins, 20
    for step in (1, 260, 261):
        yield f"step {step}", b"abc", b"a", range(0, 64 * step + 1, step), 2
    yield "disjoint", b"xxo", b"o", range(0, 96 * 64 + 1, 64), 1
    yield "one result", b"xy", b"x", range(0, 65537, 512), 128
    yield "empty bins", b"y", b"y", (0,) * 129, 16
    yield "same byte", b"x", b"x", (0,) * 32 + (1,) * 32, 32
    yield "skewed", b"xyx", b"x", (0, 0) + (65536,) * 127, 16


def demo():
    budget = 256  # Illustration in input units per answer, not a timing estimate.
    print("case | replies | direct calls/units | merged calls/units | merged +/- | selected calls/units")
    for name, pattern, key, cuts, width in _samples():
        data = pattern * (cuts[-1] // len(pattern) + 1)
        a, b, c = (_Meter(data.count) for _ in range(3))
        answers = direct(a, key, cuts, width)
        merged = coalesced(b, key, cuts, width)
        result = queued(c, key, cuts, width, budget)
        native = queued(data.count, key, cuts, width, budget)
        assert merged == result == native == answers
        q = len(cuts) - width
        r = min(q, width)
        assert a.calls == len(answers) == q and b.calls == q + r - 1
        assert b.units == cuts[-1] - cuts[0]
        assert a.units == sum(cuts[-r:]) - sum(cuts[:r])
        selected = choose(cuts, width, budget)
        if selected is coalesced:
            assert a.units - b.units > budget * q
        expected = {direct: (q, a.units), coalesced: (b.calls, b.units),
                    repeated: (1, b.units)}
        assert (c.calls, c.units) == expected[selected]
        label = {direct: "direct", coalesced: "merged", repeated: "repeat"}[selected]
        print(f"{name} | {q} | {a.calls}/{a.units} | {b.calls}/{b.units} | "
              f"{b.calls + q} | {label} {c.calls}/{c.units}")


if __name__ == "__main__":
    demo()
