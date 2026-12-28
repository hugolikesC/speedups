"""Differential and contract tests. Optionally supply a trusted library or --build."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gc
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
import weakref

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scanner


def require(value, note):
    if not value:
        raise AssertionError(note)


def raises(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except Exception as exc:
        if type(exc) is kind:
            return
        raise
    raise AssertionError(f"{fn.__name__} accepted input that should raise {kind.__name__}")


def reference(tables, data):
    transitions, costs = tables
    answers = []
    for start in range(len(costs)):
        state, score = start, 0
        for byte in data:
            score += costs[state][byte]
            state = transitions[state][byte]
        answers.append((state, score))
    return tuple(answers)


def example(states, shape, rng):
    def end(q, byte):
        if shape == "permutation":
            return (q + byte * 3 + 1) % states
        if shape == "fold":
            return q // 2 if byte == 255 else q
        if shape == "reset":
            return 0 if byte == 0 else (q + byte) % states
        return rng.randrange(states)

    transitions = tuple(tuple(end(q, b) for b in range(256)) for q in range(states))
    # Every machine uses both signed extremes and state-dependent scores.
    costs = tuple((-(1 << 31), (1 << 31) - 1) + tuple(rng.randrange(-(1 << 31), 1 << 31)
                                                     for _ in range(254))
                  for _ in range(states))
    return transitions, costs


def compare(makers):
    rng = Random(76102)
    for states in range(1, 17):
        for shape in ("permutation", "random", "fold", "reset"):
            tables = example(states, shape, rng)
            engines = [make(*tables) for make in makers]
            for size in (0, 1, 8, 9, 16, 17, 64, 72, 73, 512, 584, 585, 1097):
                data = rng.randbytes(size)
                if shape == "fold":
                    data = bytes(255 if j in (7, 71, 72, 584) else j % 251 for j in range(size))
                wanted = reference(tables, data)
                i, j = sorted((rng.randrange(size + 1), rng.randrange(size + 1)))
                for scan, merge, direct in engines:
                    full = scan(data=data)
                    require(type(full) is tuple and full == wanted, (shape, states, size))
                    require(direct(data) == full[0], "default initial state")
                    for q, pair in enumerate(full):
                        answer = direct(data, q)
                        require(type(pair) is tuple and type(answer) is tuple and answer == pair
                                and all(type(v) is int for v in pair + answer), "direct")
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    require(merge(merge(a, b), c) == merge(a, merge(b, c)) == wanted, "association")
                    if size <= 17:
                        for cut in range(size + 1):
                            require(merge(scan(data[:cut]), scan(data[cut:])) == wanted, "split")
            # Mix summary producers and adjacent reductions, including empty chunks.
            data = bytes(range(256)) * 3
            points = [0] + sorted(rng.randrange(len(data) + 1) for _ in range(39)) + [len(data)]
            sections = [rng.choice(engines)[0](data[a:b]) for a, b in zip(points, points[1:])]
            while len(sections) > 1:
                j = rng.randrange(len(sections) - 1)
                merged = rng.choice(engines)[1](sections[j], sections[j + 1])
                sections[j:j + 2] = [merged]
            require(sections == [reference(tables, data)], "mixed reductions")


def long_walks(makers):
    rng = Random(78543)
    for shape in ("permutation", "reset"):
        tables = example(3, shape, rng)
        engines = [make(*tables) for make in makers]
        for n in (65535, 65536, 65537, 131079):
            data = b"\xfe" * (n - 2) + b"\0\x01"
            expected = reference(tables, data)
            for scan, merge, direct in engines:
                require(scan(data) == expected, "large summary")
                require(direct(initial_state=2, data=data) == expected[2], "large direct")
                require(merge(right=scan(data[65535:]), left=scan(data[:65535])) == expected,
                        "cross boundary")
        # Two callers hold independent state even when native loops release the GIL.
        if len(engines) == 2:
            scan = engines[-1][0]
            streams = [data, data[::-1]]
            expected = [reference(tables, chunk) for chunk in streams]
            with ThreadPoolExecutor(max_workers=2) as pool:
                require(list(pool.map(scan, streams * 4)) == expected * 4, "concurrent scans")


def boundaries(make):
    transitions = ((0,) * 256, (1,) * 256)
    costs = ((-(1 << 31),) * 256, ((1 << 31) - 1,) * 256)
    scan, merge, _ = make(costs=costs, transitions=transitions)
    unit = summary = scan(b"x")
    for _ in range(32):
        summary = merge(summary, summary)
    low, high = -(1 << 63), (1 << 63) - 1
    require(summary == ((0, low), (1, (1 << 63) - (1 << 32))), "2**32 byte equivalent")
    raises(OverflowError, merge, summary, unit)
    same = ((0, low), (1, high))
    require(merge(same, scan(b"")) == merge(scan(b""), same) == same, "bounds")
    require(merge(same, ((1, high), (0, low))) == ((1, -1), (0, -1)), "cancellation")
    raises(OverflowError, merge, same, ((0, -1), (0, 0)))
    raises(OverflowError, merge, same, ((0, 0), (0, 1)))
    # Extra columns are validated, but an unused destination incurs no addition.
    require(merge(((0, high), (0, high)), ((1, 0), (1, high))) == ((1, high),) * 2,
            "unreached score")


class Int(int):
    pass


class Tuple(tuple):
    pass


class Bytes(bytes):
    pass


class Index:
    def __index__(self):
        raise AssertionError("should not invoke index coercion")


def invalid(make):
    zero = (0,) * 256
    table = (zero, zero)
    for bad in ([], None, Tuple(table), list(table)):
        raises(TypeError, make, bad, table)
        raises(TypeError, make, table, bad)
    raises(ValueError, make, (), ())
    raises(ValueError, make, (zero,) * 17, (zero,) * 17)
    raises(ValueError, make, table, (zero,))
    for bad in (list(zero), Tuple(zero), b"x" * 256):
        raises(TypeError, make, (zero, bad), table)
        raises(TypeError, make, table, (zero, bad))
    for wrong in ((), zero[:-1], zero + (0,)):
        raises(ValueError, make, (zero, wrong), table)
        raises(ValueError, make, table, (zero, wrong))
    scan, merge, direct = make(table, table)
    ident = scan(b"")
    for bad in (b"x", 1.0, True, Int(0), Index(), None):
        malformed = (zero, zero[:-1] + (bad,))
        raises(TypeError, make, malformed, table)
        raises(TypeError, make, table, malformed)
        raises(TypeError, direct, b"", bad)
        for entry in ((bad, 0), (1, bad)):
            raises(TypeError, merge, (ident[0], entry), ident)
            raises(TypeError, merge, scan(b"x"), (ident[0], entry))
    for q in (-1, 2, 1 << 400, -(1 << 400)):
        raises(ValueError, make, (zero, zero[:-1] + (q,)), table)
        raises(ValueError, direct, b"", q)
        raises(ValueError, merge, scan(b"x"), (ident[0], (q, 1)))
    for value in (1 << 31, -(1 << 31) - 1, 1 << 400, -(1 << 400)):
        raises(OverflowError, make, table, (zero, zero[:-1] + (value,)))
    for value in (1 << 63, -(1 << 63) - 1, 1 << 400):
        raises(OverflowError, merge, scan(b"x"), (ident[0], (1, value)))
    for bad in (memoryview(b""), Bytes(b"abc"), "", bytearray(), [], None, 0):
        raises(TypeError, scan, bad)
        raises(TypeError, direct, bad)
    for bad in (list(ident), Tuple(ident), (ident[0], []), (ident[0], Tuple(ident[1]))):
        raises(TypeError, merge, ident, bad)
        raises(TypeError, merge, bad, ident)
    for bad in ((), (ident[0],), ident + ident, ((), (1, 0)), ((0,), (1, 2, 3))):
        raises(ValueError, merge, ident, bad)
        raises(ValueError, merge, bad, ident)
    for fn in (make, scan, merge, direct):
        raises(TypeError, fn)
        raises(TypeError, fn, b"", b"", b"")
        raises(TypeError, fn, unknown=b"")
    raises(TypeError, scan, b"", data=b"")
    raises(TypeError, lambda: scan(**{0: b""}))
    raises(TypeError, scan, **{"data\0": b""})
    raises(TypeError, scan, b"", b"")
    raises(TypeError, direct, initial_state=0)
    raises(TypeError, direct, b"", 0, initial_state=0)
    raises(TypeError, merge, ident)
    raises(TypeError, merge, ident, right=ident, left=ident)
    require(direct(b"abc") == (0, 0) and merge(ident, ident) == ident, "recovery")


def lifetime(make):
    if sys.implementation.name != "cpython":
        return
    tables = example(4, "reset", Random(731))
    data = bytes(range(256)) * 257
    expected = reference(tables, data)
    enabled = gc.isenabled()
    gc.disable()
    try:
        before = tuple(sys.getrefcount(t) for t in tables)
        count = sys.getrefcount(data)
        scan, merge, direct = make(*tables)
        refs = tuple(weakref.ref(f) for f in (scan, merge, direct))
        ident = scan(b"")
        answer = scan(data)
        del scan
        require(refs[0]() is None and merge(ident, answer) == expected, "independent merge")
        del merge
        require(refs[1]() is None and direct(data) == expected[0], "independent direct")
        require(before == tuple(sys.getrefcount(t) for t in tables), "table retention")
        require(count == sys.getrefcount(data), "input retention")
        del direct
        require(refs[2]() is None and answer == expected, "result lifetime")
    finally:
        if enabled:
            gc.enable()


def check(binary=None):
    makers = [scanner.compile_scanner]
    if binary is not None:
        makers.append(scanner.load(binary))
    for make in makers:
        invalid(make)
        boundaries(make)
        lifetime(make)
    compare(makers)
    long_walks(makers)
    print("OK", "Python + C" if binary else "Python", "all state counts and split checks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="?")
    parser.add_argument("--build", action="store_true", help="explicitly compile in temporary storage")
    args = parser.parse_args()
    if args.build:
        if args.binary:
            parser.error("choose a binary or --build")
        import build
        with TemporaryDirectory() as temp:
            check(build.build(temp))
    else:
        check(args.binary)
