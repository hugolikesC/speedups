"""Replay edits to a three-level indicator, checking each starting level."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def denied(self, *args):
        raise AssertionError("opaque value inspected")

    __bool__ = __iter__ = __getitem__ = __len__ = denied
    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = denied


class Command(Opaque):
    __slots__ = ()


class Effect(Opaque):
    __slots__ = ()


def fields(obj):
    return tuple.__getitem__(obj, slice(None))


ID, FLIP, RELEASE, CANCEL = (0, 1, 2), (1, 0, 2), (0, 2, 2), (0, 0, 2)
PHASE = ((1, 2, 0), FLIP, ID, ID, ID)
MAPS = tuple(product(range(3), repeat=3))
EFFECTS = tuple(Effect(m) for m in MAPS)
LIMIT = (1 << 63) - 1


def effect(m):
    return EFFECTS[9 * m[0] + 3 * m[1] + m[2]]


def command(mapping=ID, shift=0):
    return Command((mapping, shift))


def join(left, right):
    if type(left) is not Effect or type(right) is not Effect:
        raise AssertionError("incorrect join input type")
    a, b, c = fields(left)
    r = fields(right)
    return effect((r[a], r[b], r[c]))


def scanner(states):
    def scan(piece, offset, q):
        if type(piece) is not tuple or not piece or type(q) is not int or type(offset) is not int:
            raise AssertionError("bad scan input")
        value = effect(ID)
        for i, item in enumerate(piece, offset):
            if type(item) is not Command:
                raise AssertionError("incorrect item type")
            rule, step = fields(item)
            if rule is None:
                rule = PHASE[(q + i) % 5]
            value = join(value, effect(rule))
            q = ((i + 1) if step is None else (q + step)) % states
        return q, value

    return scan


def visit(item, pos, q, lamp, states):
    # Scalar specification. Never construct or join an effect.
    mapping, step = fields(item)
    if mapping is not None:
        lamp = mapping[lamp]
    elif (pos + q) % 5 == 0:
        lamp = (lamp + 1) % 3
    elif (pos + q) % 5 == 1 and lamp != 2:
        lamp = 1 - lamp
    if step is None:
        q = pos + 1
    else:
        q += step
    return q % states, lamp


def expected(data, states, op, a, b, entry):
    lamps = []
    for lamp in range(3):
        q = entry
        if op == "query":
            for pos in range(a, b):
                q, lamp = visit(data[pos], pos, q, lamp, states)
        else:
            # At most 3 * states distinct (phase, lamp) pairs at this offset.
            path, seen = [], {}
            while len(path) < b:
                if (q, lamp) in seen:
                    i = seen[q, lamp]
                    q, lamp = path[i + (b - i) % (len(path) - i)]
                    break
                seen[q, lamp] = len(path)
                path.append((q, lamp))
                q, lamp = visit(data[a], a, q, lamp, states)
        lamps.append(lamp)
    return q, tuple(lamps)


def verify(answer, truth, empty, context):
    if truth is None:
        if answer is not None:
            raise AssertionError(f"{context} mutator returned a value")
        return
    if (type(answer) is not tuple or len(answer) != 2 or type(answer[0]) is not int
            or type(answer[1]) is not Effect):
        raise AssertionError(f"{context} reply type")
    if empty and answer[1] is not effect(ID):
        raise AssertionError(f"{context} expected the supplied identity")
    actual = answer[0], fields(answer[1])
    if any(type(v) is not int for v in actual[1]) or actual != truth:
        raise AssertionError(f"{context} expected {truth}, received {actual}")


class Case:
    def __init__(self, name, counts, items, width, states):
        self.name, self.counts, self.states = name, counts, states
        self.data, self.saved, self.step = list(items), [], 0
        args = items, scanner(states), join, effect(ID)
        self.views = (
            ("reference", base(*args, width=width, states=states)),
            ("candidate", make(base, *args, width=width, states=states)),
        )

    def __call__(self, op, *args):
        self.counts[op] += 1
        self.step += 1
        truth, empty = None, False
        if op in ("query", "repeat"):
            truth = expected(self.data, self.states, op, *args)
            empty = args[0] == args[1] if op == "query" else args[1] == 0
        elif op == "replace":
            for i, item in args[0]:
                self.data[i] = item
                self.counts["writes"] += 1
        for label, view in self.views:
            context = f"{self.name} operation {self.step} {op} {label}"
            try:
                answer = getattr(view, op)(*args)
            except Exception as error:
                raise AssertionError(f"{context} raised {type(error).__name__}") from error
            verify(answer, truth, empty, context)
            if truth is not None:
                self.saved.append((answer, truth, empty, context))

    def finish(self):
        self("clear")
        for answer, truth, empty, context in self.saved:
            verify(answer, truth, empty, "retained " + context)


def ordinary(counts):
    rng = Random(1)
    options = (command(), command(FLIP), command(RELEASE), command(CANCEL),
               command(None, 1), command(None, -1), command(ID, None))
    for states in (1, 5):
        items = tuple(rng.choice(options) for _ in range(95))
        c = Case(f"schedule {states}", counts, items, 7, states)
        c("query", 95, 95, 0)
        c("replace", ())
        for i in range(40):
            q = rng.randrange(states)
            p = rng.randrange(95)
            if i in (13, 27):
                c("clear")
            c("query", 2, 93, q)
            c("query", i, 94 - i, q)
            c("replace", ((p, options[0]), (i * 7 % 95, rng.choice(options)),
                          (p, rng.choice(options))))
            c("query", 2, 93, q)
            c("query", i, 95 - i, q)
            c("repeat", p, (0, 1, 2 * states, 2 * states + 1, LIMIT)[i % 5], q)
        c.finish()


def witness(counts, name):
    # Seven pages, an unaligned start and a clipped final page.
    data = [command()] * 53
    data[27] = command(CANCEL)
    c = Case(name, counts, tuple(data), 7, 5)
    c("query", 3, 49, 0)
    c("replace", ((4, command(FLIP)),))
    c("query", 3, 49, 0)
    c("replace", ((47, command(RELEASE)),))
    c("query", 3, 49, 0)
    # Change both sides. The phase moves inside [17, 24) but returns at 24.
    c("replace", ((13, command(RELEASE)), (47, command()), (13, command(FLIP)),
                  (21, command(ID, -1)), (18, command(ID, 1))))
    c("query", 3, 49, 0)
    c("replace", ((20, command(None)),))
    c("query", 3, 49, 0)
    return c


def adversarial(counts):
    # Probe every possible map in each orientation, then remove the witness.
    for pos in (5, 48):
        for n, mapping in enumerate(MAPS):
            c = witness(counts, f"map {n} at {pos}")
            c("replace", ((pos, command(mapping)),))
            c("query", 3, 49, 0)
            c("replace", ((27, command()),))
            c("query", 3, 49, 0)
            c.finish()

    c = witness(counts, "alternates")
    for i in range(8):
        c("replace", ((10, command(FLIP if i % 2 else ID)),
                      (48, command(RELEASE if i % 2 else ID))))
        c("query", 3, 49, 0)
    # Restore the original object after an intervening repeated action.
    old = c.data[48]
    c("replace", ((48, command(None, 1)),))
    c("repeat", 48, LIMIT, 3)
    c("replace", ((48, old),))
    c("query", 3, 49, 0)
    c("repeat", 48, LIMIT, 3)
    # Two flips cancel across a split. Either half in isolation can matter.
    c("replace", ((39, command(FLIP)), (43, command(FLIP))))
    c("query", 3, 49, 0)
    c("replace", ((39, command()),))
    c("query", 3, 49, 0)
    for step in (1, 0, 1, 3, 1, 0):
        c("replace", ((3, command(ID, step)),))
        c("query", 3, 49, 0)
    c("replace", ((27, command()),))
    c("query", 3, 49, 0)
    c.finish()

    # A cancelling pair of whole pages is harmless only as a pair.
    data = [command()] * 53
    data[27] = command(CANCEL)
    data[33] = data[40] = command(FLIP)
    c = Case("collective cancellation", counts, tuple(data), 7, 5)
    c("query", 3, 49, 0)
    for pos, item in ((4, command(FLIP)), (5, command(FLIP)), (33, command())):
        c("replace", ((pos, item),))
        c("query", 3, 49, 0)
    c.finish()

    # A page edited under phase two must lose any prior phase-one version.
    data = [command()] * 37
    data[20] = command(None)
    c = Case("return to earlier state", counts, tuple(data), 5, 4)
    c("query", 1, 36, 0)
    for pos, item in ((3, command(ID, 1)), (3, command(ID, 2)),
                      (20, command(CANCEL)), (3, command(ID, 1))):
        c("replace", ((pos, item),))
        c("query", 1, 36, 0)
    c.finish()

    # Reversible maps cannot hide a changed tile behind a constant suffix.
    rotations = tuple(command(m) for m in (ID, FLIP, PHASE[0]))
    data = tuple(rotations[i % 3] for i in range(169))
    c = Case("aligned cuts", counts, data, 5, 1)
    for i in range(68):
        c("query", i, 169 - (i % 35), 0)
    for j, pos in enumerate((39, 40, 79, 80, 119, 120, 159, 160, 168)):
        c("replace", ((pos, rotations[(pos + 1) % 3]),))
        for k in range(7):
            c("query", j * 2 + k, 169 - k, 0)
    c.finish()

    c = Case("phase rotations", counts, (command(None, 1),) * 60, 4, 5)
    for i in range(60):
        for q in range(5):
            c("repeat", i, LIMIT, q)
    for i in (0, 59, 1):
        c("repeat", i, LIMIT, 4)
        c("replace", ((i, command(CANCEL)), (i, command(None, -1))))
        for n in (0, 9, 10, 11, LIMIT):
            c("repeat", i, n, 4)
    c.finish()


if __name__ == "__main__":
    if len(argv) != 3:
        raise SystemExit("usage  audit.py interval.py candidate.py")
    base = load("reference", argv[1]).Interval
    make = load("candidate", argv[2]).make
    for suite in (ordinary, adversarial):
        totals = Counter()
        suite(totals)
        operations = sum(totals.values()) - totals["writes"]
        replies = totals["query"] + totals["repeat"]
        print(suite.__name__, operations, "calls per engine", dict(totals),
              replies, "retained replies checked per engine")
