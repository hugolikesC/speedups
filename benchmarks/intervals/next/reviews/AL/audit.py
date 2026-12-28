"""Run with paths to the inspected interval.py and candidate.py, in that order."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object used as a key, flag or mutable value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __setattr__ = __delattr__ = forbidden


def callbacks(mode):
    # A zero slot is blank. The phase controls the processing time of a job.
    transitions = (tuple(range(1, 21)) + (11,) + tuple(range(20, 32))
                   if mode == "phase" else (0,))

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        if mode == "override":
            return state, next((x for x in reversed(piece) if x.value), None)
        jobs = elapsed = completion = 0
        for position, item in enumerate(piece, offset):
            if item.value:
                jobs += 1
                elapsed += item.value + position + state
                completion += elapsed
                state = transitions[state]
        result = Opaque((jobs, elapsed, completion)) if jobs else None
        return state, result

    def join(left, right):
        if right is None:
            return left
        if left is None or mode == "override":
            return right
        n, t, c = left.value
        m, u, d = right.value
        return Opaque((n + m, t + u, c + d + t * m))

    return scan, join, len(transitions)


def oracle(mode, rows, op, args):
    a, b, q = args
    if op == "repeat" and b > 1000:
        # Large checks start inside a known ten-step cycle. A duration at
        # zero-based position j contributes to b-j completion times.
        assert mode == "phase" and 11 <= q <= 20 and rows[a] > 0
        elapsed = completion = 0
        for j in range(10):
            visits = (b + 9 - j) // 10
            duration = rows[a] + a + 11 + (q - 11 + j) % 10
            elapsed += visits * duration
            completion += duration * (visits * (b - j) - 5 * visits * (visits - 1))
        return 11 + (q - 11 + b) % 10, (b, elapsed, completion)

    positions = range(a, b) if op == "query" else (a,) * b
    durations = []
    last = None
    for i in positions:
        if rows[i] == 0:
            continue
        last = rows[i]
        durations.append(rows[i] + i + q)
        if mode == "phase":
            q = q + 1 if q < 20 else 11 if q == 20 else q - 1
    if mode == "override" or last is None:
        return q, last
    weighted = sum(j * d for j, d in enumerate(reversed(durations), 1))
    return q, (len(durations), sum(durations), weighted)


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2
    state, result = pair
    assert type(state) is int
    if result is None:
        return state, None
    assert type(result) is Opaque
    value = result.value
    if type(value) is not int:
        assert type(value) is tuple and len(value) == 3
        assert all(type(field) is int for field in value)
    return state, value


def edit_trace():
    n = 53
    # Admit overlapping static ranges at odd and clipped boundaries.
    yield "query", 0, n, 0
    yield "query", 1, n - 1, 0
    for start in range(6):
        for end in (18, 31, 48, 53):
            yield "query", start, end, 0
    yield "replace", ()
    yield "replace", ((50, 7),)
    yield "query", 0, n, 0
    # Build saved flanks in a five-item terminal block while slot 52 masks
    # slot 50 in the override view. Then remove the mask.
    for value in (3, 8, 5, 2):
        yield "repeat", 50, 9, 0
        yield "replace", ((50, value),)
        yield "query", 0, n, 0
    yield "replace", ((52, 0),)
    yield "query", 0, n, 0
    for pos in (19, 50):
        for value in (6, 0, 9):
            yield "replace", ((pos, value + 1), (pos, value))
            yield "query", 0, n, 0
        # Several updates precede repair. A short read must see the first one.
        yield "replace", ((pos, 4),)
        yield "query", pos, pos + 1, 0
        yield "replace", ((pos - 1, 2), (pos + 1, 3))
        yield "repeat", pos, 9, 0
        yield "query", 1, n - 1, 0
        yield "query", 0, n, 0
    yield "replace", ((2, 9), (7, 6), (30, 1))
    yield "query", 6, 48, 0
    yield "replace", tuple((i, 1) for i in (0, 6, 12, 18, 24))
    yield "query", 0, n, 0
    yield "clear",
    yield "query", 0, n, 0
    yield "query", 3, n - 2, 0
    yield "query", n, n, 0
    yield "repeat", 0, 0, 0


def phase_trace():
    yield "query", 2, 10, 32
    # Learn a cycle at phase 15. Two different tails enter it at 11 and 20.
    yield "repeat", 4, 10, 15
    for state, distance in ((0, 15), (32, 17)):
        for length in (8, 9, distance - 1, distance, distance + 1, distance + 10):
            yield "repeat", 4, length, state
    for state in (11, 20, 15, 12):
        for length in (0, 1, 10, 11, 25, 2**40 + 19, 2**63 - 1):
            yield "repeat", 4, length, state
    yield "replace", ((4, 0),)
    yield "repeat", 4, 17, 32
    yield "query", 2, 10, 32
    yield "replace", ((4, 9), (4, 1))
    yield "repeat", 4, 17, 32
    yield "clear",
    # Exceed the exact answer and position cache capacities independently.
    for state in range(33):
        for length in (2, 4, 8, 9):
            yield "repeat", 4, length, state
    for pos in range(130):
        yield "repeat", pos, 1, 12
    yield "repeat", 4, 9, 32
    yield "query", 0, 130, 11


def audit(base, make, mode, rows, trace):
    scan, join, states = callbacks(mode)
    original = tuple(Opaque(x) for x in rows)
    control = base(original, scan, join, None, width=6, states=states)
    candidate = make(base, original, scan, join, None, width=6, states=states)
    model = list(rows)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for step, (op, *args) in enumerate(trace, 1):
        counts[op] += 1
        if op == "replace":
            for i, v in args[0]:
                model[i] = v
            args = [tuple((i, Opaque(v)) for i, v in args[0])]
        elif op != "clear":
            expected = oracle(mode, model, op, args)
        for name, engine in (("reference", control), ("candidate", candidate)):
            result = getattr(engine, op)(*args)
            if op == "replace" or op == "clear":
                assert result is None, (mode, step, name, op)
            else:
                actual = unpack(result)
                assert actual == expected, (mode, step, name, op, args, expected, actual)
                saved.append((step, name, result, expected))
    del engine, control, candidate
    assert tuple(x.value for x in original) == rows
    for step, name, result, expected in saved:
        assert unpack(result) == expected, (mode, step, name, "retained")
    print(mode, counts, "saved replies", len(saved))


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    cls = load("interval", sys.argv[1]).Interval
    factory = load("candidate", sys.argv[2]).make
    jobs = tuple(i + 1 if i in (2, 7, 19, 30, 31, 50, 52) else 0 for i in range(53))
    audit(cls, factory, "plan", jobs, edit_trace())
    audit(cls, factory, "override", jobs, edit_trace())
    audit(cls, factory, "phase", tuple(1 + i % 7 for i in range(130)), phase_trace())
    print("PASS")
