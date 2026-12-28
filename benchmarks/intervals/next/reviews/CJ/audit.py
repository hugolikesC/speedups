"""Compare two trusted interval modules with literal playback of a packing line."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Packet:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected, compared or changed")

    __setattr__ = __delattr__ = __bool__ = __eq__ = __lt__ = __iter__ = forbidden


def command(i):
    # Carousel advance, number of units, fragile packing instruction.
    return Packet((1 + i % 6, 1 + i % 83, i % 3 == 0))


def _callbacks(stations, display, empty):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        assert type(offset) is int and type(state) is int
        log, latest = [], empty
        for pos, item in enumerate(piece, offset):
            if item.fields:
                step, units, fragile = item.fields
                if display:
                    latest = item
                else:
                    log.append((pos, state, units, fragile))
                state = (state + step) % stations
        return state, latest if display else Packet(tuple(log))

    def join(left, right):
        if display:
            return right if right.fields else left
        return Packet(left.fields + right.fields)

    return scan, join


def _oracle(rows, op, args, stations, display):
    if op == "replace":
        for pos, item in args[0]:
            rows[pos] = item.fields
        return None
    if op == "clear":
        return None
    i, end, q = args
    if op == "repeat" and display:
        # Repeating one active instruction leaves that instruction on display.
        item = rows[i]
        return ((q + end * item[0]) % stations, item) if end and item else (q, ())
    path = range(i, end) if op == "query" else (i,) * end
    log, last = [], ()
    for p in path:
        data = rows[p]
        if data:
            last = data
            log.append((p, q) + data[1:])
            q = (q + data[0]) % stations
    return q, last if display else tuple(log)


def _same(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(_same(a, b) for a, b in zip(x, y))
    return x == y


def _verify(got, want):
    if want is None:
        return got is None
    return (type(got) is tuple and len(got) == 2 and type(got[1]) is Packet
            and _same((got[0], got[1].fields), want))


def _ordinary(n, width, display):
    # Each counter programs a different number of cartons at the same station.
    for i in range(n):
        yield "repeat", (i, 17 + i % 15, i % 7)
    for t in range(48):
        i = (t * 17) % n
        q = t % 7
        a = (3 * t) % 40
        yield "query", (a, n - t % 14, q)
        yield "repeat", (i, 23, q)
        yield "replace", (((i, Packet(())), (i, command(900 + t))),)
        yield "repeat", (i, 23, q)
        yield "query", (a, n - t % 14, q)
        if t in (18, 37):
            yield "clear", ()
    if display:
        for item in (command(100), command(101), Packet(()), command(998)):
            yield "replace", (((4, item),),)
            for count in (0, 1 << 60, (1 << 63) - 1):
                yield "repeat", (4, count, 5)


def _stress(n, w, display):
    # Activate the partial-window layout before any write, then edit a boundary.
    full = ("query", (0, n, 0))
    yield "replace", ((),)
    yield "query", (n, n, 0)
    yield "repeat", (n - 1, 0, 0)
    for i in range(71):
        yield "query", (i, n - 2, 0)
    for i in range(4):
        yield "replace", (((2, command(55 + i)), (3, command(70 + i))),)
        yield full
        yield "query", (1, n - 2, 0)
    yield "clear", ()
    yield full

    # Eight blocks, including the clipped tail and two adjacent pairs.
    starts = tuple(b * w for b in (0, 1, 4, 5, 10, 20, 35, 36))
    ends = tuple(min(p + w, n) - 1 for p in starts)
    groups = (starts + ends, starts, ends, (ends[-1],), (20 * w + 4,),
              (35 * w + 1,), (starts[2], ends[-1]), (24 * w + 1,))
    for t, group in enumerate(groups):
        updates = tuple((p, command(1000 + p + t)) for p in group)
        yield "replace", (updates,)
        yield full
        # Two stale blocks may straddle this window, neither fully covered.
        yield "query", (20 * w + 2, 35 * w + 3, 0)
        yield "repeat", (ends[-1], 5, 0)
        yield full
    yield "query", (1, n, 0)

    # Unchanged right winners can terminate repair early. Reveal the left later.
    for p in (1, 12, 33, n - 2, 0):
        yield "replace", (((p, command(501 + p)),),)
        yield full
        yield "query", (0, p + 1, 0)
    yield "replace", (tuple((p, Packet(())) for p in range(n - 4, n)),)
    yield full
    yield "query", (n - w, n, 0)
    yield "replace", (tuple((p, command(2 * p)) for p in range(0, n, 2 * w)),)
    for j in range(5):
        yield full
        yield "replace", (((w, command(j)), (w, command(80 + j))),)
    kept = command(300)
    yield "replace", (((w, kept),),)
    yield full
    yield "repeat", (w, 29, 0)
    yield "replace", (((w, Packet(())), (w, kept)),)
    yield full
    yield "repeat", (w, 29, 0)
    yield "clear", ()
    yield full


def _ramp(base, make):
    # Capacity grows for the first five passes, then stops changing. A
    # correct final state alone would miss errors in the number of passes.
    def scan(piece, offset, q):
        units = 0
        for pos, item in enumerate(piece, offset):
            units += (item.fields + pos) * (q + 1)
            q = min(5, q + 1)
        return q, Packet(units)

    def join(a, b):
        return Packet(a.fields + b.fields)

    args = (Packet(0), Packet(0), Packet(6)), scan, join, Packet(0)
    engines = base(*args, states=6), make(base, *args, states=6)
    saved = []
    for weight in (6, 17, 3):
        if weight != 6:
            for engine in engines:
                if engine.replace(((2, Packet(8)), (2, Packet(weight)))) is not None:
                    raise AssertionError("ramp mutation result")
        for q in range(6):
            for count in (0, 4, 19, 2**61 + 37, 2**63 - 1):
                t = min(5 - q, count)
                factor = t * (2 * q + t + 1) // 2 + (count - t) * 6
                expected = q + t, (weight + 2) * factor
                for engine in engines:
                    result = engine.repeat(2, count, q)
                    if not _verify(result, expected):
                        raise AssertionError(("ramp", weight, q, count, expected))
                    saved.append((result, expected))
    if not all(_verify(r, e) for r, e in saved):
        raise AssertionError("saved ramp reply changed")
    print("ramp", len(saved) // 2, "repetitions, 2 replacements")
    return len(saved) // 2 + 2


def _run(base, make, profile, n, width, stations, display):
    initial = tuple(command(i) for i in range(n))
    model = [item.fields for item in initial]
    empty = Packet(())
    scan, join = _callbacks(stations, display, empty)
    opts = dict(width=width, states=stations)
    engines = (base(initial, scan, join, empty, **opts),
               make(base, initial, scan, join, empty, **opts))
    counts, saved = Counter(), []
    name = profile.__name__.lstrip("_") + (" display" if display else " log")
    for turn, (op, args) in enumerate(profile(n, width, display), 1):
        counts[op] += 1
        expected = _oracle(model, op, args, stations, display)
        for who, engine in zip(("original", "candidate"), engines):
            where = f"{name} operation {turn} {op} in {who}"
            try:
                result = getattr(engine, op)(*args)
                if not _verify(result, expected):
                    raise AssertionError("wrong value or type")
                if expected is not None:
                    saved.append((result, expected, where))
            except Exception as exc:
                raise AssertionError(where) from exc
    del engine, engines
    for result, expected, where in saved:
        if not _verify(result, expected):
            raise AssertionError("saved reply changed at " + where)
    print(name, dict(counts), "saved replies checked", len(saved))
    return sum(counts.values())


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(source, candidate):
    base = _load("trusted_interval", source).Interval
    make = _load("trusted_candidate", candidate).make
    total = 0
    for display in (False, True):
        total += _run(base, make, _ordinary, 109, 9, 7, display)
        total += _run(base, make, _stress, 401, 11, 1, display)
    total += _ramp(base, make)
    print("PASS", total, "operations per implementation")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
