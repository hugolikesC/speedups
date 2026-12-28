"""Three small reductions for valid top-k, repeated-event and range-minimum inputs."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from pathlib import Path


def _local_interval():
    source = spec_from_file_location("interval", Path(__file__).with_name("interval.py"))
    module = module_from_spec(source)
    source.loader.exec_module(module)
    return module.Interval


Interval = _local_interval()


class _Ranking:
    __slots__ = ("index", "n", "mask", "previous", "answer")

    def __init__(self, spec):
        values, k = spec
        self.n = len(values)
        bits = (self.n - 1).bit_length()
        self.mask = (1 << bits) - 1
        # For descending scores with ascending ID ties, ascending packed
        # integers have exactly the required order. Python integers are exact.
        def scan(piece, offset, state):
            if k == 1:
                value = max(piece)
                return state, (offset + piece.index(value) - (value << bits),)
            order = sorted(range(len(piece)), key=piece.__getitem__, reverse=True)[:k]
            return state, tuple(offset + i - (piece[i] << bits) for i in order)

        def join(a, b):
            if not a:
                return b
            if not b:
                return a
            if a[-1] <= b[0]:
                return a if len(a) == k else a + b[:k - len(a)]
            if b[-1] <= a[0]:
                return b if len(b) == k else b + a[:k - len(b)]
            return tuple(sorted(a + b)[:k])

        self.index = Interval(values, scan, join, (), width=max(128, k))
        self.previous = self.answer = None

    def apply(self, request):
        if request:
            self.index.replace(request)
        _, keys = self.index.query(0, self.n)
        if keys is not self.previous:
            mask = self.mask
            self.answer = tuple(key & mask for key in keys)
            self.previous = keys
        return self.answer


class _Events:
    __slots__ = ("index",)

    def __init__(self, spec):
        nexts, costs = spec

        def scan(piece, offset, state):
            total = 0
            for b in piece:
                total += costs[state][b]
                state = nexts[state][b]
            return state, total

        self.index = Interval(tuple(range(len(nexts[0]))), scan, add, 0, states=len(nexts))

    def apply(self, request):
        state, runs = request
        total = 0
        repeat = self.index.repeat
        for symbol, length in runs:
            state, value = repeat(symbol, length, state)
            total += value
        return state, total


def _lowest(piece, offset, state):
    value = min(piece)
    return state, (value, offset + piece.index(value))


def _earlier(a, b):
    if a[0] is None:
        return b
    if b[0] is None:
        return a
    return a if a <= b else b


class _Ranges:
    __slots__ = ("index",)

    def __init__(self, spec):
        self.index = Interval(spec, _lowest, _earlier, (None, None))

    def apply(self, request):
        query = self.index.query
        return tuple(query(lo, hi)[1] for lo, hi in request)


def make(study, spec):
    """Build a fresh application adapter for a validated study specification."""
    if study == "sets":
        return _Ranking(spec)
    if study == "runs":
        return _Events(spec)
    if study == "lookups":
        return _Ranges(spec)
    raise ValueError("expected sets, runs or lookups")
