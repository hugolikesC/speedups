"""Differential audit of ordered inventory summaries and cyclic demand."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import zip_longest
from sys import argv


class Opaque:
    __slots__ = ("fields",)
    __hash__ = None

    def __init__(self, fields):
        object.__setattr__(self, "fields", fields)

    def forbidden(self, *args):
        raise AssertionError("opaque value used as a key, operand or mutable object")

    __setattr__ = __delattr__ = __bool__ = __repr__ = __iter__ = forbidden
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden


EMPTY = (0, 0, 0, None, None)


def scanner(phased):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("scanner needs a nonempty tuple")
        net = exposure = 0
        first = None
        for i, entry in enumerate(piece, offset):
            units, step = entry.fields
            delta = units - state - (2 if i % 7 == 6 else 0)
            last = (i, state, delta)
            if first is None:
                first = last
            net += delta
            exposure += net
            if phased:
                state = state - 1 if state >= 7 else (state + step) % 7
        return state, Opaque((len(piece), net, exposure, first, last))
    return scan


def join(left, right):
    n, a, x, first, end = left.fields
    m, b, y, start, last = right.fields
    return Opaque((n + m, a + b, x + y + a * m,
                   first if n else start, last if m else end))


def oracle(data, phased, method, args):
    # Every movement contributes to all subsequent balances including its own.
    lo, amount, initial = args
    n = amount - lo if method == "query" else amount
    if not n:
        return initial, EMPTY
    net = total = 0
    if method == "query":
        state = initial
        for j in range(n):
            i = lo + j
            qty, stride = data[i]
            change = qty - state - 2 * int((i + 1) % 7 == 0)
            if j == 0:
                first = (i, state, change)
            last = (i, state, change)
            net += change
            total += (n - j) * change
            if phased:
                state = (state + stride) % 7 if state < 7 else state - 1
        return state, (n, net, total, first, last)

    # The same slot is visited throughout a run. After startup the input
    # phase is an arithmetic progression modulo seven, even for a huge run.
    qty, stride = data[lo]
    units = qty - 2 * int((lo + 1) % 7 == 0)
    warm = max(0, initial - 6)
    period = 7 if phased else 1

    def phase(j):
        if j < warm:
            return initial - j
        return (initial - warm + (j - warm) * stride) % period

    for j in range(min(n, warm + period)):
        copies = 1 if j < warm else 1 + (n - 1 - j) // period
        weight = copies * (n - j) - period * copies * (copies - 1) // 2
        delta = units - phase(j)
        net += copies * delta
        total += weight * delta
    last = phase(n - 1)
    return phase(n), (n, net, total, (lo, initial, units - initial),
                      (lo, last, units - last))


def same_type_and_value(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(got) == len(expected) and all(
            same_type_and_value(a, b) for a, b in zip(got, expected))
    return got == expected


def verify(result, expected, identity):
    if type(result) is not tuple or len(result) != 2 or type(result[1]) is not Opaque:
        raise AssertionError("wrong reply type or arity")
    if expected[1][0] == 0 and result[1] is not identity:
        raise AssertionError("empty operation lost the supplied identity")
    if not same_type_and_value((result[0], result[1].fields), expected):
        raise AssertionError(("expected", expected, "received", result[0], result[1].fields))


class Audit:
    def __init__(self, base, make, phased):
        self.phased = phased
        n = 43 if phased else 271
        self.data = [((i * 13) % 25 - 9, i % 6 + 1) for i in range(n)]
        self.identity = Opaque(EMPTY)
        args = tuple(map(Opaque, self.data)), scanner(phased), join, self.identity
        settings = dict(width=5 if phased else 6, states=12 if phased else 1)
        self.views = (base(*args, **settings), make(base, *args, **settings))
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def run(self, operation):
        method, *args = operation
        self.counts[method] += 1
        wanted = None
        if method == "replace":
            edits, = args
            for i, item in edits:
                self.data[i] = item
            args = (tuple((i, Opaque(item)) for i, item in edits),)
        elif method != "clear":
            wanted = oracle(self.data, self.phased, method, args)
        for name, engine in zip(("base", "candidate"), self.views):
            try:
                reply = getattr(engine, method)(*args)
                if wanted is None:
                    if reply is not None:
                        raise AssertionError("mutator did not return None")
                else:
                    verify(reply, wanted, self.identity)
                    self.saved.append((reply, wanted, name, operation))
            except Exception as exc:
                raise AssertionError((name, self.counts, operation)) from exc

    def finish(self):
        del self.views
        for reply, expected, name, operation in self.saved:
            try:
                verify(reply, expected, self.identity)
            except Exception as exc:
                raise AssertionError(("saved reply", name, operation)) from exc
        print("phased" if self.phased else "ordinary", self.counts, "saved", len(self.saved))


def ordinary():
    # Sliding report periods crossing the same cut in different directions.
    yield "query", 0, 0, 0
    yield "query", 0, 271, 0
    for j in range(64):
        yield "query", 20 + j, 240 - j, 0
        yield "query", 95 - j, 150 + j, 0
    yield "clear",
    focus = ("query", 5, 267, 0)
    yield focus
    yield "replace", ()
    # Edits just outside the focus share a block with the clipped ends.
    for turn, pos in enumerate((4, 267, 5, 266, 6, 11, 12, 259, 132, 131, 130, 5)):
        yield "repeat", pos, 19, 0
        yield "replace", ((pos, (501, 3)), (pos, (-70 + turn, 1)))
        yield "replace", ((17 + turn * 6, (turn + 1, 4)),)
        yield focus
        yield "repeat", pos, 19, 0
        yield "query", pos, pos + 1, 0
        yield focus
    yield "replace", tuple((i, (i - 43, 6)) for i in range(1, 271, 3))
    yield focus
    yield "query", 0, 271, 0
    yield "clear",
    yield focus
    # Cross the per-index retention limit, then revisit evicted positions.
    for i in range(271):
        yield "repeat", i, 1, 0
    yield "repeat", 0, 23, 0
    yield "query", 271, 271, 0


def adverse():
    # Warm a cycle at a nonzero phase, then enter it through multiple tails.
    i = 13
    maximum = (1 << 63) - 1
    for n in (0, 1, 3, 4, 6, 7, 8, 111, 112, 113, maximum):
        yield "repeat", i, n, 2
    for s in (11, 10, 9, 8, 7, 6, 0, 1, 3, 4, 5, 2):
        yield "query", 1, 42, s
        for n in (1, 3, 4, 5, 7, 8, 11, 12, 13, 111, 112, 113,
                  7 * 255 + 1, 7 * 256 + 1, 7 * 257 + 2, maximum - s):
            yield "repeat", i, n, s
    # Force many different high products, low digits and residual phases.
    for j in range(265):
        yield "repeat", i, 7 * (0x123450 + j) + j % 7, 11
    yield "repeat", i, maximum, 2
    yield "replace", ((12, (7, 3)), (14, (-3, 1)))
    yield "repeat", i, maximum, 2
    yield "replace", ((i, (77, 1)), (i, (-12, 6)))
    for s in range(12):
        yield "repeat", i, maximum - s, s
        yield "query", 0, 43, s
    yield "clear",
    yield "repeat", i, maximum, 2
    yield "query", 0, 43, 2


def load(path, name):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(base_path, candidate_path):
    base = load(base_path, "audit_base").Interval
    make = load(candidate_path, "audit_subject").make
    a, b = Audit(base, make, False), Audit(base, make, True)
    for left, right in zip_longest(ordinary(), adverse()):
        if left is not None:
            a.run(left)
        if right is not None:
            b.run(right)
    a.finish()
    b.finish()


if __name__ == "__main__":
    main(argv[1], argv[2])
