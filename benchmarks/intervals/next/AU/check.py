"""Check online equivalence and count callback work on small fixed traces."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random

from candidate import make


def require(ok):
    if not ok:
        raise AssertionError("interval disagreement")


class Box:
    """An opaque immutable token, including for contributions."""

    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque token")

    __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = __setattr__ = forbidden


def verify(pair, reference):
    require(type(pair) is tuple and len(pair) == 2)
    require(type(pair[0]) is int and pair[0] == reference[0])
    require(type(pair[1]) is Box and pair[1].value == reference[1])


def mixed(base, rng, n, width, states):
    items = [Box(i % 9 - 4) for i in range(n)]
    empty = Box(())

    def transition(q, x, offset):
        return (q * q + q + x + 3 * offset) % states

    def scan(piece, offset, q):
        require(type(piece) is tuple and len(piece) > 0)
        out = []
        for i, obj in enumerate(piece, offset):
            out.append((i, q, obj.value))
            q = transition(q, obj.value, i)
        return q, Box(tuple(out))

    def join(a, b):
        return Box(a.value + b.value)

    args = tuple(items), scan, join, empty
    view = make(base, *args, width=width, states=states)
    original = base(*args, width=width, states=states)
    saved = []

    def compare(repeated, a, b, q):
        trace = []
        s = q
        indices = [a] * b if repeated else range(a, b)
        for i in indices:
            x = items[i].value
            trace.append((i, s, x))
            s = transition(s, x, i)
        expected = s, tuple(trace)
        for v in (view, original):
            answer = (v.repeat if repeated else v.query)(a, b, q)
            verify(answer, expected)
            if not trace:
                require(answer[1] is empty)
            saved.append((answer, expected))

    for j in range(80):
        q = rng.randrange(states)
        if n and j % 5 == 3:
            k = n if j % 20 == 3 else 1
            edits = [(rng.randrange(n), Box(rng.randrange(-5, 6))) for _ in range(k)]
            pos = edits[-1][0]
            edits.extend(((pos, items[pos]), (pos, Box(j))))
            for i, val in edits:
                items[i] = val
            for v in (view, original):
                require(v.replace(tuple(edits)) is None and v.replace(()) is None)
            del v
        elif j in (22, 53):
            require(view.clear() is None and original.clear() is None)
        compare(False, 0, n, q)
        lo = rng.randrange(n + 1)
        hi = rng.randrange(lo, n + 1)
        compare(False, lo, hi, q)
        compare(False, lo, hi, q)
        if n:
            compare(True, j % min(n, 3), rng.randrange(80), q)
            compare(True, 0, j, q)
    del view, original
    for answer, expected in saved:
        verify(answer, expected)
    return len(saved) // 2


def opaque_identity(base):
    def scan(piece, offset, q):
        return q, next((x for x in piece if x is not None), None)

    def join(a, b):
        return b if a is None else a

    initial = (None,) * 40 + (False, 0) + (None,) * 39
    a = make(base, initial, scan, join, None, width=3)
    b = make(base, initial, scan, join, None, width=3)
    old = a.query(0, 81)
    require(a.repeat(40, 2**63 - 1)[1] is False)
    require(a.repeat(0, 2**63 - 1)[1] is None)
    for replacement in (0, 0.0, True, None, Box(1)):
        require(a.replace(((40, replacement),)) is None)
        expected = initial[41] if replacement is None else replacement
        require(a.query(0, 81)[1] is expected)
        require(a.query(1, 78)[1] is expected)
        require(a.repeat(40, 111)[1] is replacement)
        require(b.query(0, 81)[1] is False and old[1] is False)


def long_ordered(base):
    # A path into a five-cycle, a second entrance and a separate fixed point.
    nxt = (1, 2, 3, 4, 5, 6, 7, 3, 8, 10, 11, 5)
    maps = ((1, 0, 2, 3), (0, 2, 1, 3), (3, 0, 1, 2))
    unit = Box((0, 1, 2, 3))

    def join(left, right):
        return Box(tuple(right.value[i] for i in left.value))

    def scan(piece, offset, s):
        value = unit
        for i, item in enumerate(piece, offset):
            value = join(value, Box(maps[(s + i + item.value) % 3]))
            s = nxt[s]
        return s, value

    item = Box(1)
    args = (item, item), scan, join, unit
    a = make(base, *args, states=len(nxt))
    b = base(*args, states=len(nxt))
    saved = []
    for index in (1, 0, 1):
        for s in range(len(nxt)):
            for count in (2**63 - 1, 2**52 + 17, 10**12, 1234, 4, 1, 0):
                ref = b.repeat(index, count, s)
                expected = ref[0], ref[1].value
                answer = a.repeat(index, count, s)
                verify(answer, expected)
                saved.append((answer, expected))
        edits = ((index, item), (index, Box(2)))
        a.replace(edits)
        b.replace(edits)
    a.clear()
    del a, b
    for answer, expected in saved:
        verify(answer, expected)


def compare_work(base, mode):
    measurements = []
    for fast in (False, True):
        calls = [0, 0, 0]

        def scan(piece, offset, state):
            calls[0] += 1
            calls[1] += len(piece)
            if mode == "orbit":
                return (state + 1) % 31, state - 11
            return 0, sum(piece)

        def join(a, b):
            calls[2] += 1
            return a + b

        items = (1,) if mode == "orbit" else tuple(range(1024))
        states = 31 if mode == "orbit" else 1
        args = (items, scan, join, 0)
        kwargs = dict(width=16, states=states)
        v = make(base, *args, **kwargs) if fast else base(*args, **kwargs)
        if mode == "orbit":
            for s in range(31):
                n = 10**12 + 13 * s
                q, r = divmod(n, 31)
                gain = q * 31 * 4 + sum((s + i) % 31 - 11 for i in range(r))
                require(v.repeat(0, n, s) == ((s + r) % 31, gain))
        else:
            for a in range(8 if mode == "window" else 1):
                for b in range(55, 63 if mode == "window" else 56):
                    lo, hi = 16 * a, 16 * b
                    require(v.query(lo, hi) == (0, sum(items[lo:hi])))
        measurements.append(tuple(calls))
    print(mode, "baseline and candidate (scans, positions, joins)", measurements)


def check(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    count = 0
    for seed in (1, 2):
        rng = Random(seed)
        for states in (1, 7, 26):
            for n, width in ((0, 5), (1, 1), (13, 1), (41, 4), (79, 9)):
                count += mixed(base, rng, n, width, states)
    opaque_identity(base)
    long_ordered(base)
    print("ok", count, "mixed calls plus identity and long ordered checks")
    for mode in ("orbit", "window", "cold"):
        compare_work(base, mode)


if __name__ == "__main__":
    check(sys.argv[1])
