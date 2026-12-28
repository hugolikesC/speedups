"""Check two trusted interval modules against independent printing oracles."""

import importlib.util
import sys


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def _deny(self, *args):
        raise TypeError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _deny
    __repr__ = __bool__ = __iter__ = __getitem__ = __len__ = __setattr__ = _deny


def _same(got, want):
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(_same(x, y) for x, y in zip(got, want))
    return got == want


def _check(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "mutator must return None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not _Opaque:
        raise AssertionError((where, "wrong reply shape"))
    actual = (reply[0], reply[1].value)
    if not _same(actual, expected):
        raise AssertionError((where, "expected", expected, "received", actual))


def _printing(colors):
    # An instruction rotates a ribbon and stamps one label.
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("expected a nonempty tuple")
        stamps = []
        for i, item in enumerate(piece, offset):
            turn, glyph, raised = item.value
            state = (state + turn) % colors
            stamps.append((i, state, glyph, raised))
        return state, _Opaque(tuple(stamps))

    def join(left, right):
        return _Opaque(left.value + right.value)

    def oracle(data, op, a, b, state):
        order = range(a, b) if op == "query" else [a] * b
        total_turn = state
        proof = []
        for pos in order:
            turn, glyph, raised = data[pos]
            total_turn += turn
            proof.append((pos, total_turn % colors, glyph, raised))
        return total_turn % colors, tuple(proof)

    return scan, join, _Opaque(()), oracle


def _weighing(colors):
    # Report stamp count, ink load and its first moment along a long roll.
    def scan(piece, offset, state):
        mass = moment = 0
        for j, item in enumerate(piece, 1):
            turn, glyph, raised = item.value
            state = (state + turn) % colors
            load = (offset + j) * glyph + state + int(raised)
            mass += load
            moment += j * load
        return state, _Opaque((len(piece), mass, moment))

    def join(left, right):
        n, x, u = left.value
        m, y, v = right.value
        return _Opaque((n + m, x + y, u + v + n * y))

    def oracle(data, op, i, count, state):
        if op != "repeat":
            raise AssertionError("roll oracle accepts repeats only")
        turn, glyph, raised = data[i]
        # After exactly 'colors' visits the ribbon is back at its start.
        fixed = (i + 1) * glyph + int(raised)
        loads = [fixed + (state + turn * j) % colors for j in range(1, colors + 1)]
        laps, extra = divmod(count, colors)
        mass = laps * sum(loads) + sum(loads[:extra])
        moment = sum(w * (j * laps + colors * laps * (laps - 1) // 2)
                     for j, w in enumerate(loads, 1))
        moment += sum(w * (laps * colors + j) for j, w in enumerate(loads[:extra], 1))
        return (state + turn * count) % colors, (count, mass, moment)

    return scan, join, _Opaque((0, 0, 0)), oracle


def _ordinary():
    for page in range(12):
        lo = page * 5
        hi = lo + 17
        q = page % 5
        yield "query", lo, hi, q
        yield "query", lo, hi + 3, q
        yield "repeat", hi - 1, page + 1, q
        yield "replace", ((lo + 3, _Opaque((2, page + 17, False))),)
        yield "query", lo, hi + 3, q
        yield "query", lo + 2, hi + 1, (q + 1) % 5
        yield "repeat", lo + 3, 4, q
        if page in (4, 9):
            yield "clear",
    yield "query", 0, 83, 0


def _windows(colors):
    # Width 5 gives 17 leaves. The rightmost leaf has only three items.
    alt = colors - 1
    ink = _Opaque((1, 41, True))
    dark = _Opaque((3, 85, False))
    yield "query", 0, 83, 0
    yield "query", 83, 83, alt
    yield "repeat", 82, 0, alt
    yield "repeat", 82, 13, alt
    yield "replace", ((82, dark), (82, ink))
    yield "query", 0, 83, 0
    yield "query", 0, 83, alt
    yield "repeat", 82, 13, alt
    yield "replace", ()
    yield "replace", ((82, ink),)
    for lo, hi in ((16, 64), (17, 63), (16, 64), (15, 65), (17, 62)):
        yield "query", lo, hi, 0
    # Edits just outside the footprint become visible when the window grows.
    yield "replace", ((14, dark), (65, ink))
    yield "query", 17, 62, 0
    yield "query", 14, 66, 0
    for i in (19, 20, 59, 60, 62, 63):
        yield "replace", ((i, ink), (i, dark))
        for q in range(colors):
            yield "query", 17, 63, q
            yield "query", 18, 64, q
    # Exercise exact answer turnover and different splits of the last block.
    for i in range(79):
        yield "query", i % 23, 83 - i // 23, i % colors
    yield "query", 0, 83, alt
    yield "replace", tuple((i, dark) for i in range(0, 83, 10))
    yield "query", 3, 83, alt
    yield "clear",
    # The two windows are disjoint. Edits in the gap affect neither answer.
    for j in range(5):
        yield "query", 2, 19, alt
        yield "query", 64, 82, 0
        yield "replace", ((41, ink if j % 2 else dark),)
    yield "query", 0, 83, alt


def _rolls():
    for count in range(2**37, 2**37 + 257):
        yield "repeat", 7, count, 2
    # Distinct absolute positions share instruction objects, not ink loads.
    for i in range(83):
        yield "repeat", i, 2**63 - 1, 2
    for i in (7, 18, 82):
        yield "repeat", i, 2**63 - 1, 2
    yield "replace", ((7, _Opaque((0, 4, False))), (7, _Opaque((2, 3, True))))
    for i in (7, 18, 82):
        yield "repeat", i, 2**63 - 1, 2
    yield "clear",
    yield "repeat", 7, 2**63 - 1, 2


def _cuts():
    # Shrinking ends prevent incremental extension. These ranges share
    # interior cuts but the top-level endpoint pairs all differ.
    for lo in range(1, 24):
        for hi in range(56, 31, -1):
            yield "query", lo, hi, 3
    for i in (56, 31):
        yield "replace", ((i, _Opaque((3, 55, False))),)
        for lo, hi in ((1, 56), (23, 32), (17, 47), (1, 57)):
            yield "query", lo, hi, 3


def _run(base, candidate, title, colors, callbacks, ops, width):
    scan, join, identity, oracle = callbacks(colors)
    stock = tuple(_Opaque((i % 5, i + 1, bool(i % 2))) for i in range(11))
    items = tuple(stock[i % 11] for i in range(83))
    original = tuple(item.value for item in items)
    live = list(original)
    args = items, scan, join, identity
    engines = (base(*args, width=width, states=colors),
               candidate.make(base, *args, width=width, states=colors))
    saved = []
    counts = dict.fromkeys(("query", "repeat", "replace", "clear"), 0)
    for number, (op, *params) in enumerate(ops, 1):
        counts[op] += 1
        expected = None
        if op == "replace":
            for i, value in params[0]:
                live[i] = value.value
        elif op != "clear":
            expected = oracle(live, op, *params)
        for tag, engine in zip(("reference", "candidate"), engines):
            where = (title, number, tag, op)
            reply = getattr(engine, op)(*params)
            _check(reply, expected, where)
            if expected is not None:
                saved.append((reply, expected, where))
    del engines, engine
    if not _same(tuple(item.value for item in items), original):
        raise AssertionError("input changed")
    for reply, expected, where in saved:
        _check(reply, expected, where + ("saved",))
    print(title, counts)
    return sum(counts.values())


def main(base_path, candidate_path):
    base = _load(base_path, "interval_reference").Interval
    candidate = _load(candidate_path, "interval_candidate")
    total = 0
    for name, colors, callbacks, operations, width in (
        ("Proof", 5, _printing, _ordinary(), 5),
        ("Mono", 1, _printing, _windows(1), 5),
        ("Color", 5, _printing, _windows(5), 5),
        ("Cuts", 5, _printing, _cuts(), 1),
        ("Roll", 5, _weighing, _rolls(), 5),
    ):
        total += _run(base, candidate, name, colors, callbacks, operations, width)
    print("PASS", total, "operations per engine, all saved results checked")


if __name__ == "__main__":
    main(*sys.argv[1:])
