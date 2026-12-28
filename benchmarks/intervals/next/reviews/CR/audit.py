"""Independent ordered print-strip checks for two trusted interval modules."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque operation")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __bool__ = forbidden
    __lt__ = __le__ = __gt__ = __ge__ = forbidden


def typed(actual, want):
    if type(actual) is not type(want):
        return False
    if type(want) is tuple:
        return len(actual) == len(want) and all(typed(a, b) for a, b in zip(actual, want))
    return actual == want


class Audit:
    def __init__(self, base, make, items, scan, join, identity, width, states):
        args = items, scan, join, Box(identity)
        self.engines = (base(*args, width=width, states=states),
                        make(base, *args, width=width, states=states))
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)

    def call(self, method, args, expected):
        self.counts[method] += 1
        for name, engine in zip(("base", "candidate"), self.engines):
            context = (name, sum(self.counts.values()), method)
            answer = getattr(engine, method)(*args)
            if expected is None:
                assert answer is None, context
            else:
                self.verify(context, answer, expected)
                self.saved.append((context, answer, expected))

    @staticmethod
    def verify(context, answer, expected):
        assert type(answer) is tuple and len(answer) == 2, context
        assert type(answer[1]) is Box, context
        value = answer[0], answer[1].value
        assert typed(value, expected), (context, value, expected)

    def finish(self, case):
        self.engines = ()
        for context, answer, expected in self.saved:
            self.verify(context, answer, expected)
        print(case, self.counts, "saved answers across both engines", len(self.saved))


def preview(base, make, states, seed):
    # An instruction prints a mark at the current roller phase, then advances.
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        marks = []
        for i, command in enumerate(piece, offset):
            ink, advance = command.value
            marks.append((i, ink, state, state == 0))
            state = (state + advance) % states
        return state, Box(tuple(marks))

    def join(a, b):
        return Box(a.value + b.value)

    rng = Random(seed)
    n = 67
    commands = [(rng.randrange(6), rng.randrange(4)) for _ in range(n)]
    items = tuple(map(Box, commands))
    audit = Audit(base, make, items, scan, join, (), 5, states)

    def read(method, a, b, state=0):
        # Absolute phase from unwrapped displacement, independent of scan and join.
        distance = state
        expected = []
        positions = range(a, b) if method == "query" else (a,) * b
        for i in positions:
            phase = distance % states
            expected.append((i, commands[i][0], phase, not phase))
            distance += commands[i][1]
        audit.call(method, (a, b, state), (distance % states, tuple(expected)))

    def write(edits):
        payload = tuple((i, Box(cmd)) for i, cmd in edits)
        audit.call("replace", (payload,), None)
        for i, cmd in edits:
            commands[i] = cmd

    # Fill overlapping ranges from both ends. States 0, 4, 8 and 12 collide
    # in a four-way residue table. The last block is short.
    for s in (0, 4, 8, 12, 0):
        for lo, hi in ((0, n), (3, n), (7, 63), (0, 64), (1, 62), (60, 60)):
            read("query", lo, hi, s % states)
    write(((66, (5, 2)),))
    read("query", 0, n)
    read("repeat", 66, 11)
    # Queue several overlapping batches before the next whole-array read.
    for shift in (1, 2, 3):
        write(tuple((i, (shift, (i + shift) % 4)) for i in range(66, -1, -5))
              + ((0, (9, 0)), (0, (shift, 1))))
        read("query", 4, 64)
        read("repeat", 66, 11)
    read("query", 0, n)
    read("query", 0, n)
    write(())
    for step in range(116):
        s = rng.randrange(states)
        if step in (21, 77):
            audit.call("clear", (), None)
        elif step % 7 == 0:
            j = rng.randrange(n)
            write(((j, (7, 3)), (rng.randrange(n), (8, 2)), (j, (1, 0))))
        elif step % 3 == 0:
            read("repeat", rng.randrange(n), rng.randrange(26), s)
        else:
            lo = rng.randrange(n + 1)
            read("query", lo, rng.randrange(lo, n + 1), s)
    audit.finish(("preview", states, seed))


def ink_summary(index, ink, state, count):
    """Use the arithmetic progression of positions occupied by each roller phase."""
    weight = ink + index + 1
    if not ink:  # Hold the roller phase while printing the base coat.
        mass = weight * (state + 1) * count
        return state, (count, mass, mass * (count + 1) // 2)
    lead = min(count, max(0, 4 - state))
    mass = moment = 0
    for j in range(lead):
        amount = (state + j + 1) * weight
        mass += amount
        moment += (j + 1) * amount
    state += lead
    if count > lead:
        lo, period = (4, 5) if state < 9 else ((9, 3) if state < 12 else (12, 1))
        for phase in range(lo, lo + period):
            first = lead + 1 + (phase - state) % period
            if first <= count:
                copies = 1 + (count - first) // period
                amount = weight * (phase + 1)
                mass += copies * amount
                moment += amount * (copies * first + period * copies * (copies - 1) // 2)
        state = lo + (state - lo + count - lead) % period
    return state, (count, mass, moment)


def rotations(base, make):
    # Four priming phases, a five-phase loop, a separate three-phase loop and idle.
    advance = (1, 2, 3, 4, 5, 6, 7, 8, 4, 10, 11, 9, 12)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        mass = moment = 0
        for j, cell in enumerate(piece, 1):
            amount = (state + 1) * (cell.value + offset + j)
            mass += amount
            moment += j * amount
            if cell.value:
                state = advance[state]
        return state, Box((len(piece), mass, moment))

    def join(a, b):
        n, m, x = a.value
        k, d, y = b.value
        return Box((n + k, m + d, x + y + n*d))

    ink = [7] * 131
    single = Box(7)
    audit = Audit(base, make, (single,) * len(ink), scan, join, (0, 0, 0), 6, 13)

    def run(i, s, count):
        audit.call("repeat", (i, count, s), ink_summary(i, ink[i], s, count))

    maximum = (1 << 63) - 1
    # One fixed point per offset. Cross the generation boundary, then revisit.
    for i in range(len(ink)):
        run(i, 12, 1 << 62)
    run(0, 12, 1 << 62)
    index = 17
    for new_ink in (7, 29):
        if new_ink != ink[index]:
            # Hold the roller between two cyclic programs at the same offset.
            for value in (0, new_ink):
                audit.call("replace", (((index, Box(1)), (index, Box(value))),), None)
                ink[index] = value
                if not value:
                    for state in (0, 7, 10):
                        run(index, state, maximum)
        # Start a short walk before discovering the full ring from phase 0.
        run(index, 7, 2)
        run(index, 0, 9)
        for s in (7, 8, 4, 5, 6, 9, 11, 10, 12, 1, 3, 2, 0):
            for count in (0, 1, 2, 3, 4, 5, 6, 9, 10, (1 << 41) + 3, maximum, 3):
                run(index, s, count)
    audit.call("clear", (), None)
    run(index, 0, maximum)
    run(index, 7, maximum)
    audit.finish("rotations")


def main(original, candidate):
    base = load("original_interval", original).Interval
    make = load("audited_candidate", candidate).make
    for seed in (1, 2):
        for states in (1, 13):
            preview(base, make, states, seed)
    rotations(base, make)
    print("PASS")


if __name__ == "__main__":
    main(*argv[1:])
