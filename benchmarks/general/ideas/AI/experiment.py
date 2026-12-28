"""Bounded reuse of one pure stage in an ordered pipeline."""

from random import Random


class Reuse:
    """Wrap a fixed prepare(key). Keys are nonnegative bounded integer IDs."""

    __slots__ = ("prepare", "recent", "older", "credit", "pause", "watch", "anchor")

    def __init__(self, prepare, mode="watch"):
        self.prepare = prepare
        self.recent = [(-1, None)] * 8
        self.older = [(-1, None)] * 8
        self.credit = 4
        self.pause = 0 if mode == "always" else 16
        self.watch = mode == "watch"
        self.anchor = None

    def __call__(self, key):
        credit = self.credit
        if credit < 0:
            # The last insertion is still resident. A repeat wakes the table
            # but earns no extra credit, paying for the shortened pause.
            if self.watch and key == self.anchor[0]:
                self.credit = 0
                return self.anchor[1]
            self.credit = credit + 1
            return self.prepare(key)

        slot = key & 7
        newest = self.recent[slot]
        match = newest
        if match[0] != key:
            match = self.older[slot]
            if match[0] != key:
                value = self.prepare(key)
                self.older[slot] = newest
                self.recent[slot] = self.anchor = (key, value)
                self.credit = credit - 1 if credit else -self.pause
                return value

        self.credit = min(4, credit + 1)
        return match[1]


def render(requests, prepare, finish):
    """Direct baseline. Pass Reuse(prepare) for the adaptive version."""
    return [finish(prepare(key), context) for key, context in requests]


def applications():
    # Fixed-size source records allow exact visit counts in the demonstration.
    draw = Random(1).random
    advances = tuple(3 + i % 9 for i in range(256))
    labels = tuple(bytes(32 + int(95 * draw()) for _ in range(64)) for _ in range(544))
    assert len(set(labels)) == 544

    def width(k):
        return sum(advances[c] for c in labels[k])

    def cursor(w, x):
        return x + w

    yield "layout", width, cursor, 64

    windows = tuple(tuple(int(401 * draw()) - 200 for _ in range(128)) for _ in range(544))
    assert len(set(windows)) == 544

    def moments(k):
        s = q = 0
        for sample in windows[k]:
            s += sample
            q += sample * sample
        return s, q

    def deviation(pair, reading):
        s, q = pair
        delta = 128 * reading - s
        return delta, delta * delta > 9 * (128 * q - s * s)

    yield "telemetry", moments, deviation, 128

    prices = tuple(tuple((1 + (k * 103 + j * 47 + k * j) % 1009, j)
                         for j in range(32)) for k in range(544))
    assert len(set(prices)) == 544

    def cheapest(k):
        return min(prices[k])

    def order(offer, quantity):
        price, vendor = offer
        return vendor, price * quantity

    yield "purchasing", cheapest, order, 32


class _CountedSlots(list):
    """Demo instrumentation only. Every slot read triggers one key comparison."""
    reads = writes = 0

    def __getitem__(self, slot):
        self.reads += 1
        return super().__getitem__(slot)

    def __setitem__(self, slot, entry):
        self.writes += 1
        super().__setitem__(slot, entry)


def compare(name, prepare, finish, visits, phases):
    calls = 0

    def counted(key):
        nonlocal calls
        calls += 1
        return prepare(key)

    modes = ("always", "sleep", "watch")
    caches = [Reuse(counted, mode) for mode in modes]
    for cache in caches:
        cache.recent = _CountedSlots(cache.recent)
        cache.older = _CountedSlots(cache.older)

    for phase, keys in phases:
        requests = [(key, i + 1) for i, key in enumerate(keys)]
        n = len(requests)
        calls = 0
        expected = render(requests, counted, finish)
        assert calls == len(expected) == n
        print(name, phase, "direct", n, calls, calls * visits, 0, 0, 0, 0, 0, 0, 0, 0)
        for mode, cache in zip(modes, caches):
            a, b = cache.recent, cache.older
            calls = a.reads = b.reads = a.writes = b.writes = 0
            actual = render(requests, cache, finish)
            assert actual == expected, (name, phase, mode)
            probes, misses = a.reads, a.writes
            hits = n - calls
            wakes = hits - (probes - misses)
            watches = n - probes if cache.watch else 0
            assert 0 <= wakes <= watches and misses == b.writes
            if mode != "always":
                assert misses <= hits + 4 + (n + 16) // 17
            retained = sum(k >= 0 for k, _ in a + b)
            print(name, phase, mode, n, calls, calls * visits, probes, hits,
                  a.reads + b.reads, watches, wakes, misses, a.writes + b.writes, retained)


def main():
    print("application phase mode N calls visits probes hits slot_reads watches wakes inserts writes live")
    phases = [("hot", [0, 1, 8, 9] * 128),
              ("unique", range(32, 544)),
              ("new-hot", [2, 3, 10, 11, 4, 12, 2, 3] * 64)]
    for application in applications():
        compare(*application, phases)

    # Separate cold starts. Collisions, periodic bypass alignment and cheap hits.
    def identity(x):
        return x

    def add(x, y):
        return x + y

    trap = list(range(1, 5))
    for key in range(5, 35):
        trap.extend([key] + [0] * 16)
    for label, keys in (("conflict", [0, 8, 16] * 170),
                        ("blind", trap), ("cheap", [1] * 512)):
        compare("identity", identity, add, 0, [(label, keys)])


if __name__ == "__main__":
    main()
