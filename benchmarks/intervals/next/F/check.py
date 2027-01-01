"""Run with python3 -B -bb check.py path/to/trusted/interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    return source


make = load("candidate", Path(__file__).with_name("candidate.py")).make


def require(ok, why):
    if not ok:
        raise AssertionError(why)


class Box:
    """Only the application and its reference are allowed to read the payload."""
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def deny(self, *args):
        raise AssertionError("opaque object used as data by evaluator")

    __eq__ = __lt__ = __bool__ = __iter__ = __len__ = __setattr__ = deny


def differential(base, width, states, seed):
    rng = Random(seed)
    n = 173
    data = [Box(rng.randrange(-7, 8)) for _ in range(n)]
    unit = Box(())

    def trace(indexed_items, state):
        log = []
        for pos, item in indexed_items:
            value = item.payload
            log.append((pos, state, value))
            state = (state * (value + 2) + pos + value) % states
        return state, tuple(log)

    def scan(piece, offset, state):
        require(type(piece) is tuple and len(piece) > 0, "scan argument")
        end, log = trace(enumerate(piece, offset), state)
        return end, Box(log)

    def join(left, right):
        return Box(left.payload + right.payload)

    args = tuple(data), scan, join, unit
    views = (base(*args, width=width, states=states),
             make(base, *args, width=width, states=states))
    saved = []

    def check(reply, want):
        require(type(reply) is tuple and len(reply) == 2, "pair")
        end, value = reply
        require(type(end) is int and end == want[0], "outgoing state")
        require(type(value) is Box and type(value.payload) is tuple, "contribution type")
        require(value.payload == want[1], ("order or offset", width, states))
        if not want[1]:
            require(value is unit, "empty identity")

    def ask(lo, hi, state=0, repeated=False):
        positions = [lo] * hi if repeated else range(lo, hi)
        want = trace(((i, data[i]) for i in positions), state)
        for view in views:
            f = view.repeat if repeated else view.query
            answer = f(lo, hi, state)
            check(answer, want)
            saved.append((answer, want))

    def edit(changes):
        for view in views:
            require(view.replace(changes) is None, "replace")
        for i, value in changes:
            data[i] = value

    def clear():
        for view in views:
            require(view.clear() is None, "clear")

    ask(0, n)
    ask(n, n)
    ask(n - 1, 0, states - 1, True)
    edit(())
    edit(((91, Box(6)), (91, Box(-5)), (72, data[72])))
    ask(0, n)
    for j in range(28):
        ask(j, j + 109, j % states)
        ask(7, 55 + j, states - 1)
        ask(3, 2 + j, j % states, True)
    for j in range(12):
        ask(37 - j, 81 + j, (3 * j) % states)
    for i in (0, n - 1, 72, 3, 57, 57, 57, 12, 80, 42):
        edit(((i, Box(i - 4)),))
        ask(0, n)
        ask(4, n - 5)
        ask(6, n - 7)
        ask(25, 93)
        ask(i, 24, states - 1, True)
    for _ in range(256):
        choice = rng.randrange(16)
        state = rng.randrange(states)
        if choice == 0:
            clear()
        elif choice < 4:
            edit(tuple((rng.randrange(n), Box(rng.randrange(21))) for _ in range(choice * 3)))
        elif choice < 7:
            ask(rng.randrange(n), rng.randrange(70), state, True)
        else:
            a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            ask(a, b, state)
            if choice == 7:
                ask(a, b, state)
            if choice == 8:
                ask(0, n, state)
    edit(tuple((i, Box(-i)) for i in reversed(range(n))))
    ask(0, n)
    clear()
    ask(0, n)
    for reply, want in saved:
        check(reply, want)


def repetition(base):
    def cost(rows, offset, state):
        value = 0
        for i, x in enumerate(rows, offset):
            value += x * (i + 1) + state
            state = (state + 1) % 7
        return state, value

    items = tuple(range(81))
    engine = make(base, items, cost, int.__add__, 0, states=7)
    counts = (0, 1, 2, 3, 57, (1 << 32) + 35, (1 << 63) - 1)
    for item in (37, -900):
        engine.replace(((37, item),))
        for state in range(7):
            for n in counts:
                periods, rest = divmod(n, 7)
                value = n * item * 38 + periods * 21 + sum((state + j) % 7 for j in range(rest))
                got = engine.repeat(37, n, state)
                require(type(got) is tuple and all(type(x) is int for x in got), "repeat types")
                require(got == ((state + n) % 7, value), "large repeat")
    for i in range(len(items)):
        engine.repeat(i, 5)
    for n in range(151):
        require(engine.repeat(0, n)[0] == n % 7, "power eviction")


def multiple_cycles(base):
    # Several trees merge into the same loop. Actions are permutations of three slots.
    to = (1, 2, 3, 1, 2, 5, 7, 8, 6, 7, 4)
    perm = ((1, 0, 2), (2, 0, 1), (2, 1, 0))
    unit = (0, 1, 2)

    def join(left, right):
        return tuple(right[i] for i in left)

    def scan(rows, pos, state):
        result = unit
        for i in range(len(rows)):
            result = join(result, perm[(state + pos + i) % 3])
            state = to[state]
        return state, result

    args = (None, None), scan, join, unit
    views = base(*args, states=len(to)), make(base, *args, states=len(to))
    for start in (0, 10, 9, 5, 6, 4, 3, 1, 2, 8, 7):
        # Repeat the entire (state, action) until the full answer itself recurs.
        sequence = []
        state, action = start, unit
        while (state, action) not in sequence:
            sequence.append((state, action))
            action = tuple(perm[(state + 1) % 3][i] for i in action)
            state = to[state]
        first = sequence.index((state, action))
        for count in ((1 << 63) - 1, *range(19), (1 << 45) + 1):
            j = count if count < first else first + (count - first) % (len(sequence) - first)
            for view in views:
                got = view.repeat(1, count, start)
                require(type(got) is tuple and type(got[1]) is tuple, "permutation types")
                require(got == sequence[j], ("permutation order", start, count))


def boundaries(base):
    empty = make(base, (), lambda p, i, s: (s, None), lambda a, b: None, None)
    require(empty.query(0, 0) == (0, None), "empty collection")
    scan = lambda rows, pos, s: (0, None)
    view = make(base, (None,) * 90, scan, lambda a, b: None, None, width=8)
    for i in range(60):
        require(view.query(i, i + 30) == (0, None), "None contribution")
    def booleans(piece, pos, state):
        return 0, any(value is True for value in piece)
    view = make(base, (1,) * 160, booleans, lambda a, b: a or b, False, width=16)
    for value in (1, True, 1, True):
        view.replace(((43, value),))
        for lo, hi in ((0, 160), (8, 95), (0, 49)):
            require(view.query(lo, hi)[1] is (value is True), "bool versus int")


def accounting(base, kind, new):
    visits = calls = joins = 0
    states = {"extend": 5, "orbit": 31}.get(kind, 1)

    def scan(piece, offset, state):
        nonlocal calls, visits
        calls += 1
        visits += len(piece)
        return (state + len(piece)) % states, sum(piece)

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    data = list(range(4096))
    args = tuple(data), scan, join, 0
    strided = kind in ("strided", "capacity")
    width = 32 if strided else 128
    factory = lambda *args, **kwargs: make(base, *args, **kwargs)
    view = (factory if new else base)(*args, width=width, states=states)
    if kind == "orbit":
        count = (1 << 63) - 1
        require(view.repeat(3, count, 2) == ((2 + count) % states, 3 * count), "orbit")
        return visits, calls, joins
    if kind == "slide":
        spans = ((i, i + 1024) for i in range(512))
    elif kind == "extend":
        spans = ((256 - i // 2, 263 + (i + 1) // 2) for i in range(256))
    elif strided:
        starts = (0, 2048) * 16 if kind == "strided" else tuple(range(0, 3072, 256)) * 3
        spans = iter([(0, 257)] + [(i, i + 256) for i in starts])
    elif kind == "churn":
        spans = iter([(25, 4045), (27, 4046)] + [(27, 4046)] * 16)
    else:
        spans = ((i, i + 512) for i in range(0, 4096, 512))
    for num, (lo, hi) in enumerate(spans):
        if strided and num >= 2:
            view.replace(((4095, -num),))
            data[4095] = -num
        if kind == "churn" and num >= 2:
            view.replace(((2048, -num),))
            data[2048] = -num
        want = (hi % states, sum(data[lo:hi]))
        require(view.query(lo, hi, lo % states) == want, (kind, num))
    return visits, calls, joins


if __name__ == "__main__":
    base = load("interval_reference", sys.argv[1]).Interval
    for width in (1, 8, 24, 64, 129, 1024):
        for states in (1, 5):
            differential(base, width, states, 1 if states == 1 else 2)
    repetition(base)
    multiple_cycles(base)
    boundaries(base)
    print("case    reference and candidate (items scanned, scan calls, joins)")
    for name in ("slide", "extend", "churn", "disjoint", "strided", "capacity", "orbit"):
        print(name, accounting(base, name, False), accounting(base, name, True))
    print("ok")
