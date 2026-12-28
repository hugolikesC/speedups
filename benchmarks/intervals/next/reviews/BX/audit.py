"""Offline differential checks for ordered production buffer summaries."""

from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise TypeError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __setattr__ = __delattr__ = forbidden


def card(destinations, code):
    rates = tuple((5 * code + (code + 3) * q) % 23 - 10 for q in range(len(destinations)))
    return Opaque((destinations, rates))


def scan(piece, offset, state):
    if (type(piece) is not tuple or not piece or type(offset) is not int or offset < 0
            or type(state) is not int or not 0 <= state < len(piece[0].fields[0])):
        raise AssertionError("invalid scanner arguments")
    balance = area = 0
    for pos, item in enumerate(piece, offset):
        next_state, rates = item.fields
        balance += rates[state] - int(pos % 7 == 6)
        area += balance
        state = next_state[state]
    return state, Opaque((len(piece), balance, area, offset, offset + len(piece) - 1))


def join(a, b):
    n, left, area, start, end = a.fields
    m, right, extra, begin, stop = b.fields
    return Opaque((n + m, left + right, area + extra + m * left,
                   start if n else begin, stop if m else end))


def expected(data, method, args):
    """Direct positional weights, independent of the scan and join routines."""
    left, arg, state = args
    repeated = method == "repeat"
    n = arg if repeated else arg - left
    if not n:
        return state, (0, 0, 0, None, None)
    # The only long-run fixtures below reach a period dividing six by step six.
    periodic = repeated and n > 256
    total = weighted = 0
    after = [state]
    for j in range(12 if periodic else n):
        pos = left if repeated else left + j
        transitions, changes = data[pos]
        delta = changes[state] - ((pos + 1) % 7 == 0)
        state = transitions[state]
        after.append(state)
        # A change at zero-based step j contributes to n-j prefix balances.
        # For the long fixtures its later copies are six positions apart.
        times = 1 + (n - j - 1) // 6 if periodic and j >= 6 else 1
        total += times * delta
        weighted += delta * (times * (n - j) - 3 * times * (times - 1))
    if periodic:
        if after[6] != after[12]:
            raise AssertionError("fixture violates the six-step oracle assumption")
        state = after[6 + (n - 6) % 6]
    return state, (n, total, weighted, left, left if repeated else arg - 1)


def verify(result, want, where):
    if want is None:
        if result is not None:
            raise AssertionError(f"{where} mutator returned a value")
        return
    if (type(result) is not tuple or len(result) != 2 or type(result[0]) is not int
            or type(result[1]) is not Opaque):
        raise AssertionError(f"{where} wrong reply type")
    fields = result[1].fields
    if (type(fields) is not tuple or len(fields) != len(want[1])
            or any(type(a) is not type(b) for a, b in zip(fields, want[1]))):
        raise AssertionError(f"{where} wrong field types")
    if (result[0], fields) != want:
        raise AssertionError(f"{where} expected {want}, got {(result[0], fields)}")


def replay(base, make, name, items, width, states, operations):
    identity = Opaque((0, 0, 0, None, None))
    oracle = [item.fields for item in items]
    ref = base(items, scan, join, identity, width=width, states=states)
    target = make(base, items, scan, join, identity, width=width, states=states)
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    saved = []
    for step, (method, *args) in enumerate(operations, 1):
        counts[method] += 1
        want = None
        if method == "replace":
            for pos, value in args[0]:
                oracle[pos] = value.fields
        elif method != "clear":
            want = expected(oracle, method, args)
        detail = tuple(i for i, _ in args[0]) if method == "replace" else tuple(args)
        for tag, engine in (("reference", ref), ("candidate", target)):
            where = f"{name} call {step} {tag} {method}{detail}"
            try:
                reply = getattr(engine, method)(*args)
            except Exception as exc:
                raise AssertionError(f"{where} raised {type(exc).__name__}") from exc
            verify(reply, want, where)
            if want is not None:
                saved.append((reply, want, where))
    del engine, ref, target
    for reply, want, where in saved:
        verify(reply, want, "saved " + where)
    print(name, *counts.values(), "total", sum(counts.values()))
    return sum(counts.values())


def ordinary():
    modes = ((1, 2, 3, 0), (0, 0, 2, 2), (3, 0, 1, 2), (0, 2, 1, 3))
    items = tuple(card(modes[i % 4], i) for i in range(57))
    ops = [("query", 0, 57, 0), ("query", 5, 5, 3), ("repeat", 0, 0, 2),
           ("replace", ())]
    for j in range(15):
        start = 2 + 7 * j % 33
        end = start + 13 + j % 5
        q = j % 4
        station = start + 4
        ops.extend((("query", start, end, q), ("query", start, end + 2, q),
                    ("query", start - 2, end + 2, (q + 1) % 4),
                    ("repeat", station, 9 + 7 * j, q),
                    ("replace", ((station, card(modes[(j + 1) % 4], j + 13)),)),
                    ("repeat", station, 9 + 7 * j, q),
                    ("query", 0, 57, q)))
        if j % 5 == 4:
            ops.append(("clear",))
    return items, 5, 4, ops


def fractures():
    # Cold parents can exist without their leaves. Rebuild a descendant while
    # higher ancestors are invalid, then edit both sides before the whole read.
    graph = (1, 2, 0, 4, 2, 6, 3, 0, 9, 8, 9)
    items = tuple(card(graph, i) for i in range(38))
    ops = [("query", 0, 38, q) for q in (0, 4, 7)]
    ops += [
        ("replace", ((1, card(graph, 12)), (1, card(graph, 14)))),
        ("query", 0, 18, 1), ("query", 0, 12, 1),
        ("replace", ((2, card(graph, 11)), (37, card(graph, 21)))),
        ("query", 32, 38, 6), ("query", 0, 38, 1), ("query", 0, 38, 7),
        # Disjoint changes preserve a front. Extend it over the modified block.
        ("query", 9, 21, 0), ("replace", ((23, card(graph, 18)),)),
        ("query", 9, 24, 0), ("query", 12, 24, 0),
        ("replace", ((9, card(graph, 4)),)), ("query", 9, 24, 0),
        ("query", 12, 24, 1), ("replace", ((9, card(graph, 17)),)),
        ("query", 9, 24, 0),
    ]
    # Two cycles, rotations and new tails that join an already known route.
    huge = (1 << 63) - 1
    for q in (1, 2, 4, 5, 6, 7, 0, 3, 9, 8, 10):
        for n in (87, 88, 89, huge, 1 << 62, 0, 1):
            ops.append(("repeat", 6, n, q))
    ops += [("replace", ((7, items[6]), (6, items[6]))),
            ("repeat", 7, huge, 5), ("repeat", 6, huge, 5),
            ("replace", ((6, card(graph, 11)), (6, card(tuple(range(11)), 20)))),
            ("repeat", 6, huge, 5), ("repeat", 7, huge, 5),
            ("query", 0, 38, 5), ("clear",), ("repeat", 6, huge, 5)]
    # Two reply generations, duplicate requests and a dense edit.
    for i in range(275):
        lo = i % 25
        ops.append(("query", lo, lo + 9, i // 25))
    # Read a surviving old key, then grow it across a disjoint replacement.
    ops += [("query", 6, 15, 6), ("replace", ((15, card(graph, 9)),)),
            ("query", 6, 15, 6), ("query", 6, 18, 6), ("query", 0, 9, 0),
            ("replace", tuple((i, items[6]) for i in range(1, 37, 5))),
            ("query", 0, 38, 4), ("query", 6, 15, 4)]
    return items, 3, 11, ops


def pressure():
    # One state and 130 full ladders plus a singleton. Grow that oldest
    # singleton while it is the first eviction candidate.
    items = tuple(card((0,), i) for i in range(131))
    count = 1 << 62
    ops = [("query", 0, 131, 0), ("repeat", 0, 1, 0)]
    ops += [("repeat", i, count, 0) for i in range(1, 131)]
    ops += [("repeat", i, count, 0) for i in (0, 1, 0, 130)]
    ops += [("replace", ((0, items[6]), (130, items[6]))),
            ("repeat", 0, count, 0), ("repeat", 130, count, 0),
            ("query", 0, 131, 0), ("query", 3, 129, 0),
            ("query", 4, 129, 0), ("clear",), ("query", 0, 131, 0)]
    return items, 4, 1, ops


def subdivisions():
    # Refine every leaf in separate sparse batches. Permutations make every
    # visited node see distinct incoming states on successive whole queries.
    graph = tuple((q + 1) % 35 for q in range(35))
    items = tuple(card(graph, i) for i in range(65))
    ops = [("query", 0, 65, 0)]
    for offset in range(4):
        edits = tuple((i, card(graph, i + 1)) for i in range(offset, 65, 4))
        ops += [("replace", edits), ("query", 0, 65, 0)]
    ops += [("query", 0, 65, q) for q in range(1, 35)]
    ops += [("replace", ((64, items[0]),)), ("query", 0, 65, 0)]
    return items, 1, 35, ops


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("reference_intervals", original).Interval
    make = load("candidate_intervals", candidate).make
    print("trace query repeat replace clear")
    total = 0
    for example in (ordinary, fractures, pressure, subdivisions):
        total += replay(base, make, example.__name__, *example())
    total += replay(base, make, "empty", (), 4, 1,
                    (("query", 0, 0, 0), ("replace", ()), ("clear",)))
    print("PASS", total, "calls per implementation")
    print("Bounded traces only. For counts above 256 the oracle checks for a cycle dividing six by step six.")


if __name__ == "__main__":
    main(*sys.argv[1:])
