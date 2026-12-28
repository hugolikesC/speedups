"""Differential tests. Pass the original interval.py path as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __lt__ = __bool__ = __repr__ = __setattr__ = forbidden


def scan(piece, offset, state):
    assert type(piece) is tuple and piece and type(offset) is type(state) is int
    total = moment = 0
    for j, token in enumerate(piece):
        links, weight = token.value
        value = weight*(state+1) + offset+j
        total += value
        moment += (j+1)*value
        state = links[(state+offset+j) % len(links)]
    return state, Box((len(piece), total, moment))


def join(first, second):
    n, a, p = first.value
    m, b, q = second.value
    return Box((n+m, a+b, p+q+n*b))


def exact(pair, expected):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and pair[0] == expected[0]
    assert type(pair[1]) is Box and pair[1].value == expected[1].value
    assert all(type(x) is int for x in pair[1].value)


def differential(base, seed, size, width, states):
    rng = Random(seed)

    def item():
        return Box((tuple(rng.randrange(states) for _ in range(states)),
                    rng.randrange(-300, 300)))

    identity = Box((0, 0, 0))
    current = [item() for _ in range(size)]
    spec = tuple(current), scan, join, identity
    old = base(*spec, width=width, states=states)
    new = make(base, *spec, width=width, states=states)
    independent = make(base, *spec, width=width, states=states)
    saved = []

    def query(a, b, s=0):
        expected = scan(tuple(current[a:b]), a, s) if a < b else (s, identity)
        exact(old.query(a, b, s), expected)
        reply = new.query(a, b, s)
        exact(reply, expected)
        saved.append((reply, expected))

    def repeat(i, k, s):
        expected = old.repeat(i, k, s)
        if k <= 256:
            state, contribution = s, identity
            for _ in range(k):
                state, part = scan((current[i],), i, state)
                contribution = join(contribution, part)
            exact(expected, (state, contribution))
        reply = new.repeat(i, k, s)
        exact(reply, expected)
        saved.append((reply, expected))

    def replace(edits):
        assert old.replace(edits) is None and new.replace(edits) is None
        for i, value in edits:
            current[i] = value

    query(0, size)
    replace(())
    if size == 0:
        assert new.clear() is None
        return saved
    for _ in range(48):
        a = rng.randrange(size//3 + 1)
        b = size - rng.randrange(size//3 + 1)
        query(a, b, rng.randrange(states))
    # Reuse one endpoint across distinct disjoint-table split points.
    for i in range(1, min(size, 31)):
        query(1, size-i)
        query(i, size)
    query(size, size, states-1)
    for t in range(55):
        i, s = rng.randrange(size), rng.randrange(states)
        repeat(i, rng.choice((0, 1, 2, 7, states, states+1, 2**63-1)), s)
        if t % 17 == 16:
            assert old.clear() is None and new.clear() is None
        if t % 7 == 0:
            edits = tuple((j, item()) for j in range(0, size, width))
        elif t % 4 == 0:
            edits = ((i, current[i]),)
        else:
            edits = ((i, item()), ((i+1) % size, item()), (i, item()))
        replace(edits)
        if t % 3 and size >= 6:
            query(1, size-2)
            query(2, size-1)
        query(0, size)
        query(0, size)
        repeat(i, 37, s)
        a, b = sorted((rng.randrange(size+1), rng.randrange(size+1)))
        query(a, b, s)
    exact(independent.query(0, size), scan(spec[0], 0, 0))
    return saved


def orbits(base):
    identity = Box((0, 0, 0))
    for links in product(range(3), repeat=3):
        spec = (Box((links, -7)),), scan, join, identity
        old = base(*spec, states=3)
        new = make(base, *spec, states=3)
        for count in (0, 1, 2, 3, 4, 21, 2**63-1, 1, 2, 5, 1023):
            for s in range(3):
                exact(new.repeat(0, count, s), old.repeat(0, count, s))
    # Exercise sparse jumps before discovering a long cycle, then partial
    # walks from the middle of that same cycle after it has been indexed.
    n = 127
    spec = (Box((tuple(range(1, n)) + (0,), 11)),), scan, join, identity
    old = base(*spec, states=n)
    new = make(base, *spec, states=n)
    for k in (126, 63, 127, 129, 2**56+17, 17, 65):
        for s in (0, 73, 1, 126):
            exact(new.repeat(0, k, s), old.repeat(0, k, s))


def null_values(base):
    def take(a, b):
        return a if a is not None else b

    def read(items, offset, state):
        return state, next((x for x in items if x is not None), None)

    data = (None,)*350 + (False,) + (None,)*49
    engine = make(base, data, read, take, None, width=8)
    for i in range(60):
        assert engine.query(i, 330)[1] is None
        assert engine.query(i, 380)[1] is False
    assert engine.query(0, 400)[1] is False
    engine.replace(((350, None),))
    assert engine.query(0, 400)[1] is None
    assert engine.repeat(350, 2**63-1)[1] is None
    engine.replace(((350, True),))
    assert engine.repeat(350, 2**63-1)[1] is True


def local_edits(base):
    def box(v):
        return Box(((0,), v))

    items = [box(i) for i in range(293)]
    engine = make(base, tuple(items), scan, join, Box((0, 0, 0)), width=32)
    for i in (0, 29, 7, 6, 17, 133, 140, 145, 159, 155, 291, 289, 292, 288, 1):
        items[i] = box(-i-3)
        engine.replace(((i, items[i]),))
        for a, b in ((3, 69), (20, 290), (0, 293), (56, 159), (195, 293)):
            exact(engine.query(a, b), scan(tuple(items[a:b]), a, 0))
        for j in range(15):
            exact(engine.query(j, 293-j), scan(tuple(items[j:293-j]), j, 0))


def counts(base, case, candidate):
    calls = visits = joins = 0
    states = 31 if case == "cycle" else 1

    def read(piece, offset, state):
        nonlocal calls, visits
        calls += 1
        visits += len(piece)
        return (state+len(piece)) % states, sum(piece)

    def combine(a, b):
        nonlocal joins
        joins += 1
        return a+b

    data = (3,) if states > 1 else tuple(range(8192))
    args = data, read, combine, 0
    engine = (make(base, *args, states=states) if candidate else
              base(*args, states=states))
    if case == "cycle":
        results = [engine.repeat(0, 2**51-1, i) for i in range(31)]
        assert results == [((i + 2**51-1) % states, 3*(2**51-1)) for i in range(31)]
    elif case == "edits":
        results = [engine.query(0, len(data))]
        for i in range(24):
            engine.replace((((131*i) % len(data), -i-1),))
            results.append(engine.query(0, len(data)))
    elif case == "mixed":
        results = []
        for i in range(32):
            engine.replace(((4096, i),))
            results.append(engine.query(31+i, 8155-i))
            results.append(engine.query(29, 8160))
    else:
        rng = Random(2)
        limit = 192 if case == "ranges" else 3
        results = [engine.query(rng.randrange(1024), 8192-rng.randrange(1024))
                   for _ in range(limit)]
    return results, (calls, visits, joins)


def main(path):
    spec = spec_from_file_location("original", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    saved = []
    for seed in (1, 2):
        for n, width, states in ((0, 128, 1), (1, 1, 2), (23, 4, 5),
                                 (193, 1, 1), (787, 31, 1), (1027, 128, 1),
                                 (151, 7, 13)):
            saved.extend(differential(base, seed, n, width, states))
    orbits(base)
    null_values(base)
    local_edits(base)
    for pair, expected in saved:
        exact(pair, expected)
    print("checked", len(saved), "saved answers, plus orbits and None values")
    print("case answers original / candidate  (scan calls, positions, joins)")
    for case in ("cycle", "ranges", "edits", "mixed", "cold"):
        before, a = counts(base, case, False)
        after, b = counts(base, case, True)
        assert before == after
        print(case, len(after), a, b)


if __name__ == "__main__":
    main(argv[1])
