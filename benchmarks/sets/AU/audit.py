"""Independent differential checks for batched exact top-k engines."""

from random import Random


_LIMIT = 10**12
_EDGES = (
    -_LIMIT, 1 - _LIMIT, -(2**32), -(2**31) - 1, -(2**31),
    -1, 0, 1, 2**31 - 1, 2**31, 2**32, _LIMIT - 1, _LIMIT,
)


class Mismatch(AssertionError):
    """An engine returned a malformed, incorrect or unstable answer."""


def _verify(reply, expected, call, saved=False):
    where = f"{'saved ' if saved else ''}call {call}, k={len(expected)}"
    if type(reply) is not tuple:
        raise Mismatch(f"{where}: expected a plain tuple")
    if len(reply) != len(expected):
        raise Mismatch(f"{where}: got {len(reply)} IDs")
    for rank, item in enumerate(reply):
        if type(item) is not int:
            raise Mismatch(f"{where}: ID at rank {rank} is not a plain int")
        if item != expected[rank]:
            raise Mismatch(f"{where}: rank {rank} expected ID {expected[rank]}, got {item}")


class _Run:
    def __init__(self, make):
        self.make = make
        self.counts = dict(engines=0, calls=0, updates=0, empty=0, full=0, saved_checks=0)
        self.saved = []

    def start(self, spec):
        initial, k = spec
        self.counts["engines"] += 1
        return self.make(spec), list(initial), k

    def step(self, state, batch, keep=False):
        engine, scores, k = state
        counts = self.counts
        counts["calls"] += 1
        counts["updates"] += len(batch)
        counts["empty"] += int(not batch)
        counts["full"] += int(len(batch) == len(scores))
        for i, value in batch:
            scores[i] = value
        # Stable sorting starts from increasing IDs, including on ties.
        expected = tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])
        sample = engine.apply(batch), expected, counts["calls"]
        _verify(*sample)
        if keep or not self.saved:
            self.saved.append(sample)

    def recheck(self, clear=False):
        for sample in self.saved:
            _verify(*sample, saved=True)
            self.counts["saved_checks"] += 1
        if clear:
            self.saved.clear()


def _tiny(run):
    vectors = [()]
    for n in (1, 2, 3):
        vectors = [v + (s,) for v in vectors for s in (-1, 0, 1)]
        for k in range(1, n + 1):
            for initial in vectors:
                state = run.start((initial, k))
                restore = tuple(enumerate(initial))
                for target in vectors:
                    change = tuple((i, target[i]) for i in reversed(range(n))
                                   if initial[i] != target[i])
                    run.step(state, change)
                    run.step(state, change)
                    run.step(state, restore)
                run.recheck()
                del state
                run.recheck(clear=True)


def _boundary(run, n, k):
    state = run.start(((0,) * n, k))
    run.step(state, ())
    run.step(state, ((n - 1, _LIMIT), (n - 2, _LIMIT)))
    run.step(state, ((0, _LIMIT),))
    run.step(state, ((n - 2, -_LIMIT), (0, -_LIMIT), (n - 1, -_LIMIT)))

    # Adjacent large scores in reverse ID order. Exchange the two IDs
    # straddling the cut, wrapping at k=n to exchange first and last.
    base = _LIMIT - n + 1
    run.step(state, tuple((i, base + i) for i in reversed(range(n))), keep=True)
    a = n - k
    b = (a - 1) % n
    run.step(state, ((a, base + b), (b, base + a)))
    run.step(state, ())
    tied = tuple((i, -_LIMIT) for i in reversed(range(n)))
    run.step(state, tied, keep=True)
    run.step(state, ((n - 1, 1 - _LIMIT),))
    run.step(state, tied)
    run.recheck()


def _churn(run):
    state = run.start(((10,) * 5 + (0,) * 28, 5))
    for j in range(16):
        # Rewrite a losing ID without changing the answer. Upon demoting
        # ID 4, the latest write determines whether 32 beats or ties 5.
        for t in range(62):
            run.step(state, ((32, 1 + (t + j) % 2),))
        run.step(state, ((5, 1), (4, -_LIMIT)), keep=(j == 0))
        run.step(state, ((32, -_LIMIT),))
        run.step(state, ())
        run.step(state, ((4, 10), (5, 0)))
    run.recheck()


def _score(draw):
    kind = draw(4)
    if kind == 0:
        return draw(2 * _LIMIT + 1) - _LIMIT
    if kind == 1:
        return _EDGES[draw(len(_EDGES))]
    return draw(7) - 3


def _batch(draw, state):
    _, scores, k = state
    n = len(scores)
    sizes = (0, 1, 1, 2, k, n - 1, n, draw(n + 1))
    size = sizes[draw(len(sizes))]
    ids = list(range(n))
    changes = []
    for _ in range(size):
        # Draw without replacement, preserving the random order.
        pos = draw(len(ids))
        i = ids[pos]
        ids[pos] = ids[-1]
        ids.pop()
        kind = draw(5)
        if kind == 0:
            value = scores[i]
        elif kind == 1:
            value = scores[draw(n)]
        else:
            value = _score(draw)
        changes.append((i, value))
    return tuple(changes)


def _interleave(run, draw, n):
    initial = tuple(_score(draw) for _ in range(n))
    k = 1 + draw(n)
    spec = (initial, k)
    a = run.start(spec)
    b = run.start(spec)
    c = run.start((initial, n if k == 1 else 1))
    d = run.start((initial + (0,), 1 + draw(n + 1)))
    run.step(a, ((n - 1, _LIMIT), (0, -_LIMIT)))
    run.step(b, (), keep=True)
    run.step(c, ((0, _LIMIT), (n - 1, -_LIMIT)), keep=True)
    run.step(d, _batch(draw, d), keep=True)
    for j in range(64):
        if j == 32:
            del b
            run.recheck()
            b = run.start(spec)
            run.step(b, (), keep=True)
        state = (a, b, c, d)[draw(4)]
        run.step(state, _batch(draw, state))
        del state
    for state in (d, c, b, a):
        run.step(state, ())
    run.recheck()


def exercise(make) -> dict[str, int]:
    """Raise Mismatch on a bad reply, otherwise return deterministic audit counts."""
    run = _Run(make)
    _tiny(run)
    _churn(run)
    run.recheck(clear=True)
    for p in (8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096):
        for n, k in ((p - 1, p - 1), (p, p // 2), (p + 1, p), (p + 1, 1)):
            _boundary(run, n, k)
            run.recheck(clear=True)
    _boundary(run, 12288, 1024)
    run.recheck(clear=True)
    for seed in (1, 2):
        rng = Random(seed)

        def draw(stop):
            return int(rng.random() * stop)

        for span in (2, 4, 8, 16, 32, 64, 128, 256, 512, 2048):
            _interleave(run, draw, span + draw(span))
            run.recheck(clear=True)
    return run.counts
