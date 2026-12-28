"""Two deterministic traces for trusted interval evaluator implementations."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Box(tuple):
    """An immutable, unhashable wrapper for values and pure callbacks."""
    __slots__ = ()
    __hash__ = None

    def __new__(cls, value):
        return tuple.__new__(cls, (value,))

    @property
    def value(self):
        return tuple.__getitem__(self, 0)

    def __call__(self, *args):
        return self.value(*args)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __getitem__ = __iter__ = __bool__ = __len__ = __repr__ = forbidden


def typed(value):
    if type(value) is Box:
        return Box, typed(value.value)
    if type(value) is tuple:
        return tuple, tuple(map(typed, value))
    if value is None or type(value) in (int, bool):
        return type(value), value
    raise AssertionError(f"unexpected type {type(value)}")


def check_piece(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
        raise AssertionError("invalid scan arguments")


def pick_scan(piece, offset, state):
    check_piece(piece, offset, state)
    rows = []
    for pos, item in enumerate(piece, offset):
        sku, units = item.value
        rows.append((pos, sku, units, units == 0))
    return 0, Box(tuple(rows))


def pick_join(left, right):
    if left is None:
        return right
    if right is None:
        return left
    return Box(left.value + right.value)


def manifest(items):
    yield "query", 51, 51
    yield "query", 0, 51
    yield "query", 0, 51
    yield "query", 1, 51
    for start in range(10):
        for stop in range(51, 43, -1):
            yield "query", start, stop
    yield "replace", ()
    yield "replace", ((50, items[50]),)
    yield "repeat", 50, 19
    yield "replace", ((50, items[1]), (0, items[3]), (50, Box((90, 0))))
    yield "repeat", 50, 19
    yield "query", 0, 51
    for changed in (4, 5):
        edits = tuple((4 * i, Box((33 + i, changed))) for i in range(changed))
        yield "replace", edits
        yield "query", 0, 51
        yield "query", 3, 50
        yield "query", 0, 8
        yield "query", 1, 8
        yield "repeat", 0, 2
    yield "clear",
    yield "query", 0, 51
    for count in (0, 1, 2, 8, 9, 19):
        yield "repeat", 50, count


# A packing carousel starts up, then runs a seven-station loop.
# A restart follows two other positions. The parked state is absorbing.
NEXT = (*range(1, 18), 11, 19, 14, 20)
MAX_COUNT = (1 << 63) - 1


def summary(ticks, units, area):
    # A single idle tick is a legitimate contribution distinct from identity.
    return None if (ticks, units, area) == (1, 0, 0) else Box((ticks, units, area))


def pack_scan(piece, offset, state):
    check_piece(piece, offset, state)
    units = area = 0
    for pos, item in enumerate(piece, offset):
        move, rate = item.value
        units += rate * (pos + 1 + state)
        area += units
        if move:
            state = NEXT[state]
    return state, summary(len(piece), units, area)


def pack_join(left, right):
    m, x, a = (1, 0, 0) if left is None else left.value
    n, y, b = (1, 0, 0) if right is None else right.value
    return summary(m + n, x + y, a + b + n * x)


def progression(item, pos, count, state):
    """Independent arithmetic sums for long runs of this specific machine."""
    move, rate = item
    if not move or state == 20:
        prefix, loop = (), (state,)
    elif state < 11:
        prefix, loop = tuple(range(state, 11)), tuple(range(11, 18))
    elif state < 18:
        prefix, loop = (), (*range(state, 18), *range(11, state))
    else:
        prefix, loop = tuple(range(state, 20)), (14, 15, 16, 17, 11, 12, 13)
    period = len(loop)
    units = area = 0
    for tick, station in enumerate(prefix + loop):
        copies = 1 if tick < len(prefix) else 1 + (count - 1 - tick) // period
        load = rate * (pos + 1 + station)
        units += copies * load
        area += load * (copies * (count - tick) - period * copies * (copies - 1) // 2)
    return loop[(count - len(prefix)) % period], Box((count, units, area))


def carousel(items):
    yield "query", 137, 137, 18
    yield "query", 0, 137, 18
    for pos, counts in ((7, (0, 1, 2, 8, 9, 11, 17, 18, 19, 37, 36, 37)),
                        (11, (18, 19, 37, 38, MAX_COUNT))):
        for count in counts:
            yield "repeat", pos, count, 0
    for state in (*range(11, 21), *range(11)):
        for count in (40, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, MAX_COUNT, (1 << 61) + state):
            yield "repeat", 11, count, state
    for j in range(42):
        yield "repeat", 11, 7 * (30 + j) + j % 7, 11 + j % 7
    yield "query", 7, 44, 19
    yield "replace", ((11, items[7]), (8, items[7]), (11, Box((False, 0))))
    for count in (1, 2, 9, MAX_COUNT):
        yield "repeat", 11, count, 0
    yield "query", 7, 44, 19
    yield "query", 11, 12, 20
    yield "repeat", 7, 37, 0
    yield "clear",
    yield "repeat", 11, MAX_COUNT, 0
    yield "query", 7, 44, 19
    yield "replace", ((11, Box(items[11].value)),)
    yield "repeat", 11, MAX_COUNT, 0
    for pos in range(len(items)):
        yield "repeat", pos, 2 + pos % 9, pos % 21
    yield "repeat", 11, MAX_COUNT, 0
    yield "query", 0, 137, 18


def reference(data, packing, method, *args):
    if method == "replace":
        for index, value in args[0]:
            data[index] = value.value
        return None
    if method == "clear":
        return None
    start, stop = args[:2]
    state = args[2] if len(args) == 3 else 0
    if method == "repeat" and stop > 512:
        return progression(data[start], start, stop, state)
    positions = range(start, stop) if method == "query" else (start,) * stop
    if not packing:
        rows = tuple((i, *data[i], not data[i][1]) for i in positions)
        return 0, Box(rows) if rows else None
    units = area = 0
    for j, pos in enumerate(positions):
        move, rate = data[pos]
        load = (1 + pos + state) * rate
        units += load
        area += (len(positions) - j) * load
        if move and state != 20:
            state = 11 if state == 17 else 14 if state == 19 else state + 1
    if len(positions) == 1 and units == 0:
        return state, None
    return state, Box((len(positions), units, area))


def verify(tag, actual, expected):
    if typed(actual) != expected:
        raise AssertionError(f"{tag} expected {expected!r}, got {typed(actual)!r}")


def exercise(base, make, trace):
    packing = trace is carousel
    if packing:
        palette = tuple(Box((i != 0, i + 1)) for i in range(6))
        items = tuple(palette[i % 6] for i in range(137))
        scan, join, identity, width, states = pack_scan, pack_join, Box((0, 0, 0)), 5, 21
    else:
        items = tuple(Box((i % 13, i % 7)) for i in range(51))
        scan, join, identity, width, states = pick_scan, pick_join, None, 4, 1
    data = [v.value for v in items]
    params = items, Box(scan), Box(join), identity
    engines = (("base", base(*params, width=width, states=states)),
               ("candidate", make(base, *params, width=width, states=states)))
    counts = Counter()
    saved = []
    for step, (method, *args) in enumerate(trace(items), 1):
        counts[method] += 1
        expected = typed(reference(data, packing, method, *args))
        for name, engine in engines:
            tag = f"{trace.__name__} {name} operation {step} {method}"
            answer = getattr(engine, method)(*args)
            verify(tag, answer, expected)
            empty = ((method == "query" and args[0] == args[1])
                     or (method == "repeat" and args[1] == 0))
            if empty and answer[1] is not identity:
                raise AssertionError(f"{tag} did not return the supplied identity")
            if method in ("query", "repeat"):
                saved.append((tag, answer, expected))
    del engine, engines
    for tag, answer, expected in saved:
        verify("saved " + tag, answer, expected)
    print(trace.__name__, sum(counts.values()), "calls per engine", dict(counts),
          len(saved), "saved replies rechecked")


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    _, base_path, candidate_path = sys.argv
    original = load("interval", base_path).Interval
    factory = load("candidate", candidate_path).make
    for item in ((True, 6), (False, 1), (False, 0)):
        for s in range(21):
            for n in (33, 64):
                direct = reference([item] * 12, True, "repeat", 11, n, s)
                verify("arithmetic cross-check", progression(item, 11, n, s), typed(direct))
    exercise(original, factory, manifest)
    exercise(original, factory, carousel)
    print("PASS on two traces only. Weighted totals can hide some order errors.")
