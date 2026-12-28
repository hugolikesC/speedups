"""Audit two reviewed interval modules with a packing carousel workload."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def denied(self, *args):
        raise AssertionError("unsupported access to opaque value")

    __setattr__ = __delattr__ = __repr__ = __bool__ = denied
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = denied


EDGE = 32
LIMIT = (1 << 63) - 1
UNIT = Opaque((0, 0, (), ()))


def scan(piece, offset, state):
    """Two setup advances, then one packed unit per advance on five pockets."""
    if type(piece) is not tuple or not piece:
        raise AssertionError("bad scan slice")
    log = []
    total = 0
    for i, token in enumerate(piece, offset):
        before, code, units = state, token.value, 0
        if code < 0:
            state = 0
        for _ in range(code):
            if state >= 2:
                units += 1
            state = 2 if state == 6 else state + 1
        log.append((i, code, before, state, units, bool(units)))
        total += units
    return state, Opaque((len(piece), total, tuple(log[:EDGE]), tuple(log[-EDGE:])))


def join(a, b):
    n, u, head, tail = a.value
    m, v, left, right = b.value
    return Opaque((n + m, u + v, (head + left)[:EDGE], (tail + right)[-EDGE:]))


# The oracle uses absolute advances, without the callbacks or an orbit table.
def position(state, code, count):
    if code < 0:
        return 0 if count else state
    step = state + code * count
    return step if step < 2 else 2 + (step - 2) % 5


def event(i, code, before):
    after = position(before, code, 1)
    units = max(0, code - max(0, 2 - before))
    return i, code, before, after, units, units != 0


def expected_range(data, lo, hi, state):
    records = []
    for i in range(lo, hi):
        record = event(i, data[i], state)
        records.append(record)
        state = record[3]
    total = sum(r[4] for r in records)
    return state, (hi - lo, total, tuple(records[:EDGE]), tuple(records[-EDGE:]))


def expected_repeat(data, index, count, state):
    code = data[index]

    def at(j):
        return event(index, code, position(state, code, j))

    total = max(0, count * code - max(0, 2 - state))
    head = tuple(at(j) for j in range(min(EDGE, count)))
    tail = tuple(at(j) for j in range(max(0, count - EDGE), count))
    return position(state, code, count), (count, total, head, tail)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def verify(result, expected, context):
    if expected is None:
        if result is not None:
            raise AssertionError((context, "mutator did not return None"))
        return
    if type(result) is not tuple or len(result) != 2 or type(result[1]) is not Opaque:
        raise AssertionError((context, "wrong answer shape"))
    if expected[1][0] == 0 and result[1] is not UNIT:
        raise AssertionError((context, "empty operation lost identity"))
    actual = result[0], result[1].value
    if not same(actual, expected):
        raise AssertionError((context, "expected", expected, "observed", actual))


class Replay:
    def __init__(self, original, target, name, commands, width):
        self.name = name
        self.commands = commands
        self.model = list(commands)
        self.initial = tuple(map(Opaque, commands))
        self.live = list(self.initial)
        args = self.initial, scan, join, UNIT
        self.engines = (original(*args, width=width, states=7),
                        target.make(original, *args, width=width, states=7))
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        self.saved = []

    def step(self, method, *args):
        self.counts[method] += 1
        expected = None
        if method == "query":
            expected = expected_range(self.model, *args)
        elif method == "repeat":
            expected = expected_repeat(self.model, *args)
        elif method == "replace":
            for i, value in args[0]:
                self.model[i] = value.value
                self.live[i] = value
        for label, engine in zip(("original", "candidate"), self.engines):
            context = (self.name, sum(self.counts.values()), method, label)
            result = getattr(engine, method)(*args)
            verify(result, expected, context)
            if expected is not None:
                self.saved.append((result, expected, context))

    def finish(self):
        if not same(tuple(token.value for token in self.initial), self.commands):
            raise AssertionError("input items changed")
        for result, expected, context in self.saved:
            verify(result, expected, ("retained", context))
        print(self.name, sum(self.counts.values()), "calls per engine", self.counts)


def ordinary(job):
    rng = Random(1)
    step = job.step
    n = len(job.initial)
    step("replace", ())
    step("repeat", 0, 0, 3)
    for batch in range(12):
        i = rng.randrange(n)
        state = rng.randrange(7)
        step("query", 0, n, state)
        step("repeat", i, 2 + rng.randrange(30), state)
        step("replace", ((i, Opaque(rng.randrange(-1, 4))),))
        step("repeat", i, 2 + rng.randrange(30), state)
        lo = rng.randrange(n)
        step("query", lo, rng.randrange(lo, n + 1), state)
        if batch in (4, 10):
            step("clear")


def adversarial(job):
    step = job.step
    step("query", 0, 53, 0)
    step("query", 0, 53, 1)
    # Same windows with changing incoming states, including no-op outer edits.
    for i in range(12):
        edits = ((0, job.live[0]), (6, Opaque(3)), (43, Opaque(i % 3)),
                 (6, Opaque(i % 4)), (52, job.live[52]))
        step("replace", edits)
        step("query", 0, 53, 0)
        step("query", 7, 43, i % 7)
        step("query", 2, 51, 2)
        step("repeat", 6, 11, 1)
    # Fill the side cache, move the edit inside an old gap, then return
    # to the earlier window and request the original side with the same state.
    for code in (2, 3):
        step("replace", ((40, Opaque(code)),))
    for lo in range(34):
        step("query", lo, 40, lo % 7)
    for index, code in ((40, 0), (15, -1), (40, 2), (40, 1)):
        step("replace", ((index, Opaque(code)),))
        step("query", 0, 40, 0)
        step("query", 0, 53, 0)
    # Change only internal positions in the same larger bounding interval.
    for i in range(4):
        positions = (3, 4, 8, 9 + i, 15, 22, 23, 24, 51)
        step("replace", tuple((p, Opaque((p + i) % 4)) for p in positions))
        step("query", 0, 53, i)
        step("query", 0, 3, 1)
    step("replace", tuple((i, Opaque(1 + i % 3)) for i in range(53)))
    step("query", 0, 53, 0)
    step("clear")
    # Fill orbit and exact tables using distinct starts, then revisit old keys.
    for index in range(20):
        for state in range(7):
            step("repeat", index, LIMIT, state)
    for j in range(900):
        lo = j // 21
        step("query", lo, lo + 1 + (j // 7) % 3, j % 7)
    for count in (2, 6, 7, 8, 11, 12, 13, LIMIT, LIMIT - 1, 1, LIMIT - 4):
        step("repeat", 0, count, 0)
    step("replace", ((0, Opaque(-1)), (0, Opaque(2))))
    step("repeat", 0, LIMIT, 0)
    step("replace", ((0, Opaque(-1)),))
    step("repeat", 0, LIMIT, 6)
    step("clear")
    step("query", 0, 53, 6)


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(original_path, candidate_path):
    original = load("original", original_path).Interval
    target = load("candidate", candidate_path)
    regular = Replay(original, target, "ordinary", (1, 2, 1, 0, 3, -1, 2) * 5, 5)
    stress = Replay(original, target, "adversarial", (1,) * 53, 4)
    regular.step("query", 0, 35, 0)
    adversarial(stress)
    ordinary(regular)
    regular.step("query", 35, 35, 6)
    regular.step("clear")
    regular.finish()
    stress.finish()
    print("All immediate and retained replies matched")


if __name__ == "__main__":
    main(*argv[1:])
