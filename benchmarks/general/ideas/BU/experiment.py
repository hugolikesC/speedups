"""Bounded incremental aggregation for immutable, indexed sources."""

from functools import lru_cache


class _Entry:
    __slots__ = "owner", "pending", "left", "right", "value"

    def __init__(self):
        self.owner = self.pending = -1


class Windows:
    """The caller supplies a fixed sequence of sources and an additive scan."""

    def __init__(self, sources, scan, capacity, minimum, extra=0, protect=True):
        if capacity < 1 or minimum < 1 or extra < 0:
            raise ValueError("invalid cache size or scan thresholds")
        self.sources, self.scan = sources, scan
        self.minimum, self.extra, self.protect = minimum, extra, protect
        self.slots = [_Entry() for _ in range(capacity)]

    def query(self, owner, left, right):
        data, scan = self.sources[owner], self.scan
        width = right - left
        if width < self.minimum:
            return scan(data, left, right)
        slot = self.slots[owner % len(self.slots)]
        if slot.owner == owner:
            dl = left - slot.left
            dr = right - slot.right
            if not (dl or dr):
                return slot.value
            saved = width - abs(dl) - abs(dr)
            if saved >= self.minimum + (self.extra if dl and dr else 0):
                value = slot.value
                if dl > 0:
                    value -= scan(data, slot.left, left)
                elif dl < 0:
                    value += scan(data, left, slot.left)
                if dr > 0:
                    value += scan(data, slot.right, right)
                elif dr < 0:
                    value -= scan(data, right, slot.right)
            else:
                value = scan(data, left, right)
        else:
            value = scan(data, left, right)
            if slot.owner != -1 and slot.pending != owner and self.protect:
                slot.pending = owner
                return value
            slot.owner, slot.pending = owner, -1
        slot.left, slot.right, slot.value = left, right, value
        return value


def direct(sources, scan, queries):
    return [scan(sources[k], a, b) for k, a, b in queries]


def newlines(data, a, b):
    return data.count(b"\n", a, b)


def sample_sum(view, a, b):
    return sum(view[a:b])


def net_cents(orders, a, b):
    total = 0
    for i in range(a, b):
        units, cents, credit = orders[i]
        total += units * cents - credit
    return total


class Meter:
    """Count arguments submitted to a scan, outside the reusable method."""

    def __init__(self, scan):
        self.scan = scan
        self.calls = self.items = 0

    def __call__(self, source, a, b):
        self.calls += 1
        self.items += b - a
        return self.scan(source, a, b)


def compare(name, sources, scan, queries, minimum, extra=0, protect=True):
    plain, measured = Meter(scan), Meter(scan)
    expected = direct(sources, plain, queries)
    cached = Windows(sources, measured, 4, minimum, extra, protect)
    probes = exact = delta = refresh = pending = admits = evicts = 0
    answers = []
    for k, a, b in queries:
        slot = cached.slots[k % 4]
        old, calls, items = slot.owner, measured.calls, measured.items
        answers.append(cached.query(k, a, b))
        if b - a < minimum:
            continue
        probes += 1
        if old != slot.owner:
            admits += 1
            evicts += old != -1
        elif slot.owner != k:
            pending += 1
        elif calls == measured.calls:
            exact += 1
        elif measured.items - items < b - a:
            delta += 1
        else:
            refresh += 1
    assert answers == expected
    assert probes == exact + delta + refresh + pending + admits
    assert measured.items <= plain.items
    print(name, plain.calls, plain.items, measured.calls, measured.items,
          probes, exact, delta, refresh, pending, admits, evicts)
    return expected


def key_comparison(name, sources, queries, expected):
    # Two exact LRU baselines for the byte counter only.
    offsets, contents = Meter(newlines), Meter(newlines)

    @lru_cache(maxsize=4)
    def at(k, a, b):
        return offsets(sources[k], a, b)

    @lru_cache(maxsize=4)
    def in_slice(payload):
        return contents(payload, 0, len(payload))

    assert all(1 < b - a < len(sources[k]) for k, a, b in queries)
    first = [at(k, a, b) for k, a, b in queries]
    second = [in_slice(sources[k][a:b]) for k, a, b in queries]
    inline = [sources[k].count(b"\n", a, b) for k, a, b in queries]
    assert first == second == inline == expected
    print(name, "offset LRU", offsets.calls, offsets.items,
          "content LRU", contents.calls, contents.items,
          "slice bytes", sum(b - a for _, a, b in queries))


def scroll(width, step):
    return [(k, t * step, t * step + width) for t in range(16) for k in range(4)]


def main():
    # Preexisting immutable sources are shared with every baseline.
    docs = tuple(bytes((i * 37 + i // 47 + 9 * k) % 127 for i in range(4608))
                 for k in range(129))
    audio = tuple(memoryview(d) for d in docs[:4])
    books = tuple(tuple((1 + i % 5, 20 + k + i, i * 3) for i in range(96))
                  for k in range(4))
    print("case direct_calls direct_items calls items probes exact delta refresh "
          "pending admits evicts")
    for tag, step in (("editor", 7), ("repeat", 0)):
        q = scroll(4096, step)
        result = compare(tag, docs, newlines, q, 256, 64)
        key_comparison(tag, docs, q, result)
    compare("audio", audio, sample_sum, scroll(512, 2), 32, 8)
    growing = [(k, 0, 64 + t) for t in range(16) for k in range(4)]
    compare("orders", books, net_cents, growing, 8)

    noisy = [(k, 0, 4096) for t in range(1, 33) for k in (0, 4 * t)]
    compare("scan", docs, newlines, noisy, 256, 64)
    compare("replace", docs, newlines, noisy, 256, 64, False)
    clash = [(k, 0, 4096) for k in (0, 4, 4, 0)] * 16
    compare("clash", docs, newlines, clash, 256, 64)
    jumps = [(0, 0, 1024), (0, 1024, 2048)] * 32
    compare("jumps", docs, newlines, jumps, 256, 64)
    for width in (14, 15, 16, 64, 256, 333, 334, 512):
        q = scroll(width, 7)
        compare(f"open-{width}", docs, newlines, q, 1)
        compare(f"gate-{width}", docs, newlines, q, 256, 64)


if __name__ == "__main__":
    main()
