"""Differential replay and independent receipt checks for the export queue."""

from workload import (ALT, COUNT, FILES, N, NEED, PACKAGE, RECIPE, SAVED,
                      SELECT, STATE, STYLE, TOOL, VARIANTS, cases, special)


_LIMITS = ((FILES, 2**20), (STYLE, N), (SAVED, 8), (RECIPE, 2**58),
           (TOOL, 2**12), (TOOL + 4, 2**10))


def _valid(i, x):
    if x is None:
        return i < STYLE or SAVED <= i < TOOL
    return type(x) is int and 0 <= x < next(n for end, n in _LIMITS if i < end)


def _receipt(data, v, value):
    lane, asset = divmod(v, N)
    ref = data[ALT + v]
    if ref is not None and data[N + ref] is not None:
        asset = N + ref
    p = 8 * lane + data[STYLE + v]
    if data[asset] is None or data[RECIPE + p] is None:
        assert value is None
        return
    rest, source = divmod(value, 2048)
    rest, revision = divmod(rest, 1048576)
    rest, profile = divmod(rest, 32)
    tool, recipe = divmod(rest, 4096)
    assert (source, revision, profile, recipe, tool) == (
        asset, data[asset], p, data[RECIPE + p], data[TOOL + lane])


class _Frame:
    """Recursive reference with a fresh memo and a check on every edge."""

    def __init__(self, data, count, compute, reads):
        self.data, self.parent, self.compute, self.reads = data, count, compute, reads
        self.memo, self.height = {}, {}

    def read(self, i):
        assert type(i) is int and 0 <= i < len(self.data)
        self.reads.add(i)
        return self.data[i]

    def ask(self, q):
        parent = self.parent
        assert type(q) is int and 0 <= q < parent
        if q not in self.memo:
            self.parent, self.height[q] = q, 1
            x = self.compute(q, self.read, self.ask)
            assert x is None or (type(x) is int and 0 <= x < 2**58)
            if NEED <= q < STATE:
                _receipt(self.data, q - NEED, x)
            self.memo[q], self.parent = x, parent
        if parent in self.height:
            self.height[parent] = max(self.height[parent], self.height[q] + 1)
        return self.memo[q]


def _compare(engine, edits, ids, expected):
    sent = edits.copy()
    actual = engine.apply(sent, ids)
    assert sent == edits and type(actual) is tuple and actual == expected
    assert all(type(a) is type(b) for a, b in zip(actual, expected))
    sent.clear()  # The caller owns the dictionary and can reuse it.
    sent[0] = None


def replay(seed):
    scenarios = cases(seed)
    assert list(scenarios) == ["asset-build-plan"] and scenarios == cases(seed)
    initial, count, compute, frames = scenarios["asset-build-plan"]
    assert type(initial) is tuple and len(initial) == TOOL + 4 == 14372
    assert type(count) is int and count == COUNT == 15392 and 64 <= len(frames) <= 160
    assert all(_valid(i, x) for i, x in enumerate(initial))
    live = special(initial, count, compute)
    split = special(initial, count, compute)
    data, reads, reached = list(initial), set(), set()
    requests = visits = depth = 0
    for edits, ids in frames:
        assert type(edits) is dict and type(ids) is tuple and len(ids) <= 256
        for i, x in edits.items():
            assert type(i) is int and 0 <= i < len(initial)
            assert _valid(i, x)
            data[i] = x
        ref = _Frame(data, count, compute, reads)
        expected = tuple(map(ref.ask, ids))
        _compare(live, edits, ids, expected)
        _compare(split, dict(reversed(edits.items())), (), ())
        _compare(split, {}, ids[::-1], expected[::-1])
        requests += len(ids)
        visits += len(ref.memo)
        reached.update(ref.memo)
        depth = max(depth, max(ref.height.values(), default=0))
    assert 1800 <= requests <= 20000 and visits <= 80000 and depth <= 24
    assert len(reads) == len(initial) and len(reached) == count
    print(f"seed {seed} passed, {requests} requests, {visits} visits, depth {depth}")
    return compute


def edges(compute):
    # Equal revision numbers on distinct files or profiles must remain distinct.
    d = [0] * (TOOL + 4)
    d[ALT:STYLE] = d[SAVED:RECIPE] = [None] * VARIANTS
    d[ALT], d[N], d[N + 1], d[SAVED] = 0, None, None, 0
    plan = special(tuple(d), COUNT, compute)
    other = special(tuple(d), COUNT, compute)
    ids = (PACKAGE, STATE, NEED, SELECT, STATE)
    clean = (14, 0, 0, 0, 0)

    def step(edits, answers, queries=ids):
        for i, x in edits.items():
            d[i] = x
        ref = _Frame(d, COUNT, compute, set())
        assert tuple(map(ref.ask, queries)) == answers
        _compare(plan, edits, queries, answers)

    step({}, clean)
    step({N: 0}, (15, 1, N, N, 1))
    step({SAVED: N}, (14, 0, N, N, 0))
    step({SAVED: N, N: 0}, (14, 0, N, N, 0))
    # Exercise all 256 transitions of a cached package using receipts alone.
    receipts = (N, 8 * 2**31, 16 * 2**31, 24 * 2**31)
    for before in range(16):
        for after in range(16):
            for mask in (before, after):
                changes = {SAVED + k * N: None if mask & (1 << k) else r
                           for k, r in enumerate(receipts)}
                step(changes, (mask,), (PACKAGE,))
    step({0: 9, RECIPE: None, SAVED: 0}, (), ())
    step({ALT: 1, N + 1: 0}, (None, None, None, N + 1, None))
    step({RECIPE: 0, STYLE: 1, SAVED: N + 1}, (15, 1, 2**31 + N + 1, N + 1, 1))
    step({N + 1: None}, (15, 1, 2**31 + 18432, 18432, 1))
    step({0: None}, (None,) * len(ids))
    step({ALT + N: 0, SAVED + N: None}, (None, 1), (PACKAGE, STATE + N))
    step({SAVED + N: 8 * 2**31 + N}, (None, 0), (PACKAGE, STATE + N))
    _compare(other, {}, ids, clean)
    last = VARIANTS - 1
    edits = {ALT + last: N - 1, FILES - 1: 2**20 - 1, STYLE + last: 7,
             TOOL + 3: 1023, RECIPE + 31: 4095, SAVED + last: 2**58 - 1}
    step(edits, (0, 2**58 - 1, 2**31 - 1, 2**27 - 1, 2**31 - 1),
         (STATE + last, NEED + last, SELECT + last, SELECT - 1, FILES - 1))
    print("receipt boundaries and branch changes passed")


if __name__ == "__main__":
    edges(replay(1))
    replay(2)
