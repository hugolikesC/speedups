"""Small exact tests and callback counts for the local interval evaluator."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


class Box:
    """Only the application is allowed to open these immutable values."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def blocked(self, *args):
        raise AssertionError("opaque operation")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = __iter__ = blocked


_NEUTRAL = Box((0, 0, (0, 1, 2)))


def combine(first, second):
    n, total, a = first.value
    m, change, b = second.value
    return Box((n + m, total + change, (b[a[0]], b[a[1]], b[a[2]])))


def scanner(states):
    def scan(piece, offset, state):
        require(type(piece) is tuple and piece and type(offset) is int, "scanner input")
        require(type(state) is int and 0 <= state < states, "scanner state")
        result = _NEUTRAL
        for i, obj in enumerate(piece, offset):
            x = obj.value
            permutation = (1, 0, 2) if (x + state + i) % 2 else (0, 2, 1)
            result = combine(result, Box((1, x - 5*i + 7*state, permutation)))
            state = (state * 2 + x + i) % states
        return state, result
    return scan


def unpack(answer):
    require(type(answer) is tuple and len(answer) == 2, "pair")
    q, data = answer
    require(type(q) is int and type(data) is Box, "state or contribution type")
    n, total, mapping = data.value
    require(type(data.value) is tuple and type(n) is type(total) is int, "nested type")
    require(type(mapping) is tuple and all(type(x) is int for x in mapping), "mapping")
    return q, n, total, mapping


def differential(base, seed, width, states):
    rng = Random(seed)
    initial = tuple(Box(rng.randrange(-9, 10)) for _ in range(101))
    current = list(initial)
    scan = scanner(states)
    args = initial, scan, combine, _NEUTRAL
    ref = base(*args, width=width, states=states)
    tested = make(base, *args, width=width, states=states)
    sibling = make(base, *args, width=width, states=states)
    saved = []
    for turn in range(320):
        q = rng.randrange(states)
        op = rng.randrange(12)
        if op == 0:
            require(tested.clear() is ref.clear() is None, "clear")
        elif op < 4:
            i = rng.randrange(len(current))
            edits = ((i, current[i]), (i, Box(turn)), (i, Box(-turn)),
                     (rng.randrange(len(current)), Box(turn + 3)))
            if turn % 7 == 0:
                edits = tuple((j, Box(turn-j)) for j in range(0, len(current), 2))
            if turn % 11 == 0:
                edits = ()
            for j, obj in edits:
                current[j] = obj
            require(tested.replace(edits) is ref.replace(edits) is None, "replace")
        else:
            if op < 7:
                i = rng.randrange(5)
                count = (0, 1, 2, 3, 7, 14, 37, 512, 2**63-1)[rng.randrange(9)]
                got = tested.repeat(i, count, q)
                want = unpack(ref.repeat(i, count, q))
                if count <= 37:
                    value = _NEUTRAL
                    state = q
                    for _ in range(count):
                        state, part = scan((current[i],), i, state)
                        value = combine(value, part)
                    require(want == unpack((state, value)), "one-step repeat")
            else:
                a, b = sorted((rng.randrange(102), rng.randrange(102)))
                if op == 7:
                    a, b = 0, 101
                elif op == 8:
                    a, b = turn % 5, 95 + turn % 6
                elif op == 9:
                    b = a
                got = tested.query(a, b, q)
                want = unpack(scan(tuple(current[a:b]), a, q) if b > a else (q, _NEUTRAL))
                require(unpack(ref.query(a, b, q)) == want, "independent query")
            require(unpack(got) == want, (seed, width, states, turn))
            if turn % 9 == 0:
                saved.append((got, want))
        if turn % 31 == 0:
            require(unpack(sibling.query(0, 101, q)) == unpack(scan(initial, 0, q)),
                    "engine isolation")
    del ref, tested, sibling
    require(all(unpack(got) == expected for got, expected in saved), "retained replies")


def counts(build):
    calls = positions = joins = 0

    def scan(items, offset, state):
        nonlocal calls, positions
        calls += 1
        positions += len(items)
        return state, sum(items)

    def add(x, y):
        nonlocal joins
        joins += 1
        return x + y

    data = tuple(range(4096))
    engine = build(data, scan, add, 0, width=16)
    # Warm one region, then abandon it and visit disjoint cold ranges.
    for end in range(997, 1013):
        require(engine.query(0, end) == (0, sum(data[:end])), "warming")
    calls = positions = joins = 0
    for lo in range(1024, 4096, 256):
        require(engine.query(lo, lo + 256) == (0, sum(data[lo:lo+256])), "cold")
    cold = calls, positions, joins

    engine.clear()
    calls = positions = joins = 0
    total = sum(data)
    require(engine.query(0, len(data)) == (0, total), "first root")
    for i in range(1, 33):
        engine.replace(((0, i),))
        require(engine.query(0, len(data)) == (0, total + i), "sparse refresh")
    hot = calls, positions, joins

    # A moving edit can hit a fresh large sibling after a split.
    engine.clear()
    calls = positions = joins = 0
    current = list(data)
    current[0] = 32
    for i in (0, 2048, 1024, 3072, 512, 1536, 2560, 3584):
        current[i] += 1
        engine.replace(((i, current[i]),))
        require(engine.query(0, len(data)) == (0, sum(current)), "moving edit")
    moving = calls, positions, joins

    def cycle(piece, offset, state):
        nonlocal calls, positions
        calls += 1
        positions += len(piece)
        for jump in piece:
            state = (state + jump) % 17
        return state, len(piece)

    calls = positions = joins = 0
    machine = build((1,), cycle, add, 0, states=17)
    length = 2**60 + 37
    require(machine.repeat(0, length, 3) == ((3 + length) % 17, length), "cycle")
    return cold, hot, moving, (calls, positions, joins)


def boundaries(base):
    # None is a legitimate contribution. No truth tests on cached outputs.
    def discard(piece, offset, state):
        return (state + len(piece)) % 3, None

    empty = make(base, (), scanner(2), combine, _NEUTRAL, states=2)
    require(unpack(empty.query(0, 0, 1)) == (1, 0, 0, (0, 1, 2)), "empty input")
    null = make(base, (None,) * 17, discard, lambda x, y: None, None, width=3, states=3)
    require(null.query(1, 16, 2) == (2, None), "null result")
    require(null.repeat(1, 2**63-1) == (1, None), "null power")

    # Cross the bounded orbit cache and switch back to an earlier symbol.
    data = tuple(Box(i-17) for i in range(48))
    scan = scanner(5)
    engine = make(base, data, scan, combine, _NEUTRAL, width=5, states=5)
    baseline = base(data, scan, combine, _NEUTRAL, width=5, states=5)
    for i in list(range(48)) + [0, 17]:
        for state in range(5):
            length = 2**40 + 5 * i + state
            require(unpack(engine.repeat(i, length, state)) ==
                    unpack(baseline.repeat(i, length, state)), "orbit eviction")
    for edits in (((0, Box(2)), (0, Box(0)), (47, data[47])), (),
                  ((17, Box(-29)), (0, Box(1)))):
        engine.replace(edits)
        baseline.replace(edits)
        for i in (0, 17, 47):
            require(unpack(engine.repeat(i, 2**40)) == unpack(baseline.repeat(i, 2**40)),
                    "repeat after edit")


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    boundaries(base)
    for seed in (1, 2):
        for width, states in ((1, 1), (3, 4), (7, 5), (16, 1), (256, 2)):
            differential(base, seed, width, states)
    expected = counts(base)
    actual = counts(lambda *args, **kw: make(base, *args, **kw))
    print("scan calls / positions / joins, reference then candidate")
    for name, before, after in zip(("cold", "hot", "moving", "cycle"), expected, actual):
        print(name, before, after)
    require(actual[0] == (12, 3072, 0), "cold partitioning")
    require(actual[1][1] == 2*4096 + 31*16, "split charge")
    print("differential checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
