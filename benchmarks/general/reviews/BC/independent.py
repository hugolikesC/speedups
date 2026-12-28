"""Differential test of prefix reuse, aligned reuse and a transition LRU."""

from collections import OrderedDict
from dataclasses import astuple, dataclass
from itertools import islice, product
from random import Random


LIMIT = 64
SIZES = 4
N = 48
WIDTH = 16


@dataclass
class Work:
    starts: int = 0
    calls: int = 0
    packed: int = 0
    identities: int = 0
    configs: int = 0
    rows: int = 0
    states: int = 0
    probes: int = 0
    hits: int = 0
    inspected: int = 0
    evicted: int = 0
    retired: int = 0
    writes: int = 0
    dropped: int = 0
    reductions: int = 0
    keys: int = 0
    promotions: int = 0
    stores: int = 0
    removed: int = 0


def direct(begin, step, version, k, work):
    if not k:
        return ()
    config, rows = version
    state = begin(config)
    values = []
    for i in range(k):
        state, output = step(state, rows[i])
        values.append(output)
    work.starts += 1
    work.calls += k
    work.packed += k
    return tuple(values)


class Cache:
    """The incoming state and row must completely determine the transition."""

    def __init__(self, begin, step, mode, reduce_state=None, capacity=N):
        self.begin, self.step = begin, step
        self.mode, self.reduce_state, self.capacity = mode, reduce_state, capacity
        self.work = Work()
        self.version = None
        self.checked = 0
        self.answers = {}
        self.values = []
        self.history = []
        self.bank = OrderedDict()

    def _evict(self, k):
        del self.answers[k]
        self.work.evicted += 1
        self.work.retired += k

    def _invalidate(self, keep):
        self.work.inspected += len(self.answers)
        for k in tuple(self.answers):
            if k > keep:
                self._evict(k)

    def _discard(self, keep):
        self._invalidate(keep)
        self.work.dropped += len(self.values) - keep
        del self.history[keep:]
        del self.values[keep:]

    def _prefix(self, rows, k):
        # Validate lazily, then replay everything from the first mismatch.
        for i in range(self.checked, min(k, len(self.values))):
            self.work.rows += 1
            if self.history[i][0] != rows[i]:
                self._discard(i)
                break
        state = self.history[-1][1] if self.history else self.initial
        for i in range(len(self.values), k):
            if self.mode == "lru":
                state, output = self._lookup(state, rows[i])
            else:
                state, output = self.step(state, rows[i])
                self.work.calls += 1
            self.values.append(output)
            self.history.append((rows[i], state))
            self.work.writes += 1

    def _aligned(self, rows, k):
        # Every retained cell carries its own incoming state. Neighbors may
        # have been overwritten during shorter requests on earlier versions.
        state = self.history[self.checked - 1][2] if self.checked else self.initial
        invalidated = False
        for i in range(self.checked, k):
            row = rows[i]
            incoming = state
            if self.reduce_state is not None:
                incoming = self.reduce_state(state, row)
                self.work.reductions += 1
            if i < len(self.values):
                before, old, after = self.history[i]
                self.work.states += 1
                if incoming == before:
                    self.work.rows += 1
                    if old == row:
                        state = after
                        continue
                if not invalidated:
                    self._invalidate(i)
                    invalidated = True
                after, output = self.step(state, row)
                self.history[i] = (incoming, row, after)
                self.values[i] = output
                self.work.dropped += 1
            else:
                after, output = self.step(state, row)
                self.history.append((incoming, row, after))
                self.values.append(output)
            self.work.calls += 1
            self.work.writes += 1
            state = after

    def _lookup(self, state, row):
        # Probe only when the ordinary prefix cache needs a transition.
        bank = self.bank
        incoming = state
        if self.reduce_state is not None:
            incoming = self.reduce_state(state, row)
            self.work.reductions += 1
        key = (incoming, row)
        pair = bank.get(key)
        self.work.keys += 1
        if pair is not None:
            bank.move_to_end(key)
            self.work.promotions += 1
        else:
            pair = self.step(state, row)
            self.work.calls += 1
            if len(bank) == self.capacity:
                bank.popitem(last=False)
                self.work.removed += 1
            bank[key] = pair
            self.work.stores += 1
        return pair

    def get(self, version, k):
        if not k:
            return ()
        config, rows = version
        w = self.work
        if len(rows) > LIMIT:
            return direct(self.begin, self.step, version, k, w)
        w.identities += 1
        if self.version is not version:
            if self.version is not None:
                w.configs += 1
            changed = self.version is None or self.version[0] != config
            if changed:
                self._discard(0)
                self.initial = self.begin(config)
                w.starts += 1
            self.checked = 0
            self.version = version
        if k > self.checked:
            if self.mode == "aligned":
                self._aligned(rows, k)
            else:
                self._prefix(rows, k)
            self.checked = k
        w.probes += 1
        reply = self.answers.get(k)
        if reply is not None:
            w.hits += 1
            return reply
        reply = tuple(self.values) if k == len(self.values) else tuple(islice(self.values, k))
        w.packed += k
        if len(self.answers) == SIZES:
            self._evict(next(iter(self.answers)))
        self.answers[k] = reply
        return reply


def decode(previous, packet):
    reset, codes = packet
    if reset:
        previous = 0
    values = []
    for code in codes:
        previous += code - 128
        values.append(previous)
    return previous, tuple(values)


def packet_state(previous, packet):
    # Equality must imply matching output AND outgoing state for this row.
    return 0 if packet[0] else previous


def streams(seed):
    draw = Random(seed).random
    packets = tuple((i % 6 == 0, bytes(124 + int(draw() * 9) for _ in range(WIDTH)))
                    for i in range(N + 18 * 6))
    base = packets[:N]
    heads, edits, windows, late, drift = [], [], [], [], []
    head = tail = base
    sizes = (6, 18, 32, 48) * 3
    for t in range(19):
        if t:
            index = 1 + int(draw() * 4)
            head = correct(head, index)
            tail = correct(tail, N - 1)
        offset = int(draw() * 4)
        order = sizes[offset:] + sizes[:offset]
        version = (0, head)
        heads.extend((version, k) for k in ((2, 4, 6) * 2 if t else (N,)))
        edits.extend((version, k) for k in order)
        start = 6 * t
        window = (0, packets[start:start + N])
        windows.extend((window, k) for k in order)
        last = (0, tail)
        late.extend((last, k) for k in order)
        # No reset. The first code changes and all later states drift.
        uninterrupted = tuple((False, codes) for _, codes in base)
        first = uninterrupted[0][1]
        drift.append(((0, ((False, bytes([first[0] + t]) + first[1:]),)
                       + uninterrupted[1:]), N))
    heads.append((version, N))
    return {"edits": edits, "short": heads, "slide": windows,
            "late": late, "drift": drift}


def correct(rows, i):
    reset, data = rows[i]
    packet = (reset, bytes([data[0] + 1]) + data[1:])
    return rows[:i] + (packet,) + rows[i + 1:]


def compare(jobs, step, reduction=None):
    full = Work()
    expected = [direct(int, step, v, k, full) for v, k in jobs]
    results = {"direct": full}
    variants = [("prefix", "prefix", None, N), ("aligned", "aligned", None, N),
                ("lru48", "lru", reduction, N), ("lru144", "lru", reduction, 3 * N)]
    if reduction is not None:
        variants.append(("reduced", "aligned", reduction, N))
    for name, mode, normalize, size in variants:
        engine = Cache(int, step, mode, normalize, size)
        saved = []
        for i, (v, k) in enumerate(jobs):
            reply = engine.get(v, k)
            assert type(reply) is tuple and reply == expected[i], (name, i)
            assert len(engine.bank) <= size and len(engine.answers) <= SIZES
            assert len(engine.values) <= LIMIT
            saved.append(reply)
        results[name] = engine.work
        del engine
        assert saved == expected
    return results


def transition(previous, digit):
    # Reset to zero still reports the incoming state.
    after = previous + digit if digit else 0
    return after, (previous, digit, after)


def regressions():
    versions = [(c, digits) for c in (0, 1) for n in range(4)
                for digits in product((0, 1), repeat=n)]
    jobs = [(v, k) for v in versions for k in range(len(v[1]) + 1)]
    for a, b in product(jobs, repeat=2):
        # Check both short partial overwrites and deferred full extensions.
        compare([a, b, (b[0], len(b[0][1])), (a[0], len(a[0][1]))], transition)
    v = (0, (1, 2, 3))
    other = (0, (5, 2, 3))
    large = (2, (0, 1) * 33)
    compare([(v, 3), (other, 1), (large, 65), (other, 3), (v, 3)], transition)
    compare([((0, tuple(range(8))), k) for k in range(1, 9)], transition)
    print("Ordered job pairs", len(jobs) ** 2)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for this demonstration.")
    regressions()
    print("seed stream jobs method", *Work.__annotations__)
    for seed in (37, 83, 131):
        for stream, requests in streams(seed).items():
            for method, work in compare(requests, decode, packet_state).items():
                print(seed, stream, len(requests), method, *astuple(work))
