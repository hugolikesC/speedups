"""Differential test for ordered three-lane switch plans. Use two trusted modules."""

import importlib.util
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def denied(self, *args):
        raise AssertionError("unexpected opaque value operation")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = denied
    __setattr__ = __delattr__ = __bool__ = denied


class Gate(Opaque):
    __slots__ = ()


class Report(Opaque):
    __slots__ = ()


EMPTY = Report(((0, 1, 2), (0, 0, 0), None))
MAX = (1 << 63) - 1


def gate(links, setting):
    # A row gives the next mode and the calibrated lift setting for this mode.
    return Gate(tuple((end, 11 * setting + 3 * q + q // 3)
                      for q, end in enumerate(links)))


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int or offset < 0:
        raise AssertionError("invalid piece or offset")
    lanes = [(0, 0), (1, 0), (2, 0)]
    for pos, item in enumerate(piece, offset):
        if type(item) is not Gate or type(state) is not int or not 0 <= state < len(item.value):
            raise AssertionError("invalid gate or mode")
        state, setting = item.value[state]
        left = (setting + pos) % 2
        tray, work = lanes[left]
        lanes[left], lanes[left + 1] = lanes[left + 1], (tray, work + setting + pos + 1)
    order, loads = zip(*lanes)
    return state, Report((order, loads, left == 1))


def join(first, second):
    order, loads, last = first.value
    perm, extra, tail = second.value
    return Report((tuple(order[k] for k in perm),
                   tuple(loads[k] + inc for k, inc in zip(perm, extra)),
                   last if tail is None else tail))


def direct(data, op, a, b, state=0):
    """Account to original tray numbers, with no scan, join or interval summaries."""
    trays = [0, 1, 2]
    work = [0, 0, 0]
    last = None

    def visit(i):
        nonlocal state, last
        state, level = data[i].value[state]
        cost = i + 1 + level
        last = cost % 2 == 0
        if last:
            work[trays[1]] += cost
            trays[1], trays[2] = trays[2], trays[1]
        else:
            work[trays[0]] += cost
            trays[0], trays[1] = trays[1], trays[0]

    if op == "query":
        for pos in range(a, b):
            visit(pos)
    else:
        if b > 1024:
            # The large cases have cycles of 1, 3 or 5 modes. After S visits
            # any 90 more must restore the mode and all three tray positions.
            warm = len(data[a].value)
            for _ in range(warm):
                visit(a)
            periods, b = divmod(b - warm, 90)
            before = state, tuple(trays), last
            old = work.copy()
            for _ in range(90):
                visit(a)
            if periods < 1 or before != (state, tuple(trays), last):
                raise AssertionError("period assumption failed in test fixture")
            work = [x + periods * (y - x) for x, y in zip(old, work)]
        for _ in range(b):
            visit(a)
    return state, (tuple(trays), tuple(work[t] for t in trays), last)


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(got) == len(expected) and all(exact(x, y) for x, y in zip(got, expected))
    return got == expected


def verify(reply, expected):
    if expected is None:
        if reply is not None:
            raise AssertionError("mutator must return None")
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Report:
        raise AssertionError("wrong answer shape or contribution type")
    actual = reply[0], reply[1].value
    if not exact(actual, expected):
        raise AssertionError(f"expected {expected!r}, got {actual!r}")
    if expected[1][2] is None and reply[1] is not EMPTY:
        raise AssertionError("empty operation lost the supplied identity")


def device(i, states):
    return gate(tuple((q + 1 + i % 3) % states for q in range(states)), i)


def ordinary(items, states):
    for shift in range(8):
        s = shift % states
        yield "query", 0, 22
        yield "query", shift, 22 - shift, s
        yield "query", shift, 22 - shift, s
        yield "repeat", 9, 15 + shift, s
        yield "replace", ((9, device(shift + 25, states)), (21, items[0]), (9, items[shift]))
        yield "repeat", 9, 15 + shift, s
        yield "query", 0, 22
        yield "query", 1, 9, s
        yield "query", 12, 19, s
        yield "query", 22, 22, s
        yield "repeat", 0, 0, s
        yield "replace", ()
        yield "clear",
        yield "query", 0, 22, s


def adversarial(items, states):
    top = states - 1
    # Repeatedly stop within a long transient before learning its cycle.
    for count in range(1, 65):
        yield "repeat", 6, count, top
    # Anchor the five-cycle at zero, then feed it through two other entries.
    yield "repeat", 6, MAX
    yield "repeat", 6, 901, 9
    yield "repeat", 6, 2, 17  # Meets the known route at 9 but stops before the anchor.
    for state, distance in ((17, 7), (14, 4), (top, top - 10), (3, 2)):
        yield "repeat", 6, MAX - 1, state
        for delta in (-1, 0, 1, 4, 5, 6):
            yield "repeat", 6, distance + delta, state
    for state in (15, 16, 7, 5, 2, top):
        for count in (0, 1, 2, 3, 5, 17, 90, 257, 2049, 1 << 62, MAX):
            yield "repeat", 6, count, state
    # Exceed the recent power and exact repeat tables with shared digit groups.
    for k in range(67):
        yield "repeat", 6, MAX - 5 * (k * 65537 + 12), 14
    yield "repeat", 6, MAX
    # Force per-node state turnover and exact range cache turnover on nine blocks.
    for state in range(131):
        yield "query", 0, 43, state
    for lo, hi in ((0, 43), (1, 43), (3, 42), (30, 40), (33, 43), (34, 43)):
        yield "query", lo, hi, top
    yield "replace", ((6, items[6]), (42, items[0]), (6, items[3]),
                      (40, items[1]), (6, items[7]))
    yield "query", 0, 43, top
    yield "query", 33, 43, top
    yield "repeat", 6, MAX
    yield "repeat", 7, MAX  # Same object as gate 6, different absolute offset.
    yield "repeat", 6, 64, top
    # Use more distinct gates than the action capacity, then relearn at a new anchor.
    for i in range(43):
        yield "repeat", i, 19, 3
    yield "repeat", 6, MAX
    yield "clear",
    yield "repeat", 6, MAX, 14
    yield "repeat", 6, MAX, 2
    yield "repeat", 6, MAX
    yield "query", 0, 43, top
    yield "replace", ((6, items[6]), (42, items[42]), (40, items[40]))
    yield "repeat", 6, MAX
    yield "repeat", 6, 64, top
    yield "query", 0, 43, top


def run(base, candidate, name, items, width, states, operations):
    args = items, scan, join, EMPTY
    options = dict(width=width, states=states)
    engines = (("base", base(*args, **options)),
               ("candidate", candidate.make(base, *args, **options)))
    data = list(items)
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for number, (op, *params) in enumerate(operations, 1):
        counts[op] += 1
        if op == "replace":
            for pos, replacement in params[0]:
                data[pos] = replacement
            expected = None
        elif op == "clear":
            expected = None
        else:
            expected = direct(data, op, *params)
        for label, engine in engines:
            where = f"{name} operation {number} {op} on {label}"
            try:
                reply = getattr(engine, op)(*params)
                verify(reply, expected)
            except Exception as error:
                raise AssertionError(f"{where} failed, {error}") from error
            if expected is not None:
                saved.append((where, reply, expected))
    for where, reply, expected in saved:
        try:
            verify(reply, expected)
        except Exception as error:
            raise AssertionError(f"saved reply changed for {where}") from error
    print(name, counts, "per engine, saved replies checked", len(saved))
    return sum(counts.values())


def main(original, target):
    base = load("reference", original).Interval
    candidate = load("subject", target)
    total = 0
    for states in (1, 6):
        items = tuple(device(i, states) for i in range(22))
        total += run(base, candidate, f"ordinary-{states}", items, 4, states, ordinary(items, states))
    for states in (256, 257):
        links = (1, 2, 3, 4, 0, 6, 7, 5, 8, 10, 11, 2, 13, 4, 12, 5, 8, 9)
        links += tuple(range(17, states - 1))
        # Moving gate 7 to 6 changes the cycle of mode zero from five to three.
        alternate = (6, 2, 3, 4, 5, 1, 7, 0) + links[8:]
        items = tuple(gate(alternate if i == 7 else links, i) for i in range(43))
        total += run(base, candidate, f"adversarial-{states}", items, 5, states,
                     adversarial(items, states))
    print("PASS", total, "operations per engine. Only the scripted valid cases were checked.")


if __name__ == "__main__":
    main(*sys.argv[1:])
