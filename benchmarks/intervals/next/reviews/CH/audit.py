"""Differential checks for ordered machine logs and editable dispatch queues."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
import sys


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def __setattr__(self, *args):
        raise AssertionError('input or contribution mutated')

    def forbidden(self, *args):
        raise AssertionError('opaque value operation')

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __repr__ = __iter__ = forbidden


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(got, want):
    if type(got) is not type(want):
        raise AssertionError((type(got).__name__, type(want).__name__))
    if type(want) is tuple:
        if len(got) != len(want):
            raise AssertionError('tuple lengths differ')
        for a, b in zip(got, want):
            exact(a, b)
    elif got != want:
        raise AssertionError((got, want))


# After three loading strokes, the conveyor cycles through seven stations.
# The station active before a stroke determines whether it delivers a part.
def combine(left, right):
    t, qty, total = left.value
    dt, extra, subtotal = right.value
    return Opaque((t + dt, qty + extra, total + subtotal + t * extra))


def conveyor(piece, offset, state):
    assert type(piece) is tuple and piece
    elapsed = qty = total = 0
    for i, item in enumerate(piece, offset):
        action, ticks = item.value
        elapsed += ticks + i % 3
        if action == 'home':
            state = 0
        elif action == 'step':
            if state in (3, 5, 8):
                qty += 1
                total += elapsed
            state = 3 if state == 9 else state + 1
    return state, Opaque((elapsed, qty, total))


def stroke(state, n):
    # Closed form for n advances, including any remaining loading strokes.
    end = state + n
    return end if end < 3 else 3 + (end - 3) % 7


def line_oracle(items, op, args):
    lo, end, initial = args
    if op == 'query':
        # Simulate directly and retain the individual delivery times.
        now, state, times = 0, initial, []
        for i in range(lo, end):
            name, duration = items[i].value
            now += duration + i % 3
            if name == 'step':
                if state in (3, 5, 8):
                    times.append(now)
                state = stroke(state, 1)
            elif name == 'home':
                state = 0
        return state, (now, len(times), sum(times))

    name, duration = items[lo].value
    dt = duration + lo % 3
    n = end
    if name != 'step':
        state = 0 if n and name == 'home' else initial
        return state, (dt * n, 0, 0)
    # Each delivery station contributes an arithmetic progression of times.
    total = qty = 0
    for station in (3, 5, 8):
        first = 1 + max(0, 3 - initial) + (station - max(initial, 3)) % 7
        if first <= n:
            hits = 1 + (n - first) // 7
            total += dt * (hits * first + 7 * hits * (hits - 1) // 2)
            qty += hits
    return stroke(initial, n), (dt * n, qty, total)


def ordinary():
    # Learn a rotation starting halfway around the wheel. Approach it from
    # every loading and running phase, then edit before and after a range.
    yield 'repeat', (11, 7, 6)
    for state in range(10):
        for n in (0, 1, 2, 3, 6, 7, 8, 13, 14, 15, (1 << 63) - 1):
            yield 'repeat', (11, n, state)
    for k in range(150):
        yield 'repeat', (11, 7 * ((1 << 40) + k) + k % 7, k % 10)
    for k, action in enumerate(('hold', 'step', 'home', 'step')):
        edits = ((11, Opaque(('step', 5))), (7, Opaque(('hold', 4))),
                 (11, Opaque((action, 7 + k))))
        yield 'replace', (edits,)
        yield 'repeat', (11, (1 << 63) - 1, 9)
        for s in range(10):
            yield 'query', (0, 37, s)
            yield 'query', (s, 35 - s, s)
            yield 'repeat', (11, 2 + s, s)
            yield 'repeat', (7, 19, s)
        yield 'query', (37, 37, k)
        if k == 2:
            yield 'clear', ()
    yield 'replace', ((),)


# Dispatch keeps the earliest highest-priority ticket on the regular line.
# Every eleventh slot goes to a separate express line.
def priority(a, b):
    if a is None or (b is not None and b.value[0] > a.value[0]):
        return b
    return a


def dispatch(piece, offset, state):
    assert type(piece) is tuple and piece
    winner = None
    for index, item in enumerate(piece, offset):
        if index % 11 != 10:
            winner = priority(winner, item)
    return state, winner


def queue_oracle(items, op, args):
    lo, hi, state = args
    if op == 'repeat':
        return state, items[lo].value if hi and (lo + 1) % 11 else None
    return state, max((items[i].value for i in range(lo, hi) if (i + 1) % 11),
                      key=lambda v: v[0], default=None)


def adversarial(items):
    n = len(items)
    yield 'query', (0, n, 0)
    # Overlaps at multiple scales, unaligned edges and the last short leaf.
    for width in (16, 19, 24, 31, 63, 95, 131):
        for lo in range(n - width + 1):
            yield 'query', (lo, lo + width, 0)
    for i in range(n):
        yield 'repeat', (i, 1 if i % 9 == 0 else 3, 0)
    yield 'replace', (((1, items[1]),),)
    yield 'query', (0, n-1, 0)
    yield 'replace', (((8, Opaque((8, 8, False))),),)
    yield 'query', (0, n, 0)
    # Change a hidden runner-up, remove the winner, then change only
    # the metadata type. Repeat with a tie on the clipped leaf.
    for pos, rank, flag in ((8, 99, False), (1, 0, None), (8, 99, 0),
                            (156, 99, True), (8, 0, False), (156, 1, True)):
        yield 'repeat', (pos, 31, 0)
        yield 'replace', (((pos, Opaque((500, pos, None))),
                            (pos, Opaque((rank, pos, flag)))),)
        yield 'query', (2, n-1, 0)
        yield 'query', (0, n, 0)
        yield 'query', (0, 12, 0)
        yield 'repeat', (pos, 31, 0)
    yield 'replace', (tuple((i, Opaque((i % 4, i, True))) for i in range(0, n, 6)),)
    for _ in range(2):
        for i in range(11):
            yield 'query', (i, n-i, 0)
        yield 'query', (n, n, 0)
        yield 'clear', ()


def check_reply(reply, expected, identity, empty):
    if expected is None:
        exact(reply, None)
        return
    if type(reply) is not tuple or len(reply) != 2:
        raise AssertionError('expected a pair')
    state, value = reply
    if empty and value is not identity:
        raise AssertionError('lost supplied identity')
    if value is not None and type(value) is not Opaque:
        raise AssertionError('wrong contribution type')
    exact((state, None if value is None else value.value), expected)


def exercise(name, base, make, spec, oracle, ops, width, states):
    items, scan, join, identity = spec
    model = list(items)
    counters = Counter()
    saved = []
    engines = (base(*spec, width=width, states=states),
               make(base, *spec, width=width, states=states))
    for number, (op, args) in enumerate(ops, 1):
        counters[op] += 1
        empty = False
        if op == 'replace':
            for i, item in args[0]:
                model[i] = item
            expected = None
        elif op == 'clear':
            expected = None
        else:
            expected = oracle(model, op, args)
            empty = args[0] == args[1] if op == 'query' else args[1] == 0
        for kind, engine in zip(('original', 'candidate'), engines):
            try:
                answer = getattr(engine, op)(*args)
                check_reply(answer, expected, identity, empty)
            except Exception as err:
                raise AssertionError((name, number, kind, op, expected)) from err
            if expected is not None:
                saved.append((number, kind, answer, expected, empty))
    del engines, engine
    for number, kind, answer, expected, empty in saved:
        try:
            check_reply(answer, expected, identity, empty)
        except Exception as err:
            raise AssertionError((name, number, kind, 'retained answer')) from err
    print(name, dict(counters), 'per implementation, retained replies', len(saved))


def main(interval_path, candidate_path):
    base = load('baseline_interval', interval_path).Interval
    make = load('tested_candidate', candidate_path).make
    line = tuple(Opaque(('home' if i % 13 == 0 else 'hold' if i % 5 == 2 else 'step',
                         i % 7 + 2)) for i in range(37))
    exercise('conveyor', base, make, (line, conveyor, combine, Opaque((0, 0, 0))),
             line_oracle, ordinary(), 5, 10)
    tasks = tuple(Opaque((100 if i == 1 else 90 if i == 14 else i % 9, i, False))
                  for i in range(157))
    exercise('dispatch', base, make, (tasks, dispatch, priority, None),
             queue_oracle, adversarial(tasks), 6, 1)
    print('Both implementations matched the independent oracles.')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
