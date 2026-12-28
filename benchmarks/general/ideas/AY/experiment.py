"""Bounded reuse of variable-length replies to shared immutable inputs."""

from collections import OrderedDict
from dataclasses import dataclass
from struct import pack, unpack


@dataclass
class Work:
    plans: int = 0
    steps: int = 0
    builds: int = 0
    refs: int = 0
    sliced: int = 0
    keys: int = 0
    table_ops: int = 0
    tests: int = 0
    installs: int = 0
    promotions: int = 0
    aged: int = 0
    evictions: int = 0
    slot_writes: int = 0
    updates: int = 0
    bypass: int = 0


def _resume(plan, step, prefix, n):
    last = prefix[-1] if prefix else None
    yield from prefix
    for i in range(len(prefix), n):
        last = step(plan, i, last)
        yield last


class Direct:
    def __init__(self, prepare, step, limit=96, byte_limit=128):
        self.prepare = prepare
        self.step = step
        self.limit = limit
        self.byte_limit = byte_limit
        self.work = Work()

    def _plan(self, raw):
        self.work.plans += 1
        return self.prepare(raw)

    def _build(self, plan, n, prefix=()):
        self.work.steps += n - len(prefix)
        self.work.builds += 1
        self.work.refs += n
        return tuple(_resume(plan, self.step, prefix, n))

    def _skip(self, raw, n):
        if n > self.limit or len(raw) > self.byte_limit:
            self.work.bypass += 1
            return True
        return False

    def __call__(self, raw, n):
        return self._build(self._plan(raw), n) if n else ()

    def retained(self):
        return 0, 0


class Whole(Direct):
    """Ordinary LRU of complete replies, including equal but distinct bytes."""

    def __init__(self, prepare, step, capacity=10, **limits):
        super().__init__(prepare, step, **limits)
        self.capacity = capacity
        self.data = OrderedDict()

    def __call__(self, raw, n):
        if not n or self._skip(raw, n):
            return super().__call__(raw, n)
        w = self.work
        key = raw, n
        w.keys += 1
        w.table_ops += 2  # get plus move_to_end or insertion
        result = self.data.get(key)
        if result is not None:
            self.data.move_to_end(key)
            return result
        result = super().__call__(raw, n)
        if len(self.data) == self.capacity:
            self.data.popitem(last=False)
            w.evictions += 1
            w.table_ops += 1
        self.data[key] = result
        w.installs += 1
        return result

    def retained(self):
        return len(self.data), sum(map(len, self.data.values()))


@dataclass(slots=True)
class _Entry:
    raw: bytes
    plan: object
    longest: tuple
    short: tuple = ()


class Prefix(Direct):
    """One list, oldest trial first, most recently used protected entry last."""

    def __init__(self, prepare, step, capacity=5, protected=3, spare=True, **limits):
        super().__init__(prepare, step, **limits)
        if not 0 <= protected < capacity:
            raise ValueError("reserve at least one trial slot")
        self.capacity, self.protected, self.spare = capacity, protected, spare
        self.entries = []
        self.hot = self.misses = 0

    def _lookup(self, raw):
        w, q = self.work, self.entries
        for i in range(len(q) - 1, -1, -1):
            w.tests += 1
            if q[i].raw is raw:
                self.misses = 0
                if self.protected and i < len(q) - self.hot:
                    # At capacity the oldest protected entry simply crosses
                    # the partition into probation. No owner is lost on a hit.
                    self.hot = min(self.protected, self.hot + 1)
                    w.promotions += 1
                if i != len(q) - 1:
                    q.append(q.pop(i))
                    w.slot_writes += len(q) - i
                return q[-1]
        return None

    def _install(self, entry):
        w, q = self.work, self.entries
        if self.hot:
            self.misses += 1
            if self.misses == 4 * self.capacity:
                self.hot -= 1
                self.misses = 0
                w.aged += 1
        if len(q) == self.capacity:
            q.pop(0)
            w.evictions += 1
            w.slot_writes += len(q)
        q.insert(len(q) - self.hot, entry)
        w.slot_writes += self.hot + 1
        w.installs += 1

    def __call__(self, raw, n):
        if not n or self._skip(raw, n):
            return super().__call__(raw, n)
        entry = self._lookup(raw)
        w = self.work
        if entry is None:
            plan = self._plan(raw)
            result = self._build(plan, n)
            self._install(_Entry(raw, plan, result))
            return result

        old = entry.longest
        if n == len(old):
            return old
        if n == len(entry.short):
            return entry.short
        if n < len(old):
            w.builds += 1
            w.refs += n
            w.sliced += n
            result = old[:n]
            if self.spare:
                entry.short = result
                w.updates += 1
            return result
        result = self._build(entry.plan, n, old)
        if self.spare:
            entry.short = old
            w.updates += 1
        entry.longest = result
        w.updates += 1
        return result

    def retained(self):
        return len(self.entries), sum(len(e.longest) + len(e.short) for e in self.entries)


# Three independent examples. Each input fixes the sequence before n is chosen.
def _column(text, i, last):
    x = last if i else 0
    return x + (8 - x % 8 if text[i] == 9 else 1)


def _line(raw):
    y0, y1, width = unpack("<iii", raw)
    return y0, y1 - y0, width


def _pixel(line, i, last):
    y0, rise, width = line
    return y0 + (rise * i + width // 2) // width


def _stock(raw):
    return tuple(map(int, raw.split(b",")))


def _balance(plan, i, last):
    start = last if i else plan[0]
    return min(plan[1], max(0, start + plan[2 + i % 7]))


def _text(j):
    return b"x" * (j % 7) + b"a\tbcd\t" * 19 + bytes([32 + j])


def examples():
    # Text caret columns, clipped raster lines, end-of-day stock forecasts.
    yield "layout", _text, lambda x: x, _column
    yield "raster", lambda j: pack("<iii", 2 * j, 90 - j, 120), _line, _pixel
    yield "stock", lambda j: f"{20+j},150,-4,9,-7,6,-1,0,-3".encode(), _stock, _balance


def traces(make):
    a, b, c = (make(j) for j in range(3))
    sizes = (8, 32, 8, 20, 48, 20, 8, 64, 48, 16, 64, 16, 32, 12, 76, 64, 24, 76, 24, 32)
    yield "fan", [(s, n) for n in sizes for s in (a, b)]
    mixed = []
    for j in range(6):
        mixed.extend(((a, 64), (b, 24), (a, 24), (b, 64)))
        mixed.extend((make(3 + 12 * j + t), 8) for t in range(12))
    yield "mixed", mixed
    yield "growth", [(a, n) for n in range(1, 65)]
    yield "cuts", [(a, n) for n in (64, 8, 16, 24) * 8]
    yield "scan", [(make(j), 1) for j in range(32)]
    yield "copies", [(bytes(bytearray(a)), n) for n in (16, 64) * 12]
    ring = (a, b, c, make(3), make(4), make(5))
    yield "ring", [(s, 32) for _ in range(5) for s in ring]
    warm = [(s, 32) for s in ring[:3] for _ in range(2)]
    yield "phase", warm + [(s, 32) for _ in range(12) for s in ring[3:]]
    yield "limit", [(a, n) for n in (0, 112, 112) * 4]


def compare(prepare, step, requests):
    versions = {
        "direct": Direct(prepare, step),
        "whole": Whole(prepare, step),
        "plain": Prefix(prepare, step, protected=0, spare=False),
        "prefix": Prefix(prepare, step),
    }
    peaks = dict.fromkeys(versions, (0, 0))
    replies = {name: [] for name in versions}
    for raw, n in requests:
        for name, method in versions.items():
            replies[name].append(method(raw, n))
            entries, refs = method.retained()
            old = peaks[name]
            peaks[name] = max(old[0], entries), max(old[1], refs)
    assert all(outputs == replies["direct"] for outputs in replies.values())
    for name, method in versions.items():
        yield name, method.work, peaks[name]


def main():
    print("app trace method requests items", *vars(Work()), "peak_entries peak_refs")
    for app, make, prepare, step in examples():
        for trace, requests in traces(make):
            for name, work, peak in compare(prepare, step, requests):
                print(app, trace, name, len(requests), sum(n for _, n in requests),
                      *vars(work).values(), *peak)


if __name__ == "__main__":
    main()
