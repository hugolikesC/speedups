"""Check a display program using ordered replay and a closed-form test pattern."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


class Opaque:
    __slots__ = ("raw",)
    __hash__ = None

    def __init__(self, raw):
        object.__setattr__(self, "raw", raw)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on opaque object")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __repr__ = __bool__ = __iter__ = forbidden


STATES = 13
KEEP = 8
OFF = (0,) * STATES
UP = tuple(min(12, i + 1) for i in range(STATES))
DOWN = tuple(max(0, i - 2) for i in range(STATES))
HOLD = tuple(range(STATES))
# Steps of two on a five-level ring, two entry paths, a fixed point and a pair.
PATTERN = (2, 3, 4, 0, 1, 4, 5, 6, 2, 8, 10, 12, 11)


def scan(piece, offset, state):
    assert type(piece) is tuple and piece
    trace = []
    light = moment = 0
    for t, command in enumerate(piece, 1):
        new = command.raw[state]
        trace.append((offset + t - 1, state, new))
        light += new
        moment += t * new
        state = new
    return state, Opaque((len(trace), light, moment, tuple(trace[:KEEP]), tuple(trace[-KEEP:])))


def join(left, right):
    n, a, x, head, tail = left.raw
    m, b, y, front, back = right.raw
    return Opaque((n + m, a + b, x + y + n*b,
                   (head + front)[:KEEP], (tail + back)[-KEEP:]))


def replay(data, slots, state):
    # Build a chronological log, then calculate statistics independently.
    trace = []
    for slot in slots:
        old = state
        state = data[slot][old]
        trace.append((slot, old, state))
    levels = [row[2] for row in trace]
    return state, (len(levels), sum(levels), sum(map(int.__mul__, range(1, len(levels)+1), levels)),
                   tuple(trace[:KEEP]), tuple(trace[-KEEP:]))


def ring(slot, count, state):
    # Test-only oracle for this specific five-level display pattern.
    def event(i):
        return slot, (state + 2*i) % 5, (state + 2*i + 2) % 5

    light = moment = 0
    for t in range(1, 6):
        visits = (count + 5 - t) // 5
        level = (state + 2*t) % 5
        light += visits * level
        moment += (visits*t + 5*visits*(visits-1)//2) * level
    head = tuple(event(i) for i in range(min(count, KEEP)))
    tail = tuple(event(i) for i in range(max(0, count - KEEP), count))
    return (state + 2*count) % 5, (count, light, moment, head, tail)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(result, expected, identity, where):
    if expected is None:
        assert result is None, where
        return
    assert type(result) is tuple and len(result) == 2, where
    state, report = result
    assert type(report) is Opaque, where
    assert same((state, report.raw), expected), (where, expected, state, report.raw)
    if expected[1][0] == 0:
        assert report is identity, where


def ordinary():
    yield "query", (0, 0, 4)
    yield "repeat", (5, 0, 11)
    for i in range(18):
        yield "query", (i % 6, 23 - i % 5, i % STATES)
        yield "repeat", (i % 9, 2 + 3*i, (5*i) % STATES)
        if i % 4 == 0:
            yield "replace", ((2, OFF), (2, UP), (22, DOWN if i % 8 else HOLD))
        if i % 7 == 0:
            yield "clear", ()
        yield "query", (0, 23, 6)
    yield "replace", tuple((i, HOLD) for i in range(0, 23, 3))
    yield "query", (2, 23, 10)
    yield "replace", ()


def adversarial():
    p = 130
    # Discover the cycle through 7,6,5,4, then enter at a different phase
    # through 9,8,2. The second path meets an existing non-anchor route.
    for start in (7, 9, 12, 10):
        yield "repeat", (p, STATES, start)
    for start in range(STATES):
        for n in (0, 1, 2, 3, 4, 5, 6, 12, 14, 31):
            yield "repeat", (p, n, start)
    for k in (4, 8, 16, 32, 48, 60):
        for delta in (-1, 0, 1):
            yield "repeat", (p, 5*((1 << k) + delta) + 3, 4)
    for i in range(132):
        yield "repeat", (p, (1 << 45) + 7*i, i % 5)
    top = (1 << 63) - 1
    for state in range(5):
        yield "repeat", (p, top, state)
    # Revisit the same clipped suffix after replacing its last position.
    for _ in range(2):
        yield "query", (1, p + 1, 1)
        yield "query", (0, p + 1, 2)
        yield "replace", ((p, OFF), (p, HOLD), (p, DOWN))
        yield "query", (0, p + 1, 2)
        yield "query", (1, p + 1, 1)
        yield "repeat", (p, 31, 4)
        yield "replace", ((p, PATTERN),)
        yield "repeat", (p, top, 3)
        yield "clear", ()
    # More distinct positions than the run cache retains.
    for i in range(p + 1):
        yield "repeat", (i, 2, 1)
    yield "repeat", (0, 2, 1)
    yield "repeat", (p, top, 4)


def audit(base, candidate, name, model, width, operations):
    initial = tuple(map(Opaque, model))
    identity = Opaque((0, 0, 0, (), ()))
    args = initial, scan, join, identity
    opts = dict(width=width, states=STATES)
    engines = (base(*args, **opts), candidate.make(base, *args, **opts))
    totals = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for i, (op, args) in enumerate(operations, 1):
        totals[op] += 1
        expected = None
        if op == "query":
            a, b, state = args
            expected = replay(model, range(a, b), state)
        elif op == "repeat":
            pos, count, state = args
            if count > 100:
                assert model[pos] == PATTERN and 0 <= state < 5
                expected = ring(pos, count, state)
            else:
                expected = replay(model, (pos,)*count, state)
                if model[pos] == PATTERN and state < 5:
                    assert same(expected, ring(pos, count, state))
        elif op == "replace":
            for pos, replacement in args:
                model[pos] = replacement
            args = (tuple((pos, Opaque(value)) for pos, value in args),)
        for tag, engine in zip(("original", "candidate"), engines):
            where = (name, i, tag, op)
            result = getattr(engine, op)(*args)
            verify(result, expected, identity, where)
            if expected is not None:
                saved.append((result, expected, where))
    del engines, engine
    for result, expected, where in saved:
        verify(result, expected, identity, where)
    print(name, totals, "retained", len(saved))


def load(name, path):
    spec = spec_from_file_location(name, path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(original_path, candidate_path):
    if not __debug__:
        raise RuntimeError("Run without -O")
    base = load("original", original_path).Interval
    candidate = load("candidate", candidate_path)
    ordinary_data = [UP, UP, HOLD, DOWN, UP, HOLD, DOWN, OFF]*3
    audit(base, candidate, "ordinary", ordinary_data[:23], 3, ordinary())
    audit(base, candidate, "adversarial", [UP, DOWN]*65 + [PATTERN], 7, adversarial())
    print("PASS for these display programs. Huge counts covered only on the five-state ring.")


if __name__ == "__main__":
    main(*argv[1:])
