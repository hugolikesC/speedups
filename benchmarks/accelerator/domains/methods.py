"""Four stream constructors. No cache, translation or result crosses a job."""
from datetime import date
from heapq import nlargest
from itertools import repeat
from operator import itemgetter

from fixtures import COLORS, NAMES, STAGES

METHODS = ("Direct", "Memo", "Domain", "Tailored")
CAPACITY = 4096


def ensure(ok, message):
    if not ok:
        raise ValueError(message)


def select(values, k):
    if not k:
        return values
    return tuple(nlargest(k, range(len(values)), key=values.__getitem__))


def materialize(spec, values):
    if spec.binary:
        if spec.task == "clean":
            return bytes(x for x in values if x is not None)
        return bytes(values)
    return select(tuple(values), spec.k)


def direct(spec, state, first, *posts):
    read = state.__getitem__

    def apply(keys, changes=None):
        if changes is None:
            values = map(first, keys)
        else:
            state.update(changes)
            values = map(first, keys, repeat(read))
        for post in posts:
            values = map(post, values)
        return materialize(spec, values)

    return apply


class Memo(dict):
    """Lazy final values. In these tasks each watched key always reads the same field."""
    def __init__(self, spec, state, first, *posts):
        self.spec, self.state, self.first, self.posts = spec, state, first, posts
        self.readers = {name: set() for name in state}

    def read(self, name):
        self.readers[name].add(self.current)
        return self.state[name]

    def __missing__(self, x):
        self.current = x
        value = self.first(x, self.read) if self.state else self.first(x)
        for post in self.posts:
            value = post(value)
        self[x] = value
        return value

    def __call__(self, keys, changes=None):
        if changes:
            for name, value in changes.items():
                if self.state[name] != value:
                    self.state[name] = value
                    for x in self.readers[name]:
                        del self[x]
                    self.readers[name].clear()
        return materialize(self.spec, map(self.__getitem__, keys))


def nearest(x):
    # The palette is two RGB cubes plus one extra gray. Each cube has
    # an independent nearest corner in each channel. Break ties by index.
    r, g, b = (x//32)*255//7, (x//4 % 8)*255//7, x%4*85
    lo = (r > 64) + 2*(g > 64) + 4*(b > 64)
    hi = (r >= 128) + 2*(g >= 128) + 4*(b >= 128)
    best = (1 << 24, 0)
    for i in (8 if lo == 7 else lo, hi+8 if hi else 0, 7):
        a, p, q = COLORS[i]
        best = min(best, ((a-r)**2 + (p-g)**2 + (q-b)**2, i))
    return best[1]


def gather(keys, table):
    if len(keys) < 2:
        return tuple(map(table.__getitem__, keys))
    return itemgetter(*keys)(table)


def tailored(spec, state):
    """Use the specific task formula, the partition of keys and standard primitives."""
    if spec.task == "fold":
        return bytes.lower
    if spec.task == "clean":
        table = bytes(range(256)).lower()
        drop = bytes(x for x in range(32) if x not in (9, 10)) + b"\x7f"
        return lambda keys: keys.translate(table, drop)
    if spec.task == "palette":
        table = bytes(map(nearest, range(256)))
        return lambda keys: keys.translate(table)
    if spec.task == "week":
        iso = (date.fromordinal(i).isocalendar() for i in range(730120, 730120+spec.size))
        table = tuple(year*100+week if day < 6 else None for year, week, day in iso)
        return lambda keys: gather(keys, table)

    # One mutable lookup per call, updated only in bands affected by effective changes.
    bands = {name: i for i, name in enumerate(NAMES)}
    if spec.binary:
        table = bytearray(256)

        def patch(name, bias):
            start = bands[name]*16
            for x in range(start, start+16):
                q = x + bias
                table[x] = 0 if q < 0 else 255 if q > 255 else q
    else:
        table = [0]*spec.size

        def patch(name, bias):
            multiplier = 10000+bias
            for x in range(bands[name], spec.size, 16):
                cents = ((100+x*311 % 20000)*multiplier + 5000)//10000
                table[x] = (cents+2)//5*5

    for name, bias in state.items():
        patch(name, bias)

    def apply(keys, changes):
        for name, bias in changes.items():
            if state[name] != bias:
                patch(name, bias)
                state[name] = bias
        if spec.binary:
            return keys.translate(table)
        return select(gather(keys, table), spec.k)

    return apply


def create(method, factory, spec, initial, stages):
    state = dict(initial)
    if method == "Direct":
        return direct(spec, state, *stages)
    if method == "Memo":
        return Memo(spec, state, *stages)
    if method == "Tailored":
        return tailored(spec, state)
    ensure(method == "Domain", "unknown method")
    engine = factory(capacity=CAPACITY, strategy="auto", verify=False)
    first, *posts = stages
    op = engine.watch(first, state) if spec.edits else engine.map(first)
    for post in posts:
        op = op.then(post)
    if spec.k:
        op = op.top(spec.k)
    return (op.bytes() if spec.binary else op.table(spec.size)).apply


def run(method, factory, spec, payload):
    initial, frames = payload
    apply = create(method, factory, spec, initial, STAGES[spec.task])
    if spec.edits:
        return tuple(apply(keys, dict(changes)) for keys, changes in frames)
    return tuple(apply(keys) for keys, _ in frames)


def check(actual, expected):
    ensure(type(actual) is tuple and len(actual) == len(expected), "wrong frame count")
    for i, (row, wanted) in enumerate(zip(actual, expected)):
        ensure(type(row) is type(wanted) and
               (type(row) is bytes or all(x is None or type(x) is int for x in row)) and
               row == wanted, f"invalid answer at frame {i}")


def counts(method, factory, spec, payload, expected):
    """Outside timing, count real callback invocations for every frame and stage."""
    initial, frames = payload
    stages = STAGES[spec.task]
    calls = [0]*len(stages)

    def instrument(index, fn):
        def counted(*args):
            calls[index] += 1
            return fn(*args)
        return counted

    wrapped = tuple(instrument(i, fn) for i, fn in enumerate(stages))
    apply = create(method, factory, spec, initial, wrapped)
    trace, result = [], []
    for keys, changes in frames:
        calls[:] = [0]*len(stages)
        result.append(apply(keys, dict(changes)) if spec.edits else apply(keys))
        if method == "Domain":
            stats = apply.__self__.stats
            ensure((stats.inputs, stats.evaluations, stats.downstream) ==
                   (len(keys), calls[0], sum(calls[1:])), "incorrect reported work")
        trace.append(calls.copy())
    check(tuple(result), expected)
    return trace
