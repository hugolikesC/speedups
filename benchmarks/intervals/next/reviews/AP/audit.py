"""Audit two trusted interval modules using a rotating work station."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, *fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected or changed")

    __eq__ = __lt__ = __bool__ = __repr__ = __setattr__ = forbidden


def _scanner(slots):
    def scan(piece, offset, station):
        if type(piece) is not tuple or not piece:
            raise AssertionError("invalid scan piece")
        jobs = elapsed = flow = 0
        for i, item in enumerate(piece, offset):
            cost, advance, home = item.fields
            if not cost:
                continue
            jobs += 1
            elapsed += cost + i % 5 + 2 * station
            flow += elapsed
            station = 0 if home else (station + advance) % slots
        return station, Box(jobs, elapsed, flow) if jobs else None
    return scan


def _join(a, b):
    if a is None:
        return b
    if b is None:
        return a
    n, t, f = a.fields
    m, u, g = b.fields
    return Box(n + m, t + u, f + g + t * m)


def _range_ref(data, slots, lo, hi, state):
    durations = []
    for i in range(lo, hi):
        cost, advance, home = data[i].fields
        if cost:
            durations.append(cost + i % 5 + 2 * state)
            state = (state + advance) % slots if not home else 0
    if not durations:
        return state, None
    # Each duration contributes once to its own completion and every later one.
    flow = sum(k * d for k, d in enumerate(reversed(durations), 1))
    return state, (len(durations), sum(durations), flow)


def _repeat_ref(data, slots, i, n, state):
    cost, advance, home = data[i].fields
    if not cost or not n:
        return state, None
    base = cost + i % 5
    if home:
        return 0, (n, n * base + 2 * state, base * n * (n + 1) // 2 + 2 * state * n)
    elapsed = flow = 0
    # For each residue modulo slots, sum the arithmetic series of weights.
    for j in range(min(slots, n)):
        times = 1 + (n - 1 - j) // slots
        duration = base + 2 * ((state + j * advance) % slots)
        elapsed += times * duration
        flow += duration * (times * (n - j) - slots * times * (times - 1) // 2)
    return (state + n * advance) % slots, (n, elapsed, flow)


def _verify(reply, want, where):
    if want is None:
        if reply is not None:
            raise AssertionError((where, "expected None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int:
        raise AssertionError((where, "wrong pair or state type"))
    state, obj = reply
    if obj is not None and type(obj) is not Box:
        raise AssertionError((where, "wrong contribution type"))
    fields = None if obj is None else obj.fields
    if fields is not None and (type(fields) is not tuple or any(type(x) is not int for x in fields)):
        raise AssertionError((where, "wrong fields"))
    if (state, fields) != want:
        raise AssertionError((where, "wanted", want, "got", (state, fields)))


def _ordinary():
    yield "query", (0, 0, 11)
    yield "replace", ((),)
    # Identical job object, distinct absolute setup charges.
    for index in (9, 10):
        yield "repeat", (index, 2**63 - 1, 7)
    for laps in range(1, 12):
        yield "repeat", (9, 4 * laps + 3, 7)
    for turn in range(32):
        if turn == 14:
            yield "replace", (((15, Box(7, 4, False)),),)
        if turn == 23:
            yield "clear", ()
        yield "query", (1 + turn % 14, 40 + (turn * 23) % 79, (7 * turn) % 12)
        yield "repeat", (9, (0, 1, 4, 5, 11, 12, 13, 2**63 - 1)[turn % 8], turn % 12)
        if turn % 6 == 0:
            yield "replace", (((9, Box(1, 2, True)), (9, Box(4, 5, turn % 12 == 0))),)
        yield "query", (16, 32 + turn, turn % 3)
    yield "repeat", (9, 2**63 - 1, 7)
    yield "repeat", (10, 2**63 - 1, 7)
    yield "query", (0, 123, 11)


def _adverse():
    # Thirteen leaves, a three-item last leaf and a nonaligned start.
    span = (13, 112, 0)
    yield "query", span
    for j in range(6):
        yield "replace", (((54, Box(3 + j, 1, False)), (55, Box(8 + j, 1, False))),)
        yield "query", span
        yield "repeat", (54, 2**63 - 1, 0)
    # Evict the exact answer while the repeated leaf is bypassing its tree.
    for j in range(1025):
        yield "query", (j % 32, 68 + j // 32, 0)
    yield "query", span
    for positions in ((112,), (111, 111), (110,), (109,), (13, 100), (53, 12)):
        edits = tuple((i, Box(30 + k, 2, False)) for k, i in enumerate(positions))
        yield "replace", (edits,)
        yield "query", span
    for i in range(13, 112, 8):
        yield "replace", (((i, Box(0, 0, False)),),)
    yield "query", span
    yield "clear", ()
    yield "query", span
    yield "replace", (tuple((i, Box(0, 0, False)) for i in range(123)),)
    yield "query", (0, 123, 0)
    yield "repeat", (31, 2**63 - 1, 0)


def _run(base, make, scenario, slots, width):
    items = [Box(2 + i % 9, i % 7 + 1, i == 15) for i in range(123)]
    items[10] = items[9]
    original = tuple(items)
    before = tuple(x.fields for x in original)
    scan = _scanner(slots)
    engines = (base(original, scan, _join, None, width=width, states=slots),
               make(base, original, scan, _join, None, width=width, states=slots))
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for step, (method, args) in enumerate(scenario(), 1):
        counts[method] += 1
        want = None
        if method == "query":
            want = _range_ref(items, slots, *args)
        elif method == "repeat":
            want = _repeat_ref(items, slots, *args)
        elif method == "replace":
            for i, x in args[0]:
                items[i] = x
        for name, obj in zip(("base", "candidate"), engines):
            where = (name, scenario.__name__, step, method)
            result = getattr(obj, method)(*args)
            _verify(result, want, where)
            if want is not None:
                saved.append((result, want, where))
    del obj, engines
    if before != tuple(x.fields for x in original):
        raise AssertionError("input changed")
    for reply, want, where in saved:
        _verify(reply, want, where)
    print(scenario.__name__, counts, "retained replies checked", len(saved))


def main():
    base = _load("interval_base", argv[1]).Interval
    make = _load("interval_subject", argv[2]).make
    _run(base, make, _ordinary, 12, 16)
    _run(base, make, _adverse, 1, 8)
    print("PASS")


if __name__ == "__main__":
    main()
