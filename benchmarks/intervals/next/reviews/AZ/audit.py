"""Differential replay for two trusted interval implementations."""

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

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value was examined or changed")

    __setattr__ = __delattr__ = __bool__ = __hash__ = forbidden
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __repr__ = forbidden


def exact(actual, expected):
    if type(actual) is not type(expected):
        raise AssertionError((type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError(("length", len(actual), len(expected)))
        for a, b in zip(actual, expected):
            exact(a, b)
    elif actual != expected:
        raise AssertionError(("got", actual, "expected", expected))


def check_pair(result, expected):
    if type(result) is not tuple or len(result) != 2:
        raise AssertionError("expected a pair")
    state, body = result
    if type(body) is not (type(None) if expected[1] is None else Box):
        raise AssertionError("unexpected contribution type")
    exact((state, None if body is None else body.value), expected)


class Replay:
    def __init__(self, modules, items, scan, join, oracle, width, states):
        base, candidate = modules
        self.items = list(items)
        self.oracle = oracle
        self.saved = []
        self.counts = dict(query=0, repeat=0, replace=0, clear=0)
        args = (tuple(items), scan, join, None)
        self.engines = (base(*args, width=width, states=states),
                        candidate.make(base, *args, width=width, states=states))

    def call(self, name, *args, expected=None):
        self.counts[name] += 1
        if name == "query":
            lo, hi, q = args
            expected = self.oracle(self.items, range(lo, hi), q)
        elif name == "repeat" and expected is None:
            i, count, q = args
            if count > 512:
                raise AssertionError("large repeat needs a closed form")
            expected = self.oracle(self.items, (i,) * count, q)
        elif name == "replace":
            for i, item in args[0]:
                self.items[i] = item
        for engine_name, engine in zip(("base", "candidate"), self.engines):
            label = (engine_name, sum(self.counts.values()), name)
            try:
                result = getattr(engine, name)(*args)
                if expected is None:
                    exact(result, None)
                else:
                    check_pair(result, expected)
                    self.saved.append((label, result, expected))
            except Exception as error:
                raise AssertionError(label) from error

    def finish(self):
        self.engines = ()
        for label, result, expected in self.saved:
            try:
                check_pair(result, expected)
            except Exception as error:
                raise AssertionError(("saved", label)) from error
        return self.counts


# Pick slips omit cancelled lines and retain the absolute line number.
def picks(piece, offset, state):
    out = tuple((i, *item.value) for i, item in enumerate(piece, offset)
                if item.value is not None)
    return state, Box(out) if out else None


def concatenate(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return Box(a.value + b.value)


def slip_oracle(items, positions, state):
    slip = []
    for i in positions:
        if items[i].value is not None:
            code, quantity, urgent = items[i].value
            slip.append((i, code, quantity, urgent))
    return state, tuple(slip) if slip else None


def ordinary(modules, seed):
    rng = Random(seed)
    cancelled = Box(None)

    def line():
        return Box((rng.randrange(40), 1 + rng.randrange(9), rng.randrange(5) == 0))

    items = [line() for _ in range(67)]
    items[20:30] = [cancelled] * 10
    r = Replay(modules, items, picks, concatenate, slip_oracle, 5, 1)
    run = r.call
    run("query", 20, 30, 0)
    run("query", 67, 67, 0)
    run("repeat", 20, 2**63 - 1, 0, expected=(0, None))
    run("replace", ())
    for block in (6, 6, 6, 0, 0, 0, 13, 13, 13, 5, 5, 5):
        pos = 5 * block + rng.randrange(min(5, 67 - 5 * block))
        run("replace", ((pos, cancelled), (pos, line())))
        run("query", 0, 67, 0)
        run("repeat", pos, rng.randrange(10), 0)
        # Reuse one endpoint at a time across the directional-table threshold.
        for lo, hi in ((1, 61), (1, 59), (7, 59), (7, 61), (11, 63), (6, 67)):
            run("query", lo, hi, 0)
        run("replace", ((pos, r.items[pos]),))
        run("query", 0, 67, 0)
    run("replace", ((0, line()), (66, cancelled), (0, cancelled)))
    run("query", 0, 67, 0)
    run("clear")
    run("query", 0, 67, 0)
    return r.finish()


# A conveyor report gives length, number of dispatches, sum of one-based
# dispatch times, and the first and last (offset, incoming phase) records.
def conveyor(piece, offset, state):
    start = (offset, state)
    hits = times = 0
    for j, command in enumerate(piece):
        before = state
        if before == 2:
            hits += 1
            times += j + 1
        state = command.value[before]
    return state, Box((len(piece), hits, times, start, (offset + j, before)))


def combine(a, b):
    if a is None:
        return b
    if b is None:
        return a
    n, hits, times, first, _ = a.value
    m, more, later, _, last = b.value
    return Box((n + m, hits + more, times + later + n * more, first, last))


def belt_oracle(items, positions, q):
    trace = []
    for i in positions:
        trace.append((i, q))
        q = items[i].value[q]
    if not trace:
        return q, None
    events = [j for j, (_, incoming) in enumerate(trace, 1) if incoming == 2]
    return q, (len(trace), len(events), sum(events), trace[0], trace[-1])


def long_run(i, count, q):
    # For the advance command only. Phase 9 reaches phase 3 after four
    # steps. On the seven-phase ring, each dispatch is seven steps apart.
    delay, entry = (4, 3) if q == 9 else (0, q)
    first = delay + 1 + (2 - entry) % 7
    hits = 1 + (count - first) // 7
    times = hits * (2 * first + 7 * (hits - 1)) // 2
    end = 2 + (entry - 2 + count - delay) % 7
    last = 2 + (end - 3) % 7
    return end, (count, hits, times, (i, q), (i, last))


def adversarial(modules):
    advance = Box((1, 2, 3, 4, 5, 6, 7, 8, 2, 10, 11, 12, 3, 13, 15, 14))
    idle = Box(tuple(range(16)))
    home = Box((9,) * 16)
    items = [advance] * 73
    items[3], items[34] = idle, home
    r = Replay(modules, items, conveyor, combine, belt_oracle, 3, 16)
    run = r.call
    i = 21
    run("query", 0, 73, 9)
    run("query", 2, 70, 9)
    run("repeat", i, 35, 0)
    # Enter an already discovered cycle away from its anchor. Stop before,
    # exactly on, and beyond the anchor, then use the two other cycles.
    for q in (9, 3, 12, 13, 14, 15):
        for count in (5, 0, 1, 4, 6, 9, 10, 11, 14, 17, 31):
            run("repeat", i, count, q)
    for laps in range(2, 24):
        run("repeat", i, 7 * laps + laps % 7, 2)
    for q in (2, 3, 8, 9):
        for count in (2**62 - 1, 2**62, 2**63 - 1):
            run("repeat", i, count, q, expected=long_run(i, count, q))
    for pos in range(len(items)):
        run("repeat", pos, 19, 9)
    run("repeat", i, 37, 9)
    for value in (idle, home, advance):
        run("replace", ((i, advance), (34, value), (i, value)))
        run("repeat", i, 37, 9)
        run("query", 2, 70, 9)
        run("query", 0, 73, 9)
    run("clear")
    run("repeat", i, 2**63 - 1, 9, expected=long_run(i, 2**63 - 1, 9))
    run("query", 0, 73, 9)
    return r.finish()


if __name__ == "__main__":
    pair = load("original", argv[1]).Interval, load("subject", argv[2])
    for seed in (1, 2):
        print("Pick slips", seed, ordinary(pair, seed))
    print("Conveyor", adversarial(pair))
    print("All replies matched the oracle before and after engine release")
