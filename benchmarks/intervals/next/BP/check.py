"""Differential checks and callback counts. Supply interval.py as argv[1]."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Unhashable payload or ordered summary. Only callbacks open it."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque access")

    __eq__ = __ne__ = __lt__ = __bool__ = __repr__ = __setattr__ = forbidden


def combine(a, b):
    # Concatenation shifts each position in the right operand by the left length.
    n, s, m = a.value
    k, t, weight = b.value
    return Box((n + k, s + t, m + weight + n*t))


def scanner(states):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        total = moment = 0
        for j, box in enumerate(piece):
            pos = offset + j
            value = (state + 1) * box.value - pos
            total += value
            moment += (j + 1) * value
            state = (3*state + box.value + pos + 1) % states
        return state, Box((len(piece), total, moment))
    return scan


def reference(model, indices, state, states):
    values = []
    for i in indices:
        x = model[i].value
        values.append(x * (state + 1) - i)
        state = (x + i + 1 + 3*state) % states
    return state, (len(values), sum(values), sum(j*x for j, x in enumerate(values, 1)))


def exact(pair, expected):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and type(pair[1]) is Box
    assert (pair[0], pair[1].value) == expected


def mixed(base, seed):
    rng = Random(seed)
    saved = []
    for n, w, states in ((0, 2, 1), (1, 1, 2), (67, 1, 5), (103, 13, 1),
                         (129, 7, 6), (95, 256, 3), (271, 16, 9)):
        model = [Box(rng.randrange(-10, 11)) for _ in range(n)]
        unit = Box((0, 0, 0))
        args = tuple(model), scanner(states), combine, unit
        engines = (make(base, *args, width=w, states=states),
                   base(*args, width=w, states=states))
        for step in range(180):
            choice = rng.randrange(10) if n else 0
            state = rng.randrange(states)
            if choice < 5:
                lo = rng.randrange(n + 1)
                hi = rng.randrange(lo, n + 1)
                if choice == 0:
                    lo, hi = 0, n
                want = reference(model, range(lo, hi), state, states)
                for engine in engines:
                    pair = engine.query(lo, hi, state)
                    exact(pair, want)
                    if lo == hi:
                        assert pair[1] is unit
                    if step % 23 == 0:
                        saved.append((pair, want))
            elif choice < 7:
                pos, count = rng.randrange(n), rng.randrange(100)
                want = reference(model, [pos]*count, state, states)
                for engine in engines:
                    exact(engine.repeat(pos, count, state), want)
            elif choice < 9:
                updates = [(rng.randrange(n), Box(rng.randrange(-50, 50)))
                           for _ in range(rng.randrange(10))]
                if updates:
                    i = updates[0][0]
                    updates += [(i, model[i]), (i, Box(-step))]
                for engine in engines:
                    assert engine.replace(tuple(updates)) is None
                for i, value in updates:
                    model[i] = value
            else:
                for engine in engines:
                    assert engine.clear() is None
    for pair, expected in saved:
        exact(pair, expected)


def revisions(base):
    model = [Box(i - 123) for i in range(400)]
    engines = [make(base, tuple(model), scanner(s), combine, Box((0, 0, 0)),
                    width=11, states=s) for s in (1, 7)]
    saved = []
    for step in range(26):
        points = [9, 10, 70, 152, 189, 388]
        if step > 3:
            points.extend((13 + step, 390 - step))
        if step == 19:
            points = list(range(100, 350))
        for positions in (points[::2], points[1::2]):
            edits = tuple((i, Box(step*31 + i)) for i in positions)
            for i, item in edits:
                model[i] = item
            for engine in engines:
                assert engine.replace(edits) is None
        for engine, states in zip(engines, (1, 7)):
            for a, b in ((0, 400), (9, 389), (0, 8), (12, 152), (75, 150)):
                start = states - 1
                want = reference(model, range(a, b), start, states)
                pair = engine.query(a, b, start)
                exact(pair, want)
                exact(engine.query(a, b, start), want)
                saved.append((pair, want))
            if step == 20:
                engine.clear()
    del engines, engine
    for pair, want in saved:
        exact(pair, want)


def powers(base):
    items = tuple(Box(i) for i in range(520))
    unit = Box((0, 0, 0))
    engine = make(base, items, scanner(2), combine, unit, states=2)
    for i, box in enumerate(items):
        exact(engine.repeat(i, 1), (1, (1, 0, 0)))
    for x in (8, -12, 4):
        assert engine.replace(((4, Box(1)), (4, Box(x)))) is None
        for count in (0, 1, 2, 3, 64, 129, 1 << 62, 2**63 - 1):
            # At index 4 each of these even items toggles state.
            a, b = x - 4, 2*x - 4
            m, r = divmod(count, 2)
            total = m*(a+b) + r*a
            moment = a*m*m + b*m*(m+1) + r*(2*m+1)*a
            exact(engine.repeat(4, count), (r, (count, total, moment)))


def audit(base, use_candidate):
    work = [0, 0, 0]
    rng = Random(1)

    def scan(piece, offset, state):
        work[0] += len(piece)
        work[1] += 1
        return state, sum(piece)

    def join(a, b):
        work[2] += 1
        return a + b

    n = 8192
    model = list(range(n))
    args = (tuple(model), scan, join, 0)
    engine = make(base, *args, width=64) if use_candidate else base(*args, width=64)
    phases = []
    for label, rounds in (("cold", 1), ("learn", 2), ("steady", 16),
                          ("drift", 8), ("scattered", 1), ("random", 12)):
        work[:] = [0, 0, 0]
        for j in range(rounds):
            points = list(range(31, n, 1024))
            if label == "cold":
                points = []
            if label == "drift":
                points.append(220 + 91*j)
            if label == "scattered":
                points = list(range(11, n, 128))
            if label == "random":
                points = [start + int(rng.random()*1024) for start in range(0, n, 1024)]
            edits = tuple((i, model[i] + 4) for i in points)
            for i, item in edits:
                model[i] = item
            assert engine.replace(edits) is None
            assert engine.query(0, n) == (0, sum(model))
        phases.append(tuple(work))
        print(label, rounds, *work)
    return phases


def state_churn(base, use_candidate):
    # More active states than the bounded caches. Every input stays live.
    count = 0

    def scan(piece, offset, state):
        nonlocal count
        count += len(piece)
        return state, len(piece)*state

    args = (tuple(range(256)), scan, int.__add__, 0)
    ctor = (lambda *args, **kw: make(base, *args, **kw)) if use_candidate else base
    engine = ctor(*args, width=16, states=40)
    for _ in range(2):
        for state in range(40):
            assert engine.query(0, 256, state) == (state, 256*state)
    print("state churn", 80, count)


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        mixed(base, seed)
    revisions(base)
    powers(base)
    print("phase queries scanned-items scans joins")
    for flag in (False, True):
        print("candidate" if flag else "original")
        phases = audit(base, flag)
        if flag:
            assert phases[2] == (128, 128, 256)
        state_churn(base, flag)
    print("All checks passed")


if __name__ == "__main__":
    main(argv[1])
