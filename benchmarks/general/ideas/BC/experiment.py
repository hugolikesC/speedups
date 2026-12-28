"""Bounded sharing of immutable answers from a deterministic prefix scan."""

from dataclasses import astuple, dataclass
from itertools import islice
from textwrap import wrap


MAX_ROWS = 64
SIZES = 4


@dataclass
class Counts:
    starts: int = 0
    steps: int = 0
    packed: int = 0
    identities: int = 0
    settings: int = 0
    compared: int = 0
    probes: int = 0
    hits: int = 0
    trims: int = 0
    evicted: int = 0
    retired: int = 0
    discarded: int = 0
    saved: int = 0
    bypass: int = 0


def direct(begin, step, version, k, c):
    if not k:
        return ()
    config, rows = version
    state = begin(config)
    out = []
    for i in range(k):
        state, item = step(state, rows[i])
        out.append(item)
    c.starts += 1
    c.steps += k
    c.packed += k
    return tuple(out)


class Share:
    """Use one instance per fixed begin/step pair. Versions are immutable."""

    def __init__(self, begin, step, policy="repair"):
        if policy not in ("exact", "grow", "repair"):
            raise ValueError(policy)
        self.begin, self.step, self.policy = begin, step, policy
        self.counts = Counts()
        self.source = None
        self.answers = {}
        self.values = []
        self.history = []
        self.checked = 0
        self.initial = self.tail = None

    def _evict(self, size):
        del self.answers[size]
        self.counts.evicted += 1
        self.counts.retired += size

    def _trim(self, keep):
        c = self.counts
        c.trims += len(self.answers)
        for size in tuple(self.answers):
            if size > keep:
                self._evict(size)
        c.discarded += len(self.values) - keep
        del self.values[keep:]
        del self.history[keep:]
        self.checked = keep
        self.tail = self.history[-1][1] if keep else self.initial

    def _switch(self, version):
        config, rows = version
        c = self.counts
        same = False
        if self.source is not None:
            c.settings += 1
            same = self.source[0] == config
            if same and self.policy == "repair":
                # The unexamined suffix is speculative, even on an answer hit.
                self.checked = 0
            elif same:
                old = self.source[1]
                same = len(old) == len(rows)
                if same:
                    for i, row in enumerate(rows):
                        c.compared += 1
                        if old[i] != row:
                            same = False
                            break
            if not same:
                self._trim(0)
        if not same and self.policy != "exact":
            self.initial = self.tail = self.begin(config)
            c.starts += 1
        self.source = version

    def _validate(self, rows, k):
        limit = min(k, len(self.values))
        while self.checked < limit:
            i = self.checked
            self.counts.compared += 1
            if self.history[i][0] != rows[i]:
                self._trim(i)
                break
            self.checked += 1

    def _extend(self, config, rows, k):
        c = self.counts
        repair = self.policy == "repair"
        start = len(self.values)
        c.steps += k - start
        if repair:
            c.saved += k - start
        state = self.tail
        for i in range(start, k):
            state, item = self.step(state, rows[i])
            self.values.append(item)
            if repair:
                self.history.append((rows[i], state))
        self.tail = state
        self.checked = k

    def get(self, version, k):
        if not k:
            return ()
        config, rows = version
        c = self.counts
        if len(rows) > MAX_ROWS:
            c.bypass += 1
            return direct(self.begin, self.step, version, k, c)
        c.identities += 1
        if self.source is not version:
            self._switch(version)
        if self.policy == "repair" and k > self.checked:
            self._validate(rows, k)
        c.probes += 1
        reply = self.answers.get(k)
        if reply is not None:
            c.hits += 1
            return reply
        if self.policy == "exact":
            reply = direct(self.begin, self.step, version, k, c)
        else:
            if k > len(self.values):
                self._extend(config, rows, k)
            reply = tuple(self.values) if k == len(self.values) else tuple(islice(self.values, k))
            c.packed += k
        if len(self.answers) == SIZES:
            self._evict(next(iter(self.answers)))
        self.answers[k] = reply
        return reply


def receipt(state, row):
    tax_bps, total = state
    quantity, price = row
    net = quantity * price
    tax = (net * tax_bps + 5000) // 10000
    total += net + tax
    return (tax_bps, total), (net, tax, total)


def paragraph(state, row):
    width, y = state
    lines = tuple(wrap(row, width))
    return (width, y + len(lines)), (y, lines)


def dispatch(free, row):
    release, duration = row
    slot = free.index(min(free))
    start = max(release, free[slot])
    end = start + duration
    return free[:slot] + (end,) + free[slot + 1:], (slot, start, end)


def apps():
    yield "receipt", lambda rate: (rate, 0), receipt, 825, lambda i: (1 + i % 5, 137 + i)
    yield "layout", lambda w: (w, 0), paragraph, 18, lambda i: f"Row {i} on the route to the coast"
    yield "queue", lambda n: (0,) * n, dispatch, 3, lambda i: (i // 3, 1 + i % 11)


def streams(config, make):
    base = tuple(map(make, range(24)))
    v = (config, base)
    sizes = (4, 8, 16, 24) * 6
    yield "stable", [(v, k) for k in sizes]
    edits = []
    deferred = []
    for t in range(12):
        snapshot = (config, base[:20] + (make(20 + t),) + base[21:])
        edits.extend((snapshot, k) for k in sizes)
        deferred.append((snapshot, 4 if t else 24))
    yield "edit21", edits
    yield "deferred", deferred + [(snapshot, 24)]
    yield "ladder", [(v, k) for _ in range(4) for k in range(1, 25)]
    yield "clones", [((config, tuple(map(make, range(24)))), 24) for _ in range(12)]
    yield "first", [((config, (make(i),) + base[1:]), 24) for i in range(12)]
    yield "churn", [((config + i % 2, base), 24) for i in range(12)]
    large = (config, tuple(map(make, range(MAX_ROWS + 1))))
    yield "bypass", [(large, k) for k in sizes[:4]]


def compare(begin, step, jobs):
    full = Counts()
    expected = [direct(begin, step, v, k, full) for v, k in jobs]
    counts = [full]
    for policy in ("exact", "grow", "repair"):
        engine = Share(begin, step, policy)
        replies = []
        for (version, k), want in zip(jobs, expected):
            got = engine.get(version, k)
            assert type(got) is tuple and got == want
            replies.append(got)
        counts.append(engine.counts)
        del engine
        assert replies == expected
    return tuple(counts)


def demo():
    print("stream jobs policy", *Counts.__annotations__)
    reference = {}
    for app, begin, step, config, make in apps():
        for name, jobs in streams(config, make):
            counts = compare(begin, step, jobs)
            if name not in reference:
                reference[name] = counts
                for mode, c in zip(("direct", "exact", "grow", "repair"), counts):
                    print(name, len(jobs), mode, *astuple(c))
            assert counts == reference[name]
        print(app, "passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for the differential demo.")
    demo()
