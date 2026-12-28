"""Differential checks for ordered interval queries and repeated routing steps."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


BINS = 36
RING = (8, 1, 12, 3, 10, 2, 11, 5, 0, 7, 4, 9, 6)
MAIN = tuple(range(13, 22))
SPUR = tuple(range(22, 30))
SIDE = tuple(range(30, 35))
LIMIT = (1 << 63) - 1


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box(tuple):
    """Only the application can unpack a command or a report."""
    __slots__ = ()
    __hash__ = None

    def __new__(cls, payload):
        return tuple.__new__(cls, (payload,))

    def deny(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = deny
    __bool__ = __getitem__ = __iter__ = __len__ = __repr__ = deny


def unpack(box):
    if type(box) is not Box:
        raise AssertionError("wrong opaque type")
    return tuple.__getitem__(box, 0)


class Join:
    __hash__ = None

    def __call__(self, left, right):
        if left is None:
            return right
        if right is None:
            return left
        n, drops, head, tail = unpack(left)
        m, more, first, last = unpack(right)
        boundary = tail[-1][0] > first[0][0]
        return Box((n + m, drops + more + boundary,
                    (head + first)[:4], (tail + last)[-4:]))


class Scan:
    __hash__ = None

    def __call__(self, piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError("scanner needs a nonempty tuple")
        join = Join()
        report = None
        for pos, item in enumerate(piece, offset):
            code, routes, prints = unpack(item)
            nxt = routes[state]
            if prints[state]:
                mark = ((state, pos, code, nxt < state),)
                report = join(report, Box((1, 0, mark, mark)))
            state = nxt
        return state, report


def oracle(plan, indices, state):
    """Walk the input literally, recording every printed sheet before reducing."""
    sheets = []
    for pos in indices:
        code, routes, prints = plan[pos]
        new = routes[state]
        if prints[state]:
            sheets.append((state, pos, code, state > new))
        state = new
    if not sheets:
        return state, None
    drops = sum(sheets[j][0] < sheets[j - 1][0] for j in range(1, len(sheets)))
    return state, (len(sheets), drops, tuple(sheets[:4]), tuple(sheets[-4:]))


def long_run(index, count, lead, phase):
    """Closed form for the explicit all-print test route with command code 70."""
    size = len(RING)

    def at(i):
        if i < len(lead):
            return lead[i]
        return RING[(phase + i - len(lead)) % size]

    def sheet(i):
        return at(i), index, 70, at(i) > at(i + 1)

    # The entry edge belongs to the lead. Exactly count-1 edges are observed.
    laps, rest = divmod(count - 1 - len(lead), size)
    drops = sum(at(j) > at(j + 1) for j in range(len(lead) + rest))
    drops += laps * sum(RING[j] > RING[(j + 1) % size] for j in range(size))
    return at(count), (count, drops, tuple(sheet(j) for j in range(4)),
                       tuple(sheet(j) for j in range(count - 4, count)))


def exact(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(exact(a, b) for a, b in zip(x, y))
    return x == y


def check(raw, want, context):
    if want is None:
        if raw is not None:
            raise AssertionError((context, "mutator must return None"))
        return
    if type(raw) is not tuple or len(raw) != 2:
        raise AssertionError((context, "expected a plain pair"))
    got = raw[0], None if raw[1] is None else unpack(raw[1])
    if not exact(got, want):
        raise AssertionError((context, "expected", want, "received", got))


class Trial:
    def __init__(self, base, candidate, plan, width, states=BINS):
        self.plan = list(plan)
        self.input = tuple(map(Box, plan))
        args = self.input, Scan(), Join(), None
        self.engines = (base(*args, width=width, states=states),
                        candidate.make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, name, args, want):
        self.counts[name] += 1
        for role, engine in zip(("base", "candidate"), self.engines):
            context = role, name, self.counts[name], args if name != "replace" else ()
            got = getattr(engine, name)(*args)
            check(got, want, context)
            if want is not None:
                self.saved.append((got, want, context))

    def query(self, lo, hi, s=0):
        self.call("query", (lo, hi, s), oracle(self.plan, range(lo, hi), s))

    def repeat(self, i, n, s):
        self.call("repeat", (i, n, s), oracle(self.plan, [i] * n, s))

    def huge(self, i, n, lead, phase):
        s = lead[0] if lead else RING[phase]
        self.call("repeat", (i, n, s), long_run(i, n, lead, phase))

    def edit(self, *pairs):
        changes = tuple((pos, Box(cmd)) for pos, cmd in pairs)
        self.call("replace", (changes,), None)
        for pos, cmd in pairs:
            self.plan[pos] = cmd

    def clear(self):
        self.call("clear", (), None)

    def finish(self, label):
        del self.engines
        for raw, expected, context in self.saved:
            check(raw, expected, ("saved", context))
        print(label, "per engine", self.counts, "saved per engine", len(self.saved) // 2)


def advance(code, amount, print_sheet=True):
    return code, tuple((s + amount) % BINS for s in range(BINS)), (print_sheet,) * BINS


def branches(silent_lead=False):
    routes = list(range(BINS))
    for path, dest in ((RING, RING[0]), (MAIN, RING[5]),
                       (SPUR, MAIN[4]), (SIDE, RING[10])):
        for s, target in zip(path, path[1:] + (dest,)):
            routes[s] = target
    prints = tuple(not silent_lead or s in RING[1::2] for s in range(BINS))
    return (71 if silent_lead else 70), tuple(routes), prints


def ordinary(base, candidate):
    rand = Random(1).random

    def draw(n):
        return int(rand() * n)

    plan = [advance(i, 1 + draw(5), i % 6 != 0) for i in range(83)]
    plan[4] = (8, (3,) * BINS, (False,) * BINS)
    x = Trial(base, candidate, plan, 5)
    # First converge at a boundary, then request another end at the same anchor.
    for call in ((0, 83, 0), (1, 83, 2), (2, 83, 8), (0, 82, 9), (0, 83, 10)):
        x.query(*call)
    for positions in ((82,), (0, 5, 10, 80), (0, 5, 10, 15, 80)):
        x.edit(*((i, advance(i, 3, False)) for i in positions))
        for s in range(4):
            x.query(0, 83, s)
            x.query(4, 81, s)
        x.repeat(82, 17, 5)
    for j in range(96):
        if j % 29 == 0:
            x.clear()
        if j % 7 == 0:
            i = draw(83)
            x.edit((i, advance(11, 0)), (draw(83), advance(22, 3)),
                   (i, advance(33, 2 + draw(7), j % 2 == 0)))
        lo, hi = sorted((draw(84), draw(84)))
        x.query(lo, hi, draw(BINS))
        if j % 3 == 0:
            x.repeat(draw(83), draw(27), draw(BINS))
    x.edit()
    x.query(83, 83, 35)
    x.finish("ordinary")


def adverse(base, candidate):
    # Two transient paths merge before they enter a nonzero cycle phase.
    pos = 80
    plan = [advance(i, 0, False) for i in range(83)]
    plan[pos] = branches()
    x = Trial(base, candidate, plan, 5)
    ring = len(RING)
    x.repeat(pos, ring, RING[0])
    x.repeat(pos, ring + 1, RING[0])
    x.repeat(pos, 24, MAIN[0])
    x.repeat(pos, 9, SPUR[0])
    for phase, state in enumerate(RING):
        tail = ring - phase
        for count in (0, 1, 5, 6, tail - 1, tail, tail + 1, tail + ring + 3):
            x.repeat(pos, count, state)
        x.huge(pos, LIMIT - phase, (), phase)
    for lead, phase in ((MAIN, 5), (SPUR + MAIN[4:], 5), (SIDE, 10)):
        for n in (len(lead) - 1, len(lead), len(lead) + 1, 37):
            x.repeat(pos, n, lead[0])
        x.huge(pos, 1 << 62, lead, phase)
    for laps in range(1, 37):
        x.repeat(pos, ring * laps + 1, RING[0])
    x.query(0, 83)
    x.edit((pos, advance(7, 0)), (pos, branches(True)))
    for s in (SPUR[0], MAIN[4], RING[0], SIDE[1], 35):
        for count in (1, 6, 9, 13, 14, 41):
            x.repeat(pos, count, s)
        x.query(1, 83, s)
    # Evict the edited position, then revisit and explicitly clear.
    for i in range(80):
        x.repeat(i, 8, 3)
    x.repeat(pos, 41, SPUR[0])
    x.clear()
    x.edit((pos, branches()))
    x.huge(pos, LIMIT, SPUR + MAIN[4:], 5)
    x.query(79, 83, 0)
    x.finish("adverse")


def single_bin(base, candidate):
    # A one-bin finisher has no state changes. The code field still needs
    # to distinguish boolean flags from numerically equal integer labels.
    flag = (True, (0,), (True,))
    number = (1, (0,), (True,))
    blank = (0, (0,), (False,))
    x = Trial(base, candidate, [flag] + [blank] * 63 + [number], 4, 1)
    for lo, hi in ((0, 65), (1, 64), (0, 64), (1, 65), (0, 65)):
        x.query(lo, hi)
    x.repeat(64, 9, 0)
    x.edit((64, blank), (64, flag), (0, number))
    x.query(0, 65)
    x.repeat(64, 9, 0)
    x.edit((64, blank))
    x.query(1, 65)
    x.repeat(64, 9, 0)
    x.clear()
    x.query(0, 65)
    x.finish("single-bin")


def main(interval_path, candidate_path):
    base = load("reference_interval", interval_path).Interval
    candidate = load("tested_candidate", candidate_path)
    ordinary(base, candidate)
    adverse(base, candidate)
    single_bin(base, candidate)
    edge = Trial(base, candidate, (), 1, 1)
    edge.query(0, 0)
    edge.edit()
    edge.clear()
    edge.finish("empty")
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
