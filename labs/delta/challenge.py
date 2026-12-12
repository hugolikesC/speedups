"""Compare exact JLD1 encoders on independently maintained event histories."""

from random import Random
from statistics import median
from sys import version
from time import perf_counter_ns

if __package__:
    from . import version_log as log
else:
    import version_log as log


def frame(a, b, k):
    """Encode an already verified prefix length using the original wire format."""
    head = log._HEADER.pack(log._MAGIC, k, a._digest, b._digest)
    if k == b._count:
        return head
    if k + 1 == b._count:
        return head + b._line
    lines = b._tail(k)
    lines.insert(0, head)
    return b"".join(lines)


def unchanged(old, new):
    if new._parent is old or new is old:
        return old._count
    if old._parent is new:
        return new._count
    return log.shared(old, new)


class Pair:
    """One exact prefix result for a stream of immutable cursor pairs."""

    def __init__(self):
        self.last = None

    def _common(self, a, b):
        if self.last is None:
            return log.common(a, b)
        x, y, k = self.last
        if a._parent is x and b._parent is y:
            # An old mismatch survives. Otherwise the shorter prefix
            # grows by one, so exactly one new comparison is needed.
            if k < x._count and k < y._count:
                return k
            if x._count == y._count:
                return k + (a._line == b._line)
            short, peer = (a, y) if x._count < y._count else (b, x)
            if peer._count != k + 1:
                peer = peer.prefix(k + 1)
            return k + (short._line == peer._line)
        n = min(a._count, b._count)
        s = unchanged(x, a)
        if s <= k and n - s > 64:
            return log.common(a, b)
        t = min(s, unchanged(y, b))
        if t > k:
            return k  # Both sides still contain the old mismatch.
        if n == t:
            return n
        if n - t > 64:
            return log.common(a, b)
        # First t lines agree. Walk the short remainder backwards,
        # remembering the earliest mismatch, stopping at shared ancestry.
        left, right = a.prefix(n), b.prefix(n)
        first = n
        while left._count > t and left is not right:
            if left._line != right._line:
                first = left._count - 1
            left, right = left._parent, right._parent
        return first

    def diff(self, a, b):
        if a is b or b._parent is a:
            return log.diff(a, b)
        k = self._common(a, b)
        self.last = a, b, k
        return frame(a, b, k)


class Rows:
    """Optimized flat alternative. Repair just the two changed suffixes."""

    def __init__(self):
        self.a = self.b = log.ROOT
        self.x, self.y, self.k = [], [], 0

    @staticmethod
    def update(rows, old, new):
        if new._parent is old:
            rows.append(new._line)
            return len(rows) - 1
        if new is old:
            return len(rows)
        k = log.shared(old, new)
        rows[k:] = new._tail(k)
        return k

    def diff(self, a, b):
        if a is b or b._parent is a:
            return log.diff(a, b)
        k = min(self.k, self.update(self.x, self.a, a), self.update(self.y, self.b, b))
        self.a, self.b = a, b
        n = min(len(self.x), len(self.y))
        if k == 0:
            xs = self.x if n == len(self.x) else self.x[:n]
            ys = self.y if n == len(self.y) else self.y[:n]
            if xs == ys:
                k = n
        while k < n and self.x[k] == self.y[k]:
            k += 1
        self.k = k
        return frame(a, b, k)


def stream(mode, raw, readings):
    """Compare a delayed local feed with the corresponding confirmed series."""
    if mode == "switch":
        # Two independently loaded feeds, one comparison cache.
        feeds = [stream("lag", raw, readings[j::2]) for j in range(2)]
        yield next(feeds[0])
        next(feeds[1])
        for i in range(len(readings)):
            yield next(feeds[i % 2])
        return
    a = b = log.load(raw)
    if mode != "direct":
        a = log.load(raw)
    yield a, b
    for i, record in enumerate(readings):
        if mode == "direct":
            a = b
        elif i:
            if mode == "repair" and i > 1 and (i - 2) % 5 == 0:
                a = a.prefix(len(a) - 1).append(readings[i - 2])
            previous = readings[i - 1]
            if mode == "repair" and (i - 1) % 5 == 0:
                previous = dict(previous, watts=None)
            a = a.append(previous)
        b = b.append(record)
        yield a, b


METHODS = {"original": lambda: log.diff, "rows": lambda: Rows().diff,
           "pair": lambda: Pair().diff}


def verify(pairs):
    methods = [make() for make in METHODS.values()]
    total = 0
    for a, b in pairs:
        old, new = a.dump().splitlines(True), b.dump().splitlines(True)
        n = next((i for i, (x, y) in enumerate(zip(old, new)) if x != y),
                 min(len(old), len(new)))
        frames = [diff(a, b) for diff in methods]
        wire = frames[0]
        assert all(p == wire for p in frames)
        assert int.from_bytes(wire[4:12], "big") == n and wire[76:] == b"".join(new[n:])
        assert log.restore(a, wire, max_bytes=b.byte_size).dump() == b"".join(new)
        total += len(wire)
    return total


def benchmark(mode, raw, records):
    def live(make):
        diff = make()
        for a, b in stream(mode, raw, records):
            log.restore(a, diff(a, b))

    initial, *pairs = stream(mode, raw, records)
    total = verify([initial, *pairs])
    print(f"\n{mode}   {len(pairs)} updates + initial comparison   {total} bytes")
    print("method       full ms    first us   warm ms")
    samples = {name: [] for name in METHODS}
    rng = Random(283)
    order = list(METHODS)
    for trial in range(6):
        rng.shuffle(order)
        for name in order:
            make = METHODS[name]
            start = perf_counter_ns()
            live(make)
            elapsed = perf_counter_ns() - start
            start = perf_counter_ns()
            encode = make()
            encode(*initial)
            mid = perf_counter_ns()
            for a, b in pairs:
                encode(a, b)
            end = perf_counter_ns()
            del encode
            if trial:
                samples[name].append((elapsed / 1e6, (mid-start) / 1e3, (end-mid) / 1e6))
    for name, times in samples.items():
        print(f"{name:<10}", *(f"{median(x):10.4f}" for x in zip(*times)))


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    rng = Random(823)
    events = [{"minute": i, "station": "Côte", "watts": rng.randrange(180, 950)}
              for i in range(1152)]
    raw = log.ROOT.extend(events[:1024]).dump()
    # Adversarial switches across unrelated objects, rewinds, equal-content
    # copies, and values which compare equal in Python yet encode differently.
    a = log.ROOT.extend(events[:128])
    b = log.load(a.dump())
    pool = [log.ROOT, a, b, b.prefix(64), b.prefix(63), a.prefix(12)]
    pool += [x.append({"v": v}) for x in (a, b) for v in (True, 1, 1.0, -0.0, 0.0)]
    verify((rng.choice(pool), rng.choice(pool)) for _ in range(256))
    # Grow both sides with either sign of lag, across an actual mismatch.
    other = b.prefix(110).append({"changed": True}).extend(events[111:128])
    for lag in (-7, 0, 7):
        verify((a.prefix(i), other.prefix(i + lag)) for i in range(90, 121))
    print(f"Python {version.split()[0]}   {len(raw)} initial bytes   median of 5 shuffled rounds")
    for mode in ("repair", "lag", "direct", "switch"):
        benchmark(mode, raw, events[1024:])


if __name__ == "__main__":
    main()
