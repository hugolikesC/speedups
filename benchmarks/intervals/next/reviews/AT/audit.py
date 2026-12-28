"""Differential audit of ordered line-wrap events on editable token streams."""

from collections import Counter
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


@dataclass(frozen=True, eq=False, slots=True, repr=False)
class Opaque:
    value: object
    __hash__ = None

    def reject(self, *args):
        raise AssertionError("opaque value used as a control or compared")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = reject
    __bool__ = __repr__ = __str__ = reject


def callbacks(columns):
    empty = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        runs = []
        for i, token in enumerate(piece, offset):
            lines, state = divmod(state + token.value, columns)
            if lines:
                runs.append((i, lines))
        return state, Opaque(tuple(runs)) if runs else empty

    def join(left, right):
        a, b = left.value, right.value
        if not a:
            return right
        if not b:
            return left
        if a[-1][0] == b[0][0]:
            seam = (a[-1][0], a[-1][1] + b[0][1])
            return Opaque(a[:-1] + (seam,) + b[1:])
        return Opaque(a + b)

    return scan, join, empty


def check_answer(pair, wanted):
    assert type(pair) is tuple and len(pair) == 2
    state, summary = pair
    assert type(state) is int and type(summary) is Opaque
    assert type(summary.value) is tuple
    for run in summary.value:
        assert type(run) is tuple and len(run) == 2
        assert type(run[0]) is int and type(run[1]) is int
    assert (state, summary.value) == wanted, (state, summary.value, wanted)


class Replay:
    def __init__(self, base, make, columns, width, lengths):
        self.columns = columns
        self.lengths = list(lengths)
        self.initial = tuple(Opaque(n) for n in lengths)
        args = (self.initial, *callbacks(columns))
        self.engines = (base(*args, width=width, states=columns),
                        make(base, *args, width=width, states=columns))
        self.counts = Counter()
        self.saved = []

    def apply(self, method, args, wanted=None):
        self.counts[method] += 1
        for name, engine in zip(("base", "candidate"), self.engines):
            try:
                answer = getattr(engine, method)(*args)
                if wanted is None:
                    assert answer is None
                else:
                    check_answer(answer, wanted)
                    self.saved.append((answer, wanted))
            except Exception as error:
                raise AssertionError((name, sum(self.counts.values()), method)) from error

    def query(self, lo, hi, state=0):
        # Count crossed line boundaries using absolute cumulative cell counts.
        cells, runs = state, []
        for i in range(lo, hi):
            before = cells // self.columns
            cells += self.lengths[i]
            after = cells // self.columns
            if after > before:
                runs.append((i, after - before))
        self.apply("query", (lo, hi, state), (cells % self.columns, tuple(runs)))

    def repeat(self, i, count, state=0):
        lines, end = divmod(state + self.lengths[i] * count, self.columns)
        self.apply("repeat", (i, count, state), (end, ((i, lines),) if lines else ()))

    def replace(self, *edits):
        batch = tuple((i, Opaque(length)) for i, length in edits)
        for i, length in edits:
            self.lengths[i] = length
        self.apply("replace", (batch,))

    def finish(self):
        self.engines = ()
        for answer, wanted in self.saved:
            check_answer(answer, wanted)
        return self.counts


def ordinary(base, make):
    counts = Counter()
    for seed in (1, 2):
        rng = Random(seed)
        n = 47
        layout = Replay(base, make, 19, 5, [rng.randrange(14) for _ in range(n)])
        untouched = Replay(base, make, 19, 5, layout.lengths)
        for turn in range(48):
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            state = rng.randrange(19)
            layout.query(lo, hi, state)
            i = rng.randrange(n)
            if turn % 3 == 0:
                layout.replace((i, 0), (i, rng.randrange(30)))
            layout.repeat(i, rng.randrange(80), state)
            if turn % 8 == 0:
                layout.query(0, n)
                untouched.query(0, n)
            if turn % 17 == 0:
                layout.apply("clear", ())
        counts += layout.finish() + untouched.finish()
    return counts


def adversarial(base, make):
    n = 395  # 132 blocks of width three, with two tokens in the last block.
    counts = Counter()
    for columns in (1, 19):
        lengths = [columns if i % 11 == 0 else 0 for i in range(n)]
        lengths[100] = max(0, columns - 2)
        lengths[-2] = 1
        job = Replay(base, make, columns, 3, lengths)
        q, r = job.query, job.repeat
        # An exact reply exists, but the block tree has not been allocated.
        q(0, 2)
        job.replace((1, columns))
        q(0, 2)
        job.replace((1, 0))
        for state in range(columns):
            q(0, n, state)
            q(1, n - 1, state)
        q(1, n - 1)
        q(n - 5, n)
        r(100, (1 << 63) - 1)
        job.replace((100, 0), (100, columns - 1), (4, 0))
        job.replace((101, 13), (101, 0))
        job.replace()
        q(0, 0)
        r(100, (1 << 63) - 1)
        # For 19 columns the untouched right edge now emits a new wrap.
        q(1, n - 1)
        q(n - 5, n)
        q(0, n)
        # One unchanged zero block and a changed sibling share a parent.
        job.replace((7, 0), (9, 3), (10, 2), (n - 2, 5))
        q(0, n)
        job.replace((1, 7), (n - 2, 8))
        q(51, 52)
        q(1, n - 1)
        q(0, n)
        q(n - 5, n)
        # More than 128 dirty leaves, with a disjoint cached tail.
        job.replace(*((i * 3, i % 7) for i in range(129)))
        q(n - 5, n)
        q(1, n - 1)
        q(0, n)
        # Write every block, then edit before the deferred rebuild.
        job.replace(*((i, i % 13) for i in range(0, n, 3)))
        q(1, n - 1)
        job.replace((1, 1), (n - 1, 17))
        q(0, n)
        q(1, n - 1)
        for i in range(130):
            r(i, 1 + i % 15, i % columns)
            q(i, i + 2, i % columns)
        for count in range(66):
            r(9, count, columns - 1)
        job.replace((9, 8), (9, 31))
        job.apply("clear", ())
        r(9, (1 << 63) - 1, columns - 1)
        q(0, n)
        counts += job.finish()
    return counts


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run the audit with assertions enabled")
    original = load("original", sys.argv[1])
    candidate = load("candidate", sys.argv[2])
    for test in (ordinary, adversarial):
        results = test(original.Interval, candidate.make)
        print(test.__name__, sum(results.values()), dict(results))
    print("PASS")
