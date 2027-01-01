"""Exercise the shared interval API and count units of callback work."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box:
    """An immutable, unhashable object that forbids generic comparisons."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def fail(self, *args):
        raise AssertionError("opaque object operation")

    __setattr__ = __delattr__ = __bool__ = __repr__ = __eq__ = __lt__ = fail


def result(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Box
    return pair[0], pair[1].value


def algebra(states):
    # A path acts on a dial via affine functions. Apply the left map first.
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        m, c = 1, 0
        for pos, box in enumerate(piece, offset):
            v = box.value
            t = 2 + ((v + state) % 5)
            m, c = m*t % 10007, (c*t + v + pos*17 + state) % 10007
            state = (v + pos + (3 if v % 3 else 0)*state) % states
        return state, Box((m, c))

    def join(x, y):
        a, b = x.value
        c, d = y.value
        return Box((a*c % 10007, (b*c+d) % 10007))

    return scan, join, Box((1, 0))


def mixed(base, make):
    for seed in (1, 2):
        rng = Random(seed)
        for n, w, states in ((0, 1, 1), (1, 1, 3), (7, 16, 1), (15, 1, 1),
                             (19, 3, 5), (33, 4, 256), (71, 3, 1), (84, 7, 9)):
            values = tuple(Box(rng.randrange(40)) for _ in range(n))
            live = list(values)
            scan, join, unit = algebra(states)
            args = values, scan, join, unit
            ref = base(*args, width=w, states=states)
            obj = make(base, *args, width=w, states=states)
            saved = []

            def query(lo, hi, s):
                want = scan(tuple(live[lo:hi]), lo, s) if lo < hi else (s, unit)
                reply = obj.query(lo, hi, s)
                assert result(reply) == result(want) == result(ref.query(lo, hi, s))
                if hi == lo:
                    assert reply[1] is unit
                saved.append((reply, result(want)))

            query(0, n, 0)
            if not n:
                assert obj.replace(()) is obj.clear() is None
                continue
            for k in range(90):
                i, s = rng.randrange(n), rng.randrange(states)
                if k % 7 == 0:
                    edits = ((i, live[i]), (i, Box(23)), (rng.randrange(n), Box(7)),
                             (i, Box(rng.randrange(40))))
                    assert obj.replace(edits) is ref.replace(edits) is None
                    for p, v in edits:
                        live[p] = v
                if k in (34, 81):
                    assert obj.clear() is ref.clear() is None
                lo, hi = sorted((rng.randrange(n+1), rng.randrange(n+1)))
                query(lo, hi, s)
                query(0, n, 0)
                count = (0, 1, 2, 9, 16, 25, 257, 10**12, 2**63-1)[k % 9]
                reply = obj.repeat(i, count, s)
                want = ref.repeat(i, count, s)
                assert result(reply) == result(want)
                if count <= 257:
                    q, x = s, unit
                    for _ in range(count):
                        q, y = scan((live[i],), i, q)
                        x = join(x, y)
                    assert result(reply) == result((q, x))
                saved.append((reply, result(want)))
            if n <= 33:
                for lo in range(n+1):
                    for hi in range(lo, n+1):
                        query(lo, hi, (lo + hi) % states)
            for reply, expect in saved:
                assert result(reply) == expect


def boundaries(base, make):
    # Distinct ranges through a common cut with order-sensitive answers.
    rng = Random(1)
    live = [Box(i) for i in range(1031)]
    scan, join, unit = algebra(1)
    obj = make(base, tuple(live), scan, join, unit, width=64)
    for i in range(550):
        lo, hi = rng.randrange(320), rng.randrange(711, 1032)
        if i == 530:
            for p in range(0, len(live), 10):
                live[p] = Box(19)
            obj.replace(tuple((p, live[p]) for p in range(0, len(live), 10)))
        expected = scan(tuple(live[lo:hi]), lo, 0)
        assert result(obj.query(lo, hi)) == result(expected)

    # None is an ordinary contribution. Every internal slot can contain it.
    def empty(piece, offset, state):
        return state, None

    obj = make(base, tuple(live), empty, lambda a, b: None, None, width=10)
    for _ in range(2):
        assert obj.query(0, len(live)) == (0, None)
        assert obj.repeat(0, 2**63-1) == (0, None)
        obj.replace(((0, Box(0)), (1, Box(1))))


def counted(base, make, kind):
    work = [0, 0, 0]

    def scan(piece, offset, state):
        work[0] += 1
        work[1] += len(piece)
        if kind == "orbit":
            m, c = 1, 0
            for pos in range(offset, offset + len(piece)):
                t = state + 1
                m, c = m*t % 10007, (c*t + pos + state) % 10007
                state = t % 97
            return state, (m, c)
        return state, next((x for x in piece if x.value % 2), None)

    def join(a, b):
        work[2] += 1
        if kind == "orbit":
            return a[0]*b[0] % 10007, (a[1]*b[0]+b[1]) % 10007
        return b if a is None else a

    n = 4096
    items = tuple(Box(i + 1) for i in range(n))
    states, unit = (97, (1, 0)) if kind == "orbit" else (1, None)
    width = 128 if kind == "cuts" else 32
    engine = make(base, items, scan, join, unit, width=width, states=states)
    if kind == "orbit":
        replies = [engine.repeat(3, 10**12 + 23, s) for s in range(12)]
        assert all(type(q) is int and q == (s + 10**12 + 23) % states
                   for s, (q, _) in enumerate(replies))
    else:
        rng = Random(2)
        live = list(items)
        replies = []

        def ask(lo, hi):
            pair = engine.query(lo, hi)
            q, value = pair
            assert type(pair) is tuple and type(q) is int and q == 0
            assert value is next((x for x in live[lo:hi] if x.value % 2), None)
            replies.append(None if value is None else value.value)

        if kind == "cuts":
            for _ in range(256):
                ask(rng.randrange(n//3), rng.randrange(2*n//3, n))
            # Retire any accumulated cross-cut products.
            live[0] = Box(2)
            engine.replace(((0, live[0]),))
            ask(0, n-1)
        else:
            ask(0, n)
            if kind == "edits":
                for j in range(32):
                    p = 32 * rng.randrange(n//32)
                    live[p] = Box(2*j + 101)
                    engine.replace(((p, live[p]),))
                    ask(0, n)
            else:
                assert kind == "cold"
    return replies, tuple(work)


def main():
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit("python3 -B check.py PATH_TO_TRUSTED_INTERVAL_PY")
    base = load("source_interval", sys.argv[1]).Interval
    make = load("candidate", Path(__file__).with_name("candidate.py")).make
    mixed(base, make)
    boundaries(base, make)
    print("scanner calls, items supplied, join calls")
    for kind in ("cold", "edits", "cuts", "orbit"):
        expected, before = counted(base, lambda cls, *a, **kw: cls(*a, **kw), kind)
        replies, after = counted(base, make, kind)
        assert replies == expected
        print(kind, "original", before, "candidate", after)
    print("OK mixed updates, offsets, opaque values, order, powers and saved replies")


if __name__ == "__main__":
    main()
