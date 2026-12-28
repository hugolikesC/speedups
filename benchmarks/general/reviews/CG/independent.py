"""Review of bounded prefix reuse on ranked shortlists. Python 3.10+."""

from dataclasses import dataclass

CAPACITY, PROTECTED, AGE = 5, 3, 20


@dataclass
class Work:
    plans: int = 0
    scores: int = 0
    comparisons: int = 0
    steps: int = 0
    builds: int = 0
    refs: int = 0
    sliced: int = 0
    tests: int = 0
    equals: int = 0
    byte_bound: int = 0
    slot_writes: int = 0
    installs: int = 0
    evictions: int = 0
    promotions: int = 0
    aged: int = 0
    updates: int = 0
    bypass: int = 0
    age_checks: int = 0
    resets: int = 0
    peak_owners: int = 0
    peak_scores: int = 0
    peak_refs: int = 0

    def prepare(self, raw):
        self.plans += 1
        self.scores += len(raw)
        return tuple(sorted(range(len(raw)), key=lambda j: Score(raw[j], self),
                            reverse=True))

    def step(self, order, i, previous):
        self.steps += 1
        return order[i]

    def cut(self, order, n):
        if len(order) == n:
            return order
        self.builds += 1
        self.refs += n
        self.sliced += n
        return order[:n]

    def sample(self, rows):
        self.peak_owners = max(self.peak_owners, len(rows))
        self.peak_scores = max(self.peak_scores, sum(len(e.raw) for e in rows))
        slots = sum(len(e.first) + len(e.second) for e in rows)
        self.peak_refs = max(self.peak_refs, slots)


class Score:
    """Comparison instrumentation only. Equal scores keep their input order."""
    __slots__ = ("value", "work")

    def __init__(self, value, work):
        self.value, self.work = value, work

    def __lt__(self, other):
        self.work.comparisons += 1
        return self.value < other.value


@dataclass
class Row:
    raw: bytes
    order: tuple
    first: tuple = ()
    second: tuple = ()


class Ranking:
    """Independent rank-and-slice. Optionally cache five rankings by byte value."""
    def __init__(self, cache):
        self.work, self.rows, self.cache = Work(), [], cache

    def __call__(self, raw, n):
        w, rows = self.work, self.rows
        if not n:
            return ()
        if not self.cache or n > 96 or len(raw) > 128:
            w.bypass += int(self.cache)
            return w.cut(w.prepare(raw), n)
        for i in reversed(range(len(rows))):
            row = rows[i]
            w.tests += 1
            if raw is not row.raw:
                w.equals += 1
                if len(raw) == len(row.raw):
                    w.byte_bound += len(raw)
                if raw != row.raw:
                    continue
            if i != len(rows) - 1:
                w.slot_writes += len(rows) - i
                rows.append(rows.pop(i))
            if len(row.order) == n:
                return row.order
            for answer in (row.first, row.second):
                if len(answer) == n:
                    return answer
            row.first, row.second = w.cut(row.order, n), row.first
            w.updates += 2
            return row.first

        order = w.prepare(raw)
        answer = w.cut(order, n)
        if len(rows) == CAPACITY:
            rows.pop(0)
            w.evictions += 1
            w.slot_writes += len(rows)
        rows.append(Row(raw, order, answer if n < len(order) else ()))
        w.slot_writes += 1
        w.installs += 1
        return answer


class PrefixModel:
    """Local model of the reviewed defaults, optionally aging the oldest owner."""
    def __init__(self, repair, protected=PROTECTED):
        self.rows, self.work = [], Work()
        self.hot = self.misses = 0
        self.repair, self.protected = repair, protected

    def _extend(self, order, n, old=()):
        w = self.work
        w.builds += 1
        w.refs += n

        def emit():
            yield from old
            last = old[-1] if old else None
            for i in range(len(old), n):
                last = w.step(order, i, last)
                yield last
        return tuple(emit())

    def _answer(self, row, n):
        for answer in (row.first, row.second):
            if len(answer) == n:
                return answer
        w = self.work
        if n < len(row.first):
            row.second = w.cut(row.first, n)
            w.updates += 1
            return row.second
        row.first, row.second = self._extend(row.order, n, row.first), row.first
        w.updates += 2
        return row.first

    def __call__(self, raw, n):
        q, w = self.rows, self.work
        if not n:
            return ()
        if len(raw) > 128 or n > 96:
            w.bypass += 1
            return self._extend(w.prepare(raw), n)

        split = len(q) - self.hot
        for i in reversed(range(len(q))):
            w.tests += 1
            if q[i].raw is not raw:
                continue
            trial = i < split
            # The only policy change. Charge misses to the oldest protected
            # owner until a hit moves it, or a promotion displaces it.
            if self.repair:
                w.age_checks += 1
            if not self.repair or i == split or (trial and self.hot == self.protected):
                self.misses = 0
                w.resets += 1
            if trial and self.protected:
                self.hot = min(self.protected, self.hot + 1)
                w.promotions += 1
            if i != len(q) - 1:
                w.slot_writes += len(q) - i
                q.append(q.pop(i))
            return self._answer(q[-1], n)

        order = w.prepare(raw)
        answer = self._extend(order, n)
        if self.hot:
            self.misses += 1
            if self.misses == AGE:
                self.hot -= 1
                self.misses = 0
                w.aged += 1
        if len(q) == CAPACITY:
            q.pop(0)
            w.evictions += 1
            w.slot_writes += len(q)
        q.insert(len(q) - self.hot, Row(raw, order, answer))
        w.slot_writes += 1 + self.hot
        w.installs += 1
        return answer


def scores(owner, width=64):
    # Two identifying scores followed by many ties on a 0..20 scale.
    return bytes([owner // 21, owner % 21] +
                 [(i * i + 7 * i + owner * (13 + i * 3) + i // 4) % 21
                  for i in range(2, width)])


def traces():
    a, b, c, d, e, f = map(scores, range(6))
    warm = [(x, n) for x in (a, b, c) for n in (12, 24)]
    yield "pinned", warm + [(x, (12, 24)[i % 2]) for i in range(32) for x in (c, d, e, f)]
    new = (d, e, f, scores(6), scores(7))
    yield "rotate", warm + [(x, 12) for _ in range(24) for x in new]
    visits = warm[:4]
    for i in range(10):
        visits.extend((scores(10 + 7 * i + j), 6) for j in range(7))
        visits.extend(((a, 12), (b, 24)))
    yield "browse", visits
    rare = warm[:4]
    for i in range(7):
        rare.extend((scores(10 + 4 * i + j), 6) for j in range(4))
        rare.append((b, 12))
    yield "rare", rare + [(a, 24)]
    yield "copies", [(bytes(bytearray(a)), n) for n in (8, 20, 8, 20) * 8]
    yield "ties", [(x, n) for n in (4, 8, 16, 32, 64, 8, 16, 64) for x in (a, b)]
    yield "bounds", [(scores(0, 129), 2), (a, 0), (scores(1, 100), 97), (a, 3)]


def oracle(raw, n):
    return tuple(sorted(range(len(raw)), key=lambda j: (-raw[j], j))[:n])


def require(condition):
    if not condition:
        raise AssertionError("review check failed")


def run(engine, requests):
    saved = []
    for raw, n in requests:
        actual, expected = engine(raw, n), oracle(raw, n)
        require(type(actual) is tuple and actual == expected)
        saved.append((actual, expected))
        engine.work.sample(engine.rows)
        require(len(engine.rows) <= CAPACITY)
    work = engine.work
    del engine
    require(all(actual == expected for actual, expected in saved))
    return work


def audit_target(factory, protected=PROTECTED):
    """Optional cross-check with the reviewed Prefix class supplied by the caller."""
    fields = ("plans", "steps", "builds", "refs", "sliced", "tests", "slot_writes",
              "installs", "evictions", "promotions", "aged", "updates", "bypass")
    for name, requests in traces():
        m, w = PrefixModel(False, protected), Work()
        original = factory(w.prepare, w.step, protected=protected)
        saved = []
        for raw, n in requests:
            result = original(raw, n)
            require(type(result) is tuple and result == m(raw, n) == oracle(raw, n))
            saved.append((result, oracle(raw, n)))
            require(all(getattr(original.work, f) == getattr(m.work, f) for f in fields))
            require((w.plans, w.steps) == (m.work.plans, m.work.steps))
            require((original.hot, original.misses) == (m.hot, m.misses))
            require(original.retained() == (len(m.rows), sum(
                len(e.first) + len(e.second) for e in m.rows)))
        del original
        require(all(actual == expected for actual, expected in saved))
        print(name, "target agrees", len(requests))


def main():
    for name, requests in traces():
        print(name, "requests", len(requests), "positions", sum(n for _, n in requests))
        for method in ("direct", "rank_lru", "lru", "prefix", "oldest"):
            if method in ("lru", "prefix", "oldest"):
                protected = 0 if method == "lru" else PROTECTED
                w = run(PrefixModel(method == "oldest", protected), requests)
            else:
                w = run(Ranking(method == "rank_lru"), requests)
            print(method, w)
            if name == "pinned":
                require(w.plans == {"direct": 134, "rank_lru": 6, "lru": 6,
                                    "prefix": 99, "oldest": 23}[method])
                if method == "prefix":
                    require((w.steps, w.refs, w.aged) == (1800, 1836, 0))
            if name == "rotate" and method == "oldest":
                require(w.plans <= 3 + PROTECTED * AGE + CAPACITY)
    print("All checks passed.")


if __name__ == "__main__":
    main()
