"""Check ordered display fragments against two interval engines and an oracle."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("attempt to inspect or modify an opaque value")

    __eq__ = __lt__ = __bool__ = __iter__ = __setattr__ = __delattr__ = forbidden


def text(tab):
    """Tab stops depend on the column reaching a fragment. Keep source offsets."""
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        visible = []
        for item in piece:
            token = item.payload
            if token == "\t":
                token = " " * (tab - state)
            state = 0 if token == "\n" else (state + len(token)) % tab
            visible.append(token)
        return state, Opaque(("".join(visible), tuple(range(offset, offset + len(piece)))))

    def join(left, right):
        a, p = left.payload
        b, q = right.payload
        return Opaque((a + b, p + q))

    def oracle(data, op, a, b, state):
        positions = tuple(range(a, b)) if op == "query" else (a,) * b
        raw = " " * state + "".join(data[i] for i in positions)
        expanded = raw.expandtabs(tab)
        column = len(expanded.rsplit("\n", 1)[-1]) % tab
        return column, (expanded[state:], positions)

    return scan, join, Opaque(("", ())), oracle


def wrapping(columns):
    """Compact output even when a repeated cursor advance is enormous."""
    def scan(piece, offset, state):
        start, wraps, positions = state, 0, 0
        for i, item in enumerate(piece, offset):
            lines, state = divmod(state + item.payload, columns)
            wraps += lines
            positions += i
        return state, Opaque((start, state, wraps, positions))

    def join(a, b):
        x, y = a.payload, b.payload
        if not x:
            return b
        if not y:
            return a
        return Opaque((x[0], y[1], x[2] + y[2], x[3] + y[3]))

    def oracle(data, op, a, b, state):
        if op == "query":
            n, width, positions = b - a, sum(data[a:b]), sum(range(a, b))
        else:
            n, width, positions = b, b * data[a], a * b
        lines, end = divmod(state + width, columns)
        return end, (state, end, lines, positions) if n else ()

    return scan, join, Opaque(()), oracle


def exact(value, expected):
    assert type(value) is type(expected), (value, expected)
    if type(value) is tuple:
        assert len(value) == len(expected), (value, expected)
        for a, b in zip(value, expected):
            exact(a, b)
    else:
        assert value == expected, (value, expected)


def verify(reply, expected):
    assert type(reply) is tuple and len(reply) == 2 and type(reply[1]) is Opaque
    exact((reply[0], reply[1].payload), expected)


def replay(base, make, name, items, width, states, program, actions):
    scan, join, identity, oracle = program(states)
    args = (tuple(map(Opaque, items)), scan, join, identity)
    original = base(*args, width=width, states=states)
    candidate = make(base, *args, width=width, states=states)
    data = list(items)
    count = Counter()
    saved = []
    for j, (op, *arguments) in enumerate(actions):
        count[op] += 1
        if op == "replace":
            pairs, = arguments
            arguments = [tuple((p, Opaque(v)) for p, v in pairs)]
            for p, value in pairs:
                data[p] = value
        if op in ("query", "repeat"):
            expected = oracle(data, op, *arguments)
        for title, engine in (("original", original), ("candidate", candidate)):
            try:
                reply = getattr(engine, op)(*arguments)
                if op in ("replace", "clear"):
                    assert reply is None
                else:
                    verify(reply, expected)
                    saved.append((reply, expected))
            except Exception as error:
                raise AssertionError((name, j, title, actions[j], str(error))) from error
    print(name, *(count[op] for op in ("query", "repeat", "replace", "clear")))
    return saved


def ordinary():
    data = tuple("Parts\tUnits\nFrame\t14\nWheel\t28\nHub\t28\n")
    n = len(data)
    actions = [("query", 0, n, 0), ("query", 2, 15, 1), ("repeat", 5, 4, 2),
               ("replace", ((1, "ax"), (5, " "), (5, "\t"))),
               ("query", 0, n, 0), ("query", 1, 22, 3), ("query", 2, 15, 1),
               ("replace", ((5, "-"),)), ("repeat", 5, 4, 2),
               ("replace", ()), ("clear",), ("query", 0, n, 0),
               ("query", n, n, 3), ("repeat", 0, 0, 3)]
    return data, actions


def boundaries():
    data = list("x" * 59)
    data[24] = data[48] = "\t"
    actions = []
    # Width 13 gives three-item pages. Cross the pivot at 24 in every state.
    for state in range(7):
        for a in (1, 3, 5, 8, 11, 15, 18, 20):
            for b in (28, 31, 34, 36, 41, 43, 47, 48):
                actions.append(("query", a, b, state))
    for i, token in ((23, "ab"), (24, "p"), (25, "\n"), (47, "++"),
                     (48, "-"), (58, "\t"), (0, "\n"), (23, "x")):
        actions.append(("repeat", i, 17, 2))
        actions.append(("replace", ((i, "q"), (i, token))))
        actions.append(("repeat", i, 17, 2))
        for state in range(7):
            for a, b in ((1, 31), (20, 48), (0, 59), (42, 59), (21, 27)):
                actions.append(("query", a, b, state))
    return tuple(data), actions


def clipped_tree():
    data = tuple("abcdefgh\t" * 6 + "12345")
    actions = [("query", 0, 59, 0)]
    for i in (0, 25, 26, 51, 52, 58):
        actions.extend((("replace", ((i, "xx"),)), ("query", 0, 59, 0),
                        ("query", 1, 58, 0), ("repeat", i, 16, 0)))
    actions.extend((("replace", tuple((p, "y") for p in range(0, 59, 3))),
                    ("query", 0, 59, 0), ("query", 1, 58, 0), ("clear",),
                    ("query", 0, 59, 0)))
    return data, actions


def many_states():
    # A fixed source range with different incoming columns fills many banks.
    data = tuple("x" * 32 + "\t" + "y" * 14)
    actions = [("query", 0, 47, state) for state in range(128)]
    actions.append(("replace", ((31, "xy"),)))
    actions.extend(("query", 0, 47, state) for state in (127, 0, 96, 1, 64))
    return data, actions


def powers():
    data = tuple(1 + i % 3 for i in range(32))
    high = (1 << 63) - 1
    actions = [("repeat", i, high, i % 7) for i in range(len(data))]
    for i in (0, 1, 15, 16, 31):
        for count in (0, 1, 15, 16, 17, 255, 256, 257, (1 << 60) + 37, high):
            actions.append(("repeat", i, count, 6))
        actions.extend((("replace", ((i, 14), (i, 7))), ("repeat", i, high, 6),
                        ("query", 0, 32, 6), ("repeat", i, 16, 6)))
    actions.extend((("clear",), ("repeat", 31, high, 6), ("query", 0, 32, 6)))
    return data, actions


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(reference_path, candidate_path):
    base = load("original", reference_path).Interval
    make = load("tested", candidate_path).make
    print("trace query repeat replace clear")
    saved = []
    for name, width, states, program, trace in (
            ("report", 12, 4, text, ordinary()),
            ("pivots", 13, 7, text, boundaries()),
            ("tree", 13, 1, text, clipped_tree()),
            ("columns", 1, 128, text, many_states()),
            ("cursor", 5, 7, wrapping, powers()),
            ("empty", 1, 1, text, ((), [("query", 0, 0, 0), ("replace", ()), ("clear",)]))):
        data, actions = trace
        saved.extend(replay(base, make, name, data, width, states, program, actions))
    for reply, expected in saved:
        verify(reply, expected)
    print("PASS", len(saved), "retained replies across both engines")


if __name__ == "__main__":
    main(*sys.argv[1:])
