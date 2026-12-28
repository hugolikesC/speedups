"""Audit ordered interval and repeated-item answers for a packing workflow."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


CAP = 17
WINDOW = 27
MAX_COUNT = (1 << 63) - 1


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __new__(cls, value):
        return tuple.__new__(cls, (value,))

    @property
    def value(self):
        return tuple.__getitem__(self, 0)

    def denied(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = denied
    __bool__ = __iter__ = __getitem__ = denied


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("invalid scan input")
    trace = []
    trays = waste = 0
    for i, item in enumerate(piece, offset):
        size = item.value
        opened = state + size > CAP
        if opened:
            trays += 1
            waste += CAP - state
            state = 0
        trace.append((i, size, state, opened))
        state += size
    return state, Opaque((len(piece), trays, waste,
                          tuple(trace[:WINDOW]), tuple(trace[-WINDOW:])))


def join(a, b):
    m, r, u, head, tail = a.value
    n, s, v, front, back = b.value
    return Opaque((m + n, r + s, u + v,
                   (head + front)[:WINDOW], (tail + back)[-WINDOW:]))


def walk(sizes, lo, hi, state):
    """Independent oracle using the space left in the current tray."""
    left = CAP - state
    lost = []
    placements = []
    for pos in range(lo, hi):
        amount = sizes[pos]
        switch = amount > left
        if switch:
            lost.append(left)
            left = CAP
        left -= amount
        placements.append((pos, amount, CAP - left - amount, switch))
    events = tuple(placements)
    return CAP - left, (hi - lo, len(lost), sum(lost), events[:WINDOW], events[-WINDOW:])


def copies(sizes, index, count, state):
    """Count identical boxes by capacity, independently of transition cycles."""
    size = sizes[index]
    fit, per = (CAP - state) // size, CAP // size
    if count <= fit:
        end, trays, waste = state + size * count, 0, 0
    else:
        full, last = divmod(count - fit - 1, per)
        end, trays = (last + 1) * size, full + 1
        waste = CAP - state - fit * size + full * (CAP - per * size)

    def placement(i):
        if i < fit:
            return index, size, state + i * size, False
        slot = (i - fit) % per
        return index, size, slot * size, slot == 0

    head = tuple(placement(i) for i in range(min(WINDOW, count)))
    tail = tuple(placement(i) for i in range(max(0, count - WINDOW), count))
    return end, (count, trays, waste, head, tail)


def exact(actual, expected, context):
    if type(actual) is not type(expected):
        raise AssertionError((context, type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((context, len(actual), len(expected)))
        for a, b in zip(actual, expected):
            exact(a, b, context)
    elif actual != expected:
        raise AssertionError((context, actual, expected))


def verify(reply, expected, context):
    if expected is None:
        exact(reply, None, context)
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((context, "invalid answer shape"))
    exact((reply[0], reply[1].value), expected, context)


def run(base, make, name, sizes, width, operations):
    data = list(sizes)
    items = tuple(Opaque(x) for x in sizes)
    identity = Opaque((0, 0, 0, (), ()))
    args = (items, scan, join, identity)
    opts = dict(states=CAP + 1, width=width)
    engines = (base(*args, **opts), make(base, *args, **opts))
    tally, saved = Counter(), []
    for turn, request in enumerate(operations):
        method, *params = request
        tally[method] += 1
        if method == "query":
            expected = walk(data, *params)
        elif method == "repeat":
            expected = copies(data, *params)
        elif method == "replace":
            changes, = params
            for index, size in changes:
                data[index] = size
            params = (tuple((i, Opaque(x)) for i, x in changes),)
            expected = None
        elif method == "clear":
            expected = None
        else:
            raise AssertionError(method)
        for source, engine in zip(("base", "candidate"), engines):
            context = (name, turn, source, request)
            try:
                reply = getattr(engine, method)(*params)
            except Exception as exc:
                raise AssertionError((context, "unexpected exception")) from exc
            verify(reply, expected, context)
            if expected is not None:
                saved.append((reply, expected, context))
    del engines, engine
    for reply, expected, context in reversed(saved):
        verify(reply, expected, context)
    print(name, "calls per engine", sum(tally.values()), dict(tally),
          "retained replies rechecked", len(saved))


def ordinary():
    yield "query", 0, 0, 11
    yield "replace", ()
    for turn in range(8):
        start = (turn * 5) % 18
        i = (3 + turn * 7) % 41
        yield "query", 0, 41, start
        yield "query", turn, 37 + turn % 4, start
        yield "repeat", i, 8 + turn, start
        yield "replace", ((i, 1 + turn),)
        yield "repeat", i, 8 + turn, start
        yield "query", turn, 37 + turn % 4, start
        yield "query", i, min(i + 5, 41), start
        if turn == 4:
            yield "clear",
    yield "query", 41, 41, CAP


def adverse():
    # Anchor the size-three cycle at six. State one reaches three before
    # reaching six. A new route thus joins a different rotation of the ring.
    for start, n in ((6, 5), (1, 4), (1, 6), (1, 7), (1, 8), (2, 6), (0, 7)):
        yield "repeat", 19, n, start
    for start in range(CAP + 1):
        for n in (0, 1, 3, 4, 5, 6, 7, 8, 13, MAX_COUNT):
            yield "repeat", 19, n, start
    # Cross the turn-product and exact reply cache limits before revisiting
    # the original route. Exercise every possible remainder.
    for n in range(20, 150):
        yield "repeat", 19, 5 * n + n % 5, 1
    yield "repeat", 19, MAX_COUNT, 1
    yield "repeat", 19, 7, 1

    # Exercise intersecting split ranges, the short cutoff, and the
    # clipped final block. Revisit every range after each change.
    ranges = ((0, 53), (7, 41), (3, 47), (11, 43), (2, 49),
              (4, 44), (17, 25), (17, 26), (31, 53), (3, 47))
    for change in (None, ((19, 8), (19, 3), (19, 5), (52, 10), (32, 1)),
                   tuple((i, 1 + i % 17) for i in range(0, 53, 4)), ((19, 17),)):
        if change is not None:
            yield "replace", change
        yield "repeat", 19, MAX_COUNT, 1
        yield "repeat", 18, 17, 1
        for state in (1, 6, 17):
            for lo, hi in ranges:
                yield "query", lo, hi, state
        yield "repeat", 19, 7, 1
    yield "clear",
    yield "repeat", 19, MAX_COUNT, 6
    yield "query", 1, 53, 6


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(interval_path, candidate_path):
    base = load("base_module", interval_path).Interval
    make = load("candidate_module", candidate_path).make
    run(base, make, "ordinary", tuple(1 + (i * i + i * 5) % 9 for i in range(41)),
        5, ordinary())
    run(base, make, "adverse", (3,) * 53, 4, adverse())
    print("PASS")


if __name__ == "__main__":
    main(argv[1], argv[2])
