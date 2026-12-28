"""Differential replay of carton packing, label selection and unused space."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def __new__(cls, value):
        return tuple.__new__(cls, (value,))

    def refuse(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = refuse
    __iter__ = __getitem__ = __len__ = __bool__ = __repr__ = refuse


def read(box):
    return tuple.__getitem__(box, 0)


def pack(piece, offset, used):
    entries = []
    for pos, box in enumerate(piece, offset):
        units, flag = read(box)
        opened = used + units > 19
        used = units if opened else used + units
        entries.append((pos, units, flag, used, opened))
    return used, Opaque(tuple(entries))


def labels(piece, offset, state):
    entries = tuple((pos, read(box)[0]) for pos, box in enumerate(piece, offset)
                    if read(box)[1])
    return state, Opaque(entries) if entries else None


def concatenate(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return Opaque(read(a) + read(b))


def waste(piece, offset, used):
    lost = running = 0
    for box in piece:
        amount = read(box)[0]
        if used + amount > 19:
            lost += 19 - used
            used = 0
        used += amount
        running += lost
    return used, Opaque((len(piece), lost, running))


def combine(a, b):
    n, old, x = read(a)
    m, new, y = read(b)
    return Opaque((n + m, old + new, x + y + old * m))


def exact_waste(units, count):
    # Start with two occupied slots. Solve these two lot sizes directly.
    if count == 0:
        return 2, (0, 0, 0)
    if units == 19:
        return 19, (count, 17, 17 * count)
    assert units == 3
    if count < 6:
        return 2 + 3 * count, (count, 0, 0)
    # Two slots lost on event 6, one each on events 12, 18, 24, ...
    extra = count // 6 - 1
    area = 2 * (count - 5) + extra * (count - 11) - 3 * extra * (extra - 1)
    return 3 * (1 + count % 6), (count, 2 + extra, area)


def oracle(mode, data, op, args):
    if op == "clear":
        return None
    if op == "replace":
        for i, row in args[0]:
            data[i] = row
        return None
    start, stop, used = args
    if mode == "waste":
        assert op == "repeat" and used == 2
        return exact_waste(data[start][0], stop)
    positions = range(start, stop) if op == "query" else [start] * stop
    trace = []
    for i in positions:
        units, flag = data[i]
        if mode == "labels":
            if flag:
                trace.append((i, units))
        else:
            new_carton = units > 19 - used
            if new_carton:
                used = 0
            used += units
            trace.append((i, units, flag, used, new_carton))
    return used, None if mode == "labels" and not trace else tuple(trace)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(reply, expected, location):
    if expected is None:
        if reply is not None:
            raise AssertionError((location, "mutator must return None"))
        return
    if type(reply) is not tuple or len(reply) != 2:
        raise AssertionError((location, "invalid result pair"))
    state, box = reply
    if box is not None and type(box) is not Opaque:
        raise AssertionError((location, "unexpected contribution type"))
    actual = state, None if box is None else read(box)
    if not same(actual, expected):
        raise AssertionError((location, "expected", expected, "received", actual))


def replay(base, make, mode, rows, commands):
    scan, join, identity, states = {
        "pack": (pack, concatenate, Opaque(()), 20),
        "labels": (labels, concatenate, None, 1),
        "waste": (waste, combine, Opaque((0, 0, 0)), 20),
    }[mode]
    data = list(rows)
    init = tuple(map(Opaque, rows)), scan, join, identity
    engines = (base(*init, width=5, states=states),
               make(base, *init, width=5, states=states))
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, command in enumerate(commands, 1):
        op, *args = command
        counts[op] += 1
        expected = oracle(mode, data, op, args)
        if op == "replace":
            args = (tuple((i, Opaque(value)) for i, value in args[0]),)
        for name, engine in zip(("original", "candidate"), engines):
            location = name, mode, step, command
            try:
                reply = getattr(engine, op)(*args)
                verify(reply, expected, location)
            except Exception:
                print("Failure at", location)
                raise
            if expected is not None:
                saved.append((reply, expected, location))
    del engines, engine
    for reply, expected, location in saved:
        verify(reply, expected, ("saved", location))
    print(mode, counts, "saved checks", len(saved))


def ordinary():
    actions = []
    for day in range(12):
        i = (7 * day) % 71
        q = 3 * day % 20
        actions.extend([("query", 0, 83, q), ("query", i, i + 12, q),
                        ("repeat", i, day + 1, q),
                        ("replace", ((i, (day + 1, day % 2 == 0)),)),
                        ("query", i, 83, q), ("repeat", i, day + 1, q)])
        if day in (4, 8):
            actions.append(("clear",))
    return actions


def collisions():
    # Overwrite incoming tags below a retained root, then edit those leaves.
    actions = [("query", 0, 83, 0), ("query", 0, 83, 19),
               ("query", 0, 40, 12), ("query", 0, 20, 3),
               ("query", 0, 10, 8), ("query", 75, 75, 7),
               ("query", 1, 83, 3), ("replace", ())]
    for pos in (6, 7):
        # From state 1, lot size 3 has a seven-step transient and period six.
        for count in (0, 1, 7, 8, 11, 12, 13, 14, 25, 25, 8, 19, 20, 51):
            actions.append(("repeat", pos, count, 1))
    actions.extend([("replace", ((6, (17, True)), (7, (5, False)),
                                  (6, (2, True)), (82, (13, True)))),
                    ("query", 0, 83, 19), ("query", 1, 83, 3),
                    ("repeat", 6, 51, 1), ("repeat", 7, 51, 1)])
    for q in range(20):
        for count in (8, 9, 17, 34, 7, 11):
            actions.append(("repeat", 6, count, q))
    actions.extend(("repeat", i, 31, 1) for i in range(36))
    actions.extend([("repeat", 6, 51, 1), ("clear",), ("query", 0, 83, 19)])
    return actions


def crossings():
    actions = [("query", 0, 83, 0)]
    for stage in range(3):
        actions.extend(("query", start, 83 - end, 0)
                       for start in range(10) for end in range(5))
        actions.append(("repeat", 42, 34, 0))
        actions.append(("replace", ((42, (4, stage == 0)), (82, (1, stage != 0)))))
    actions += [("query", 0, 83, 0), ("clear",), ("query", 2, 82, 0)]
    return actions


def large_counts():
    counts = (0, 5, 6, 7, 8, 11, 12, 13, 2**62, 2**63 - 1, 12, 2**63 - 1)
    batch = [("repeat", 6, n, 2) for n in counts]
    return batch + [("replace", ((6, (19, False)),))] + batch + [
        ("clear",), ("replace", ((6, (3, True)),))] + batch


if __name__ == "__main__":
    original = load("original", sys.argv[1]).Interval
    factory = load("candidate", sys.argv[2]).make
    lots = tuple((3 if i in (6, 7) else 1 + (i * 7) % 19, i % 13 == 0)
                 for i in range(83))
    replay(original, factory, "pack", lots, ordinary())
    replay(original, factory, "pack", lots, collisions())
    replay(original, factory, "labels", lots, crossings())
    replay(original, factory, "waste", lots, large_counts())
