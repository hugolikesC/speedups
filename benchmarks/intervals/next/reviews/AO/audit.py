"""Check a trusted interval.py and candidate.py supplied as positional paths."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from sys import argv


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque object")

    __setattr__ = __delattr__ = __bool__ = __repr__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden


# One-cell glyph, wide glyph, next tab, backspace and carriage return.
NEXT = ((1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0),
        (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 0, 1),
        (4, 4, 4, 4, 8, 8, 8, 8, 0, 0, 0, 0),
        (0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10),
        (0,) * 12)
MAXIMUM = (1 << 63) - 1


def trace(piece, offset, state):
    assert type(piece) is tuple and piece
    events = []
    for pos, action in enumerate(piece, offset):
        after = NEXT[action.value][state]
        events.append((pos, action.value, state, after))
        state = after
    return state, Opaque(tuple(events))


def concatenate(a, b):
    return Opaque(a.value + b.value)


def statistics(piece, offset, state):
    assert type(piece) is tuple and piece
    columns = moment = sources = 0
    for step, action in enumerate(piece, 1):
        state = NEXT[action.value][state]
        columns += state
        moment += step * state
        sources += offset + step - 1
    return state, Opaque((len(piece), columns, moment, sources))


def combine(a, b):
    n, c, t, p = a.value
    m, d, u, q = b.value
    return Opaque((n + m, c + d, t + u + n * d, p + q))


def walk(program, positions, state, compact):
    history = []
    for pos in positions:
        action = program[pos]
        old = state
        if action < 2:
            state = (state + action + 1) % 12
        elif action == 2:
            state = (4 * (state // 4 + 1)) % 12
        elif action == 3:
            state = max(0, state - 1)
        else:
            state = 0
        history.append((pos, action, old, state))
    if not compact:
        return state, tuple(history)
    return state, (len(history), sum(e[3] for e in history),
                   sum(j * e[3] for j, e in enumerate(history, 1)),
                   sum(e[0] for e in history))


def oracle(program, command, compact):
    method, a, b, state = command
    if method == "query":
        return walk(program, range(a, b), state, compact)
    if b < 48:
        return walk(program, (a,) * b, state, compact)

    # By step 12 all five actions are periodic with period dividing 12.
    # Fixed-residue statistics are polynomials of degree at most two.
    assert compact
    q, r = divmod(b - 12, 12)
    samples = [walk(program, (a,) * (12 + r + 12 * i), state, True)
               for i in range(3)]
    assert samples[0][0] == samples[1][0] == samples[2][0]
    triples = zip(*(pair[1] for pair in samples))
    return samples[0][0], tuple(x + q * (y - x) + q * (q - 1) // 2 * (z - 2*y + x)
                                for x, y, z in triples)


def ordinary():
    yield "query", 0, 0, 9
    yield "replace", ()
    for i in range(10):
        pos = (7 * i + 4) % 36
        yield "query", 0, 37, i
        yield "repeat", pos, 3 * i, 11 - i
        yield "query", 3, 37, 11 - i
        yield "query", 8, 28, i
        yield "replace", ((pos, 2), (pos + 1, 1), (pos, i % 5))
        yield "query", 0, 37, i
        yield "repeat", pos, 3 * i, 11 - i
        yield "query", pos, pos + 2, 0
        if i % 3 == 2:
            yield "clear",


def adversarial():
    # Enter a known cycle away from its origin and merge into a known tail.
    for index, first in ((9, 11), (10, 6)):
        yield "repeat", index, 2, first
        yield "repeat", index, MAXIMUM, first
        for state in (1, 11, 5, 9, 0, 6, 8, 4, 7, 2, 3, 10):
            for count in (0, 1, 2, 3, 4, 9, 10, 11, 12, 13, 16, 31, 48,
                          (1 << 48) + 7, MAXIMUM - 1, MAXIMUM):
                yield "repeat", index, count, state
    yield "query", 0, 263, 3
    yield "query", 8, 40, 11
    yield "query", 1, 263, 9
    yield "replace", ((9, 3), (10, 2), (9, 1), (10, 0), (262, 3))
    for index in (9, 10):
        for state in range(12):
            yield "repeat", index, MAXIMUM, state
            yield "repeat", index, 11, state
    # More positions than fit in the per-item cache.
    for index in range(263):
        yield "repeat", index, 3, 2
    yield "repeat", 9, MAXIMUM, 1
    yield "query", 0, 263, 3
    yield "query", 1, 263, 9
    yield "replace", tuple((i, 1) for i in range(0, 263, 8))
    yield "query", 0, 263, 3
    yield "clear",
    yield "repeat", 10, MAXIMUM, 5
    yield "query", 8, 263, 11


def exact(got, expected):
    if type(got) is not type(expected):
        return False
    if type(got) is tuple:
        return len(got) == len(expected) and all(exact(x, y) for x, y in zip(got, expected))
    return got == expected


def verify(reply, expected, where):
    if expected is None:
        if reply is not None:
            raise AssertionError((where, "mutator did not return None"))
        return
    if type(reply) is not tuple or len(reply) != 2 or type(reply[1]) is not Opaque:
        raise AssertionError((where, "wrong reply type or shape"))
    result = reply[0], reply[1].value
    if not exact(result, expected):
        raise AssertionError((where, "expected", expected, "got", result))


def run(base, factory, compact):
    if compact:
        program = [0] * 263
        program[9:11] = [2, 3]
        commands = adversarial()
        callbacks = statistics, combine, Opaque((0, 0, 0, 0))
        width = 8
    else:
        program = [0, 1, 2, 0, 0, 3, 1, 0, 4] * 4 + [1]
        commands = ordinary()
        callbacks = trace, concatenate, Opaque(())
        width = 4
    pool = tuple(Opaque(i) for i in range(5))
    items = tuple(pool[i] for i in program)
    engines = (base(items, *callbacks, width=width, states=12),
               factory(base, items, *callbacks, width=width, states=12))
    saved = []
    counts = Counter()
    for step, command in enumerate(commands, 1):
        name, *args = command
        counts[name] += 1
        if name == "replace":
            for pos, code in args[0]:
                program[pos] = code
            args = [tuple((pos, pool[code]) for pos, code in args[0])]
            expected = None
        elif name == "clear":
            expected = None
        else:
            expected = oracle(program, command, compact)
        for which, engine in zip(("reference", "candidate"), engines):
            reply = getattr(engine, name)(*args)
            location = which, step, command
            verify(reply, expected, location)
            if expected is not None:
                saved.append((reply, expected, location))
    return counts, saved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    base = load("interval_reference", argv[1]).Interval
    factory = load("interval_candidate", argv[2]).make
    for compact in (False, True):
        counts, saved = run(base, factory, compact)
        for reply, expected, location in saved:
            verify(reply, expected, location)
        print("adversarial" if compact else "ordinary", dict(counts),
              "calls per engine", sum(counts.values()), "retained replies checked", len(saved))


if __name__ == "__main__":
    main()
