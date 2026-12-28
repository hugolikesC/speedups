"""Sparse progression over a stream of unrelated keys. See idea.md."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Cadence:
    period: int
    rate: int = 1

    def rank(self, age):
        return age * self.rate // self.period

    def select(self, ordinal):
        return (ordinal * self.period + self.rate - 1) // self.rate


@dataclass(frozen=True, slots=True)
class Doubling:
    first: int

    def rank(self, age):
        return (age // self.first).bit_length()

    def select(self, ordinal):
        return self.first << (ordinal - 1)


@dataclass(frozen=True, slots=True)
class Once:
    limit: int

    def rank(self, age):
        return int(age >= self.limit)

    def select(self, ordinal):
        return self.limit if ordinal == 1 else None


@dataclass(slots=True)
class _Slot:
    rule: object
    start: int
    count: int = 0
    due: int | None = None

    def forecast(self):
        age = self.rule.select(self.count + 1)
        self.due = None if age is None else self.start + age


class _Front:
    """One named minimum and a conservative bound on everything else."""
    __slots__ = ("name", "first", "rest")

    def clear(self):
        self.name = self.first = self.rest = None

    def offer(self, key, due):
        if due is None:
            return
        if self.first is None:
            # An orphaned rest bound might be earlier than the new slot.
            if self.rest is None or due <= self.rest:
                self.name, self.first = key, due
        elif due < self.first:
            self.rest = self.first
            self.name, self.first = key, due
        elif self.rest is None or due < self.rest:
            self.rest = due


@dataclass(slots=True)
class Counts:
    rows: int = 0
    binds: int = 0
    map_ops: int = 0
    peak: int = 0
    rest_tests: int = 0
    first_tests: int = 0
    singles: int = 0
    wakes: int = 0
    stale: int = 0
    eager_rows: int = 0
    visits: int = 0
    due_tests: int = 0
    ranks: int = 0
    bind_selects: int = 0
    refreshes: int = 0
    offers: int = 0
    edits: int = 0
    events: int = 0
    reads: int = 0
    final: int = 0


def run(rows, emit, mode="jump"):
    """Stream all events and reads to emit. Return final state and counters."""
    if mode not in ("direct", "per_key", "jump"):
        raise ValueError(mode)
    jump = mode == "jump"
    live = {}
    c = Counts()
    progress = 0
    front = _Front()
    front.clear()
    last_scan = -2
    eager_until = 0

    for i, (amount, key, op, arg) in enumerate(rows):
        c.rows += 1
        progress += amount
        scan = True
        single = False
        eager = mode == "direct"
        if jump:
            if i >= eager_until:
                c.rest_tests += 1
                scan = front.rest is not None and progress >= front.rest
                if scan:
                    if i == last_scan + 1:
                        eager_until = i + 32
                    last_scan = i
                else:
                    c.first_tests += 1
                    single = front.first is not None and progress >= front.first
            eager = i < eager_until
            c.eager_rows += eager

        # Rearm on the last eager row, including any bind after the scan.
        predict = not eager or (jump and i + 1 == eager_until)
        if single or scan:
            if single:
                name = front.name
                items = ((name, live[name]),)
                c.map_ops += 1
                c.singles += 1
                front.name = front.first = None
            else:
                items = live.items()
                if jump:
                    front.clear()
            before = c.events
            c.visits += len(items)
            if not eager and not single:
                c.due_tests += len(items)
            for name, slot in items:
                if eager or single or (slot.due is not None and progress >= slot.due):
                    c.ranks += 1
                    end = slot.rule.rank(progress - slot.start)
                    if end > slot.count:
                        for ordinal in range(slot.count + 1, end + 1):
                            emit((i, name, "event", ordinal))
                        c.events += end - slot.count
                        slot.count = end
                    if predict:
                        slot.forecast()
                        c.refreshes += 1
                if jump and predict:
                    front.offer(name, slot.due)
                    c.offers += 1
            if jump and scan and not eager:
                c.wakes += 1
                c.stale += c.events == before

        # The keyed operation follows all ordinary events of this row.
        c.map_ops += 1
        if jump and op != "read":
            c.edits += 1
            if key == front.name:
                if op == "move":
                    front.name = arg
                else:
                    front.name = front.first = None
        if op == "read":
            slot = live.get(key)
            if slot is not None:
                emit((i, key, "read", (progress - slot.start, slot.count)))
                c.reads += 1
        elif op == "bind":
            slot = _Slot(arg, progress)
            live[key] = slot
            c.binds += 1
            if predict:
                slot.forecast()
                c.bind_selects += 1
                if jump:
                    front.offer(key, slot.due)
                    c.offers += 1
            c.peak = max(c.peak, len(live))
        elif op == "move":
            live[arg] = live.pop(key)
            c.map_ops += 1
        elif op == "drop":
            live.pop(key, None)
        else:
            raise ValueError(op)

    c.final = len(live)
    final = tuple((k, s.rule, progress - s.start, s.count) for k, s in live.items())
    return final, c


def _stream(rules, size, scale=1):
    """Most rows have a never-repeated key. Live names change regularly."""
    names = list(range(len(rules)))
    for key, rule in enumerate(rules):
        yield 0, key, "bind", rule
    for i in range(1, size + 1):
        units = 1 if scale == 1 else (7 * i) % scale
        fresh = 10**12 + 1009 * i
        if i % 53 == 0:
            j = (i // 53) % len(names)
            yield units, names[j], "move", fresh
            names[j] = fresh
        elif i % 47 == 0:
            yield units, names[i % len(names)], "read", None
        else:
            yield units, fresh, "read", None


def _churn(rolling):
    for key in range(8 - rolling):
        yield 0, key, "bind", Once(10000)
    for key in range(8 - rolling, 8):
        yield 0, key, "bind", Once(rolling + 1)
    for i in range(512):
        yield 1, 7 - i % rolling, "bind", Once(rolling + 1)


def cases():
    yield "cadence", _stream([Cadence(2048 + j * 137, 1 + j % 3)
                              for j in range(12)], 12288)
    yield "doubling", _stream([Doubling(3 + 5 * j) for j in range(8)], 8192, 9)
    yield "once", _stream([Once(700 + 341 * j) for j in range(8)], 4096, 11)
    yield "hot", _stream([Cadence(1)] + [Once(10000)] * 7, 512)
    yield "churn", _churn(1)
    yield "stale", _churn(2)
    yield "dense", _stream([Cadence(1)] * 8, 384)
    yield "alternating", _stream([Cadence(1), Cadence(2)] + [Once(10000)] * 6, 512)


def demonstrate():
    sources = [cases() for _ in range(3)]
    for (name, a), (_, b), (_, d) in zip(*sources):
        expected = []
        final, direct = run(a, expected.append, "direct")
        print(name, "direct", direct)
        for mode, rows in (("per_key", b), ("jump", d)):
            actual = []
            state, counters = run(rows, actual.append, mode)
            assert actual == expected and state == final, (name, mode)
            print(name, mode, counters)


if __name__ == "__main__":
    demonstrate()
