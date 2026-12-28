"""Check two ordered evaluators against direct per-swatch simulation."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


COLORS = (0, 1, 2, 3, 4, 5, 6)
BANKS = (1, 2, 3, 4, 2, 3, 5, 6)
ROTATE = (1, 2, 3, 0, 5, 6, 0)
MIRROR = (6, 5, 4, 3, 2, 1, 0)


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("unexpected access to an opaque object")

    __setattr__ = __delattr__ = __eq__ = __ne__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __iter__ = __getitem__ = forbidden


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece:
        raise AssertionError("invalid scan piece")
    colors = COLORS
    for pos, op in enumerate(piece, offset):
        state, local = op.value[state]
        colors = tuple((local[(c - pos) % 7] + pos) % 7 for c in colors)
    return state, Opaque(colors)


def join(left, right):
    product = tuple(right.value[c] for c in left.value)
    if product == left.value:
        return left
    if product == right.value:
        return right
    return Opaque(product)


def oracle(rows, positions, initial):
    # Follow each color separately. Materialize the slot's local numbering
    # as a rotation instead of composing the submitted summaries.
    result = []
    for color in COLORS:
        bank = initial
        for pos in positions:
            bank, local = rows[pos][bank]
            shift = pos % 7
            order = COLORS[shift:] + COLORS[:shift]
            color = order[local[order.index(color)]]
        result.append(color)
    return bank, tuple(result)


def unpack(reply):
    if (type(reply) is not tuple or len(reply) != 2 or type(reply[0]) is not int
            or type(reply[1]) is not Opaque or type(reply[1].value) is not tuple
            or not all(type(x) is int for x in reply[1].value)):
        raise AssertionError("wrong reply or component type")
    return reply[0], reply[1].value


class Audit:
    def __init__(self, modules, rows, width, states):
        base, candidate = modules
        self.rows = list(rows)
        self.inputs = tuple(Opaque(row) for row in rows)
        self.original = tuple(rows)
        args = (self.inputs, scan, join, Opaque(COLORS))
        self.engines = (base(*args, width=width, states=states),
                        candidate.make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = Counter()

    def call(self, method, args, expected=None):
        self.counts[method] += 1
        for name, obj in zip(("original", "candidate"), self.engines):
            raw = getattr(obj, method)(*args)
            if expected is None:
                if raw is not None:
                    raise AssertionError((name, method, "mutator returned a value"))
            else:
                actual = unpack(raw)
                if actual != expected:
                    raise AssertionError((name, method, args, expected, actual))
                self.saved.append((name, method, args, raw, expected))

    def query(self, lo, hi, bank=0):
        self.call("query", (lo, hi, bank), oracle(self.rows, range(lo, hi), bank))

    def repeat(self, pos, count, bank=0):
        steps = count
        if count > 64:
            if self.rows[pos] != loop_effect():
                raise AssertionError("unexpected long test")
            # On this particular fixture only, 12 visits settle every input
            # in a cycle whose length divides 12. Check the law separately.
            steps = 12 + (count - 12) % 12
        self.call("repeat", (pos, count, bank), oracle(self.rows, (pos,) * steps, bank))

    def edit(self, *edits):
        wrapped = tuple((pos, Opaque(row)) for pos, row in edits)
        self.call("replace", (wrapped,))
        for pos, row in edits:
            self.rows[pos] = row

    def finish(self, label):
        del self.engines
        if tuple(x.value for x in self.inputs) != self.original:
            raise AssertionError("input changed")
        for name, method, args, reply, expected in self.saved:
            if unpack(reply) != expected:
                raise AssertionError((name, method, args, "saved reply changed"))
        print(label, dict(self.counts), "saved replies", len(self.saved))
        return self.counts


def ordinary(modules):
    draw = Random(1).random

    def pick(n):
        return int(n * draw())

    def effect():
        rows = []
        for bank in range(8):
            gain, shift = (1, 2, 6)[pick(3)], pick(7)
            colors = tuple((gain * c + shift) % 7 for c in COLORS)
            rows.append(((bank + pick(4)) % 8, colors))
        return tuple(rows)

    n = 37
    a = Audit(modules, tuple(effect() for _ in range(n)), 5, 8)
    a.edit()
    a.query(n, n, 6)
    for bank in range(8):
        a.query(0, n, bank)
    for turn in range(40):
        slot, state = pick(n), pick(8)
        lo = pick(slot + 1)
        hi = slot + 1 + pick(n - slot)
        a.query(lo, hi, state)
        count = pick(32)
        a.repeat(slot, count, state)
        if turn % 2 == 0:
            a.edit((slot, effect()), (pick(n), effect()), (slot, effect()))
        if turn % 9 == 0:
            a.call("clear", ())
        a.repeat(slot, count, state)
        a.query(lo, hi, state)
    return a.finish("editing")


def fronts(modules):
    def fill(i, color):
        return ((0, ((color - i) % 7,) * 7),)

    plain = ((0, COLORS),)
    rows = [plain] * 32
    for i, c in ((1, 1), (7, 3), (10, 3), (16, 4), (25, 0), (31, 2)):
        rows[i] = fill(i, c)
    a = Audit(modules, rows, 12, 1)
    # Warm partial intervals before a full request. Equal fills at 7 and 10
    # let the earlier representative survive until the edit below.
    for lo, hi in ((1, 32), (0, 31), (2, 30), (0, 12)):
        a.query(lo, hi)
    a.edit((7, plain), (7, fill(7, 4)))
    a.query(7, 8)
    a.repeat(7, 6)
    a.query(0, 12)  # The unchanged fill at 10 must now win.
    a.query(0, 9)
    a.edit((1, plain), (16, fill(16, 6)))
    a.edit((25, fill(25, 2)), (31, plain))
    a.query(5, 32)
    # A rotation after a constant map produces a third value, forcing
    # a change of representation during repair.
    a.edit((13, ((0, (1, 2, 3, 4, 5, 6, 0)),)))
    a.query(0, 15)
    a.edit((31, fill(31, 6)))
    a.query(2, 32)
    a.edit((1, fill(1, 0)), (13, plain), (30, fill(30, 3)))
    for lo in range(33):
        for hi in range(lo, 33):
            a.query(lo, hi)
    a.query(0, 32)
    a.call("clear", ())
    a.query(0, 32)
    a.edit((31, plain))
    a.query(0, 32)
    return a.finish("representatives")


def loop_effect():
    return tuple((nxt, ROTATE if bank == 2 else MIRROR)
                 for bank, nxt in enumerate(BANKS))


def laps(modules):
    loop = loop_effect()
    plain = tuple((s, COLORS) for s in range(8))
    a = Audit(modules, (plain, loop, plain, loop), 1, 8)
    for pos, origin in ((1, 0), (3, 7)):
        for s in range(8):
            if oracle(a.rows, (pos,) * 12, s) != oracle(a.rows, (pos,) * 24, s):
                raise AssertionError("fixture period check failed")
        for count in (1, 2, 3, 4, 5, 6, 7):
            a.repeat(pos, count, origin)
        for s in range(8):
            for count in (0, 1, 2, 4, 5, 7, 11, 12, 13, 24, 25, 2**62 + 3, 2**63 - 1):
                a.repeat(pos, count, s)
    a.edit((1, loop), (1, plain))
    a.repeat(1, 25, 4)
    a.repeat(3, 2**63 - 1, 3)
    a.query(0, 4, 7)
    a.edit((1, loop))
    a.repeat(1, 2**63 - 1, 4)
    a.call("clear", ())
    a.repeat(1, 2**63 - 1, 4)
    return a.finish("cycles")


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    modules = load("original", original).Interval, load("candidate", candidate)
    counts = ordinary(modules) + fronts(modules) + laps(modules)
    print("PASS", sum(counts.values()), "operations per engine", dict(counts))


if __name__ == "__main__":
    main(argv[1], argv[2])
