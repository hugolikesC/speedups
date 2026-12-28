"""Audit two reviewed interval modules on indexed motion programs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
from random import Random
import sys


class Opaque(tuple):
    __slots__ = ()
    __hash__ = None

    def deny(self, *args):
        raise AssertionError("unexpected use of an opaque value")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = deny
    __iter__ = __getitem__ = __len__ = __bool__ = __repr__ = deny


class Command(Opaque):
    __slots__ = ()


class Motion(Opaque):
    __slots__ = ()


def fields(value):
    return tuple.__getitem__(value, slice(None))


def command(index, travel, advance):
    return Command((index + travel, advance))


def scanner(phases):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece or type(state) is not int:
            raise AssertionError("invalid scanner input")
        position = low = high = area = 0
        for i, item in enumerate(piece, offset):
            target, advance = fields(item)
            position += target - i + state - phases // 2
            low = min(low, position)
            high = max(high, position)
            area += position
            state = (state + advance) % phases
        return state, Motion((len(piece), position, low, high, area))
    return scan


def join(left, right):
    n, x, low, high, area = fields(left)
    m, y, floor, ceiling, tail = fields(right)
    return Motion((n + m, x + y, min(low, x + floor), max(high, x + ceiling),
                   area + m * x + tail))


def range_answer(items, phases, lo, hi, state):
    # Recover every phase and displacement independently via prefix sums.
    commands = [fields(item) for item in items[lo:hi]]
    turns = tuple(accumulate((a for _, a in commands), initial=state))
    steps = (t - lo - j + turns[j] % phases - phases // 2
             for j, (t, _) in enumerate(commands))
    positions = tuple(accumulate(steps, initial=0))
    return turns[-1] % phases, (hi - lo, positions[-1], min(positions),
                                 max(positions), sum(positions))


def repeat_answer(items, phases, index, count, state):
    # The phase always returns after 'phases' visits. Successive periods
    # translate the same path by an arithmetic progression of offsets.
    t, advance = fields(items[index])
    steps = (t - index + (state + i * advance) % phases - phases // 2
             for i in range(phases))
    path = tuple(accumulate(steps, initial=0))
    q, r = divmod(count, phases)
    drift = path[-1]
    tail = tuple(q * drift + p for p in path[:r + 1])
    extrema = tail
    if q:
        extrema += path + tuple((q - 1) * drift + p for p in path)
    area = q * sum(path) + phases * drift * q * (q - 1) // 2 + sum(tail[1:])
    return (state + advance * count) % phases, (
        count, tail[-1], min(extrema), max(extrema), area)


def validate(answer, expected, context):
    if expected is None:
        if answer is not None:
            raise AssertionError((context, "mutator must return None"))
        return
    if (type(answer) is not tuple or len(answer) != 2 or
            type(answer[0]) is not int or type(answer[1]) is not Motion):
        raise AssertionError((context, "incorrect reply types"))
    values = fields(answer[1])
    got = answer[0], values
    if not all(type(v) is int for v in values) or got != expected:
        raise AssertionError((context, "expected", expected, "got", got))


class Audit:
    def __init__(self, base, make, name, items, width, phases):
        self.name = name
        self.items = list(items)
        self.phases = phases
        self.unit = Motion((0, 0, 0, 0, 0))
        args = tuple(items), scanner(phases), join, self.unit
        self.engines = (("reference", base(*args, width=width, states=phases)),
                        ("candidate", make(base, *args, width=width, states=phases)))
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def run(self, op, args=(), expected=None):
        self.counts[op] += 1
        for name, engine in self.engines:
            context = self.name, name, sum(self.counts.values()), op
            answer = getattr(engine, op)(*args)
            validate(answer, expected, context)
            if expected is not None:
                if expected[1][0] == 0 and answer[1] is not self.unit:
                    raise AssertionError((context, "identity replaced"))
                self.saved.append((answer, expected, context))

    def query(self, lo, hi, state=0):
        args = lo, hi, state
        self.run("query", args, range_answer(self.items, self.phases, *args))

    def repeat(self, i, n, state=0):
        args = i, n, state
        self.run("repeat", args, repeat_answer(self.items, self.phases, *args))

    def replace(self, edits):
        for i, new in edits:
            self.items[i] = new
        self.run("replace", (edits,))

    def finish(self):
        self.engines = ()
        for answer, expected, context in self.saved:
            validate(answer, expected, context)
        print(self.name, self.counts, "saved replies", len(self.saved))


def ordinary(base, make, seed, phases):
    rng = Random(seed)
    n = 83
    def draw(i):
        return command(i, rng.randrange(-8, 10), rng.randrange(-3, 4))

    obj = Audit(base, make, "schedule-" + str(seed), tuple(map(draw, range(n))), 6, phases)
    obj.replace(())
    obj.query(0, 0)
    obj.repeat(n - 1, 0, phases - 1)
    for j in range(48):
        state = rng.randrange(phases)
        i = rng.randrange(n)
        if j % 3 == 0:
            obj.replace(((i, draw(i)), (0, draw(0)), (i, draw(i))))
        obj.query(i, rng.randrange(i, n + 1), state)
        obj.query(0, n, state)
        obj.repeat(i, (0, 1, 7, 8, 31, 2**40 + 3, 2**63 - 1)[j % 7], state)
        if j in (20, 37):
            obj.run("clear")
    obj.finish()


def gaps(base, make):
    obj = Audit(base, make, "moving-gaps", tuple(command(i, 1, 1) for i in range(211)), 13, 7)
    hot = (12, 13, 56, 101, 102, 145, 201)
    views = ((5, 210, 2), (5, 210, 3), (0, 211, 0), (13, 205, 4))
    for args in views:
        obj.query(*args)
    # Repeated locations train a partition. Vary the first run's exit
    # phase to populate four entries in the subsequent gaps.
    for j, phase in enumerate((0, 0, 1, 2, 3, 3, 0, 1, 2, 4, 5, 6, 0)):
        obj.repeat(12, 2**63 - 1, 1)
        edits = tuple((i, command(i, j - 8, phase if i == 12 else 0)) for i in hot)
        obj.replace(((12, command(12, 70, 6)),) + edits)
        if j == 5:
            # Five extra changes within the twelve-position budget, plus
            # writes just outside the half-open interval, before requerying.
            obj.replace(tuple((i, command(i, -31, 1)) for i in (4, 5, 55, 100)))
            obj.replace(tuple((i, command(i, 53, 1)) for i in (144, 209, 210)))
        for args in views:
            obj.query(*args)
        obj.repeat(12, 2**63 - 1, 1)
    # Replace only former gaps, then overflow a view's cumulative dirty set.
    obj.replace(((57, command(57, -87, 4)), (100, command(100, 22, 2))))
    obj.query(5, 210, 2)
    for start in (60, 80):
        obj.replace(tuple((i, command(i, 8, 3)) for i in range(start, start + 7)))
    obj.query(5, 210, 2)
    obj.replace(((5, command(5, -70, 5)), (5, obj.items[5])))
    obj.query(5, 210, 2)
    obj.replace(((101, command(101, -7, 2)),))
    obj.run("clear")
    obj.query(0, 211, 6)
    obj.query(5, 210, 2)
    obj.repeat(101, 127, 3)
    obj.finish()


def pressure(base, make):
    obj = Audit(base, make, "eviction", tuple(command(i, i % 5, 1) for i in range(1031)), 1, 7)
    for i in range(76):
        obj.repeat(i, 31, i % 7)
    obj.repeat(0, 31)
    for i in range(42):
        # Let the phase at a common tree node vary despite shifting starts.
        obj.query(960 + i, 1031, (3 * i + 1) % 7)
    obj.replace(((1003, command(1003, -4, 0)), (1030, command(1030, 23, 3))))
    for i in range(9):
        obj.query(960, 1031, i % 7)
    obj.replace(((1024, command(1024, 9, 0)),))
    for i in reversed(range(7)):
        obj.query(960, 1031, i)
    obj.run("clear")
    obj.repeat(1003, 2**63 - 1)
    obj.finish()


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original, candidate):
    base = load("interval_base", original).Interval
    make = load("interval_candidate", candidate).make
    ordinary(base, make, 1, 1)
    ordinary(base, make, 2, 7)
    gaps(base, make)
    pressure(base, make)
    print("PASS")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
