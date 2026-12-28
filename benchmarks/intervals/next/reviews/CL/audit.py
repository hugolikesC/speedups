"""Exercise editable display cues using an independent chronological oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class Opaque:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("unexpected operation on an opaque value")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __setattr__ = __delattr__ = __bool__ = __iter__ = __repr__ = forbidden


# A cue turns a five-position carousel, holds it, and carries a catalog number.
# Two positions face the viewer. Track switches between the two visible poses.
EMPTY = Opaque((0, 0, None, None, 0))
NO_CUE = Opaque((0, -1, -1))


def join(left, right):
    n, time, first, end, switches = left.fields
    m, extra, start, last, more = right.fields
    if not n:
        return right
    if not m:
        return left
    return Opaque((n + m, time + extra, first, last,
                   switches + more + (end[2] != start[2])))


def scan(piece, offset, state):
    result = EMPTY
    for pos, item in enumerate(piece, offset):
        step, duration, number = item.fields
        state = (state + step) % 5
        if state < 2 and duration:
            mark = (pos, number, state == 0)
            result = join(result, Opaque((1, duration, mark, mark, 0)))
    return state, result


def longer(left, right):
    return left if left.fields[1] >= right.fields[1] else right


def peak(piece, offset, state):
    result = NO_CUE
    for item in piece:
        result = longer(result, item)
    return 0, result


def oracle(rows, op, single):
    kind, start, length, q = op
    if single:
        if kind == "repeat":
            winner = rows[start] if length else NO_CUE.fields
        else:
            winner = max(rows[start:length], key=lambda row: row[1], default=NO_CUE.fields)
        return 0, winner

    if kind == "repeat":
        shift, duration, number = rows[start]
        final = (q + shift * length) % 5
        # A full turn of five visits restores the initial position.
        poses = [(q + shift * t) % 5 for t in range(1, 6)]
        rounds, rest = divmod(length, 5)
        visible = [p for p in poses if p < 2]
        tail = [p for p in poses[:rest] if p < 2]
        n = rounds * len(visible) + len(tail)
        if not n or not duration:
            return final, EMPTY.fields
        first = (start, number, visible[0] == 0)
        last = (start, number, (tail or visible)[-1] == 0)
        # A nonzero step visits each pose once per turn, so visible poses alternate.
        return final, (n, n * duration, first, last, n - 1 if shift % 5 else 0)

    highlights = []
    time = 0
    for i in range(start, length):
        shift, duration, number = rows[i]
        q = (q + shift) % 5
        if q in (0, 1) and duration > 0:
            highlights.append((i, number, q == 0))
            time += duration
    if not highlights:
        return q, EMPTY.fields
    switches = sum(a[2] != b[2] for a, b in zip(highlights, highlights[1:]))
    return q, (len(highlights), time, highlights[0], highlights[-1], switches)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def matches(got, want):
    if want is None:
        return got is None
    return (type(got) is tuple and len(got) == 2 and type(got[1]) is Opaque
            and exact((got[0], got[1].fields), want))


def exercise(base, make, name, initial, operations, single=False, width=16):
    functions = (peak, longer, NO_CUE, 1) if single else (scan, join, EMPTY, 5)
    read, combine, identity, states = functions
    data = tuple(Opaque(row) for row in initial)
    args = data, read, combine, identity
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    rows = list(initial)
    saved = []
    totals = dict(query=0, repeat=0, replace=0, clear=0)
    for turn, op in enumerate(operations, 1):
        method = op[0]
        totals[method] += 1
        arguments = op[1:]
        if method == "replace":
            edits = tuple((p, data[p] if row is initial[p] else Opaque(row))
                          for p, row in op[1])
            arguments = (edits,)
            for pos, row in op[1]:
                rows[pos] = row
            wanted = None
        elif method == "clear":
            wanted = None
        else:
            wanted = oracle(rows, op, single)
        for source, engine in zip(("base", "candidate"), engines):
            try:
                actual = getattr(engine, method)(*arguments)
            except Exception as exc:
                raise AssertionError((name, source, turn, op, "raised", type(exc).__name__)) from exc
            if not matches(actual, wanted):
                raise AssertionError((name, source, turn, op, "expected", wanted))
            if wanted is not None:
                saved.append((source, turn, actual, wanted))
    del engine, engines
    for source, turn, actual, wanted in saved:
        if not matches(actual, wanted):
            raise AssertionError((name, source, turn, "saved reply changed", wanted))
    print(name, *(f"{kind}={n}" for kind, n in totals.items()))
    return sum(totals.values())


def ordinary(seed):
    rng = Random(seed)

    def cue():
        return rng.randrange(-2, 3), rng.randrange(0, 31), rng.randrange(500)

    rows = tuple(cue() for _ in range(109))
    ops = [("query", 0, len(rows), 0)]
    for t in range(42):
        index = rng.randrange(len(rows))
        state = rng.randrange(5)
        start = max(0, index - rng.randrange(9))
        stop = min(len(rows), index + 1 + rng.randrange(37))
        ops.append(("query", start, stop, state))
        ops.append(("repeat", index, rng.randrange(45), state))
        ops.append(("replace", ((index, cue()),)))
        ops.append(("repeat", index, rng.randrange(45), state))
        ops.append(("query", start, stop, state))
        ops.append(("query", 0, len(rows), state))
        if t % 13 == 12:
            ops.append(("clear",))
    return rows, ops


def moving_windows():
    n = 93
    rows = tuple((i % 5 - 2, 1 + i % 7, i) for i in range(n))
    ops = [("query", 0, n, 0), ("replace", ())]
    # More distinct partial ranges than the exact answer cache can retain.
    ops += [("query", i, i + span, i % 5) for span in (17, 33, 48) for i in range(44)]
    # Grow a cut on each side, reach one quarter of a page, cross it and restart.
    for t, pos in enumerate((22, 23, 21, 24, 23, 25, 24, 23, 22, 80, 81, 82, 83)):
        q = t % 5
        nearby = [("query", pos - 5, pos, q), ("query", pos, pos + 1, q),
                  ("query", pos + 1, pos + 7, q)]
        ops.extend(nearby)
        ops.append(("repeat", pos, 31, q))
        ops.append(("replace", ((pos, (1, 17, t)), (pos, (2, t + 1, 900 + t)))))
        ops.append(("query", pos, pos, q))
        ops.append(("repeat", pos, 31, q))
        ops.append(("replace", ((3, (t % 3, t, 1000 + t)),)))
        ops.extend(nearby)
        ops.extend((("query", 0, n, 0), ("query", 0, n, q), ("query", 0, n, 0)))

    # Force whole-range fallback, then alternate initial states and edit again.
    wide = tuple((i, (1, 4, i + 70)) for i in range(n) if i % 16 in (1, 10))
    ops += [("replace", wide), ("query", 0, n, 2), ("query", 0, n, 4),
            ("query", 0, n, 2), ("replace", ((92, (-2, 3, 0)),)), ("clear",),
            ("query", 0, n, 2), ("repeat", 92, 0, 0)]
    # Multiple banks of full-width powers, then revisit and replace an early item.
    limit = 2**63 - 1
    ops += [("repeat", i, limit, i % 5) for i in range(45)]
    ops += [("repeat", 1, limit, 1), ("replace", ((1, (-2, 9, 771)),)),
            ("repeat", 1, limit, 1), ("query", 0, 32, 0)]
    return rows, ops


def hidden_winner():
    rows = tuple((0, 1000 if i == 0 else 700 if i == 17 else 1, i) for i in range(69))
    ops = [("query", 0, 69, 0)]
    for i, duration in ((22, 620), (23, 650), (22, 830), (23, 830),
                        (0, 1), (22, 0), (23, 0), (17, 0), (68, 990), (68, 0)):
        ops.extend((("replace", ((i, (0, duration, i)),)),
                    ("query", 0, 69, 0), ("query", 16, 32, 0),
                    ("repeat", i, 2**42 + 5, 0)))
    # Simultaneous repairs under common parents. Restore the original object
    # at the end of a duplicate edit, including an identical reference.
    for t in range(6):
        edits = tuple((i, (0, 7 + (i + t) % 3, i)) for i in (4, 19, 36, 51))
        ops.extend((("replace", edits), ("query", 0, 69, 0),
                    ("query", 1, 68, 0), ("query", 0, 64, 0)))
    ops += [("replace", ((0, rows[0]), (0, (0, 0, 0)), (0, rows[0]), (0, rows[0]))),
            ("query", 0, 69, 0), ("query", 0, 64, 0)]
    return rows, ops


def partial_pages():
    rows = tuple((1, 3, i) for i in range(23))
    ops = [("query", 0, 23, 1)]
    for t in range(12):
        edits = ((7, (t % 3, 1, t)), (13, (t % 2, 2, t + 1)))
        ops.extend((("replace", edits), ("repeat", 7, 32, t % 5),
                    ("query", 0, 23, 1), ("query", 1, 22, 2),
                    ("query", 7, 14, 0), ("query", 0, 23, t % 5)))
    return rows, ops


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load("reference_interval", base_path).Interval
    make = load("reviewed_candidate", candidate_path).make
    count = 0
    for seed in (1, 2):
        count += exercise(base, make, f"ordinary-{seed}", *ordinary(seed))
    count += exercise(base, make, "windows", *moving_windows())
    count += exercise(base, make, "longest", *hidden_winner(), single=True)
    for width in (1, 7, 32):
        count += exercise(base, make, f"width-{width}", *partial_pages(), width=width)
    count += exercise(base, make, "empty", (),
                      (("query", 0, 0, 4), ("replace", ()), ("clear",), ("query", 0, 0, 0)))
    print("PASS", count, "ordered operations per engine")
    print("Coverage is limited to valid calls and one- and five-state applications.")


if __name__ == "__main__":
    main(*sys.argv[1:])
