"""Differential checks of interval and repetition answers for a staging buffer."""

import importlib.util
import sys
from collections import Counter
from dataclasses import dataclass
from random import Random


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared opaque values")

    __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __eq__


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class Station(Opaque):
    advance: tuple
    flow: tuple


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class Balance(Opaque):
    ticks: int
    net: int
    area: int
    low: int
    first: int


EMPTY = Balance(0, 0, 0, 0, 0)


def scan(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int or type(state) is not int:
        raise AssertionError("invalid scanner arguments")
    net = area = low = first = 0
    for tick, station in enumerate(piece, 1):
        net += station.flow[state] + (offset + tick - 1) % 5 - 2
        area += net
        if net < low:
            low, first = net, tick
        state = station.advance[state]
    return state, Balance(len(piece), net, area, low, first)


def join(a, b):
    low, first = a.low, a.first
    if a.net + b.low < low:
        low, first = a.net + b.low, a.ticks + b.first
    return Balance(a.ticks + b.ticks, a.net + b.net,
                   a.area + b.area + a.net * b.ticks, low, first)


def expected(data, op, args):
    """Use explicit stock levels. For long runs sum a translated periodic trace."""
    if op == 'replace':
        for i, value in args[0]:
            data[i] = value
        return None
    if op == 'clear':
        return None
    lo, n, state = args
    if op == 'query':
        positions = range(lo, n)
    else:
        size = len(data[lo].advance)
        positions = (lo,) * min(n, 2 * size)

    levels, phases = [0], [state]
    for i in positions:
        delta = data[i].flow[state] - 2 + i % 5
        levels.append(levels[-1] + delta)
        state = data[i].advance[state]
        phases.append(state)
    if op == 'query' or n == len(positions):
        low = min(levels)
        return state, len(positions), levels[-1], sum(levels), low, levels.index(low)

    # After S steps through S states the controller is on a cycle. The next
    # S steps include a return. Work with the actual sampled stock levels.
    period = phases.index(phases[size], size + 1) - size
    copies, tail = divmod(n - size, period)
    drift = levels[size + period] - levels[size]
    lap = levels[size:size + period + 1]
    start = levels[:size + 1]
    end = lap[:tail + 1]
    # A falling trajectory reaches its lowest complete turn on the last lap.
    k = copies - 1 if drift < 0 else 0
    low, first = min((min(start), start.index(min(start))),
                     (min(lap) + k * drift, size + k * period + lap.index(min(lap))),
                     (min(end) + copies * drift, n - tail + end.index(min(end))))
    area = (sum(start) + copies * sum(lap[1:])
            + period * drift * copies * (copies - 1) // 2
            + sum(end[1:]) + tail * copies * drift)
    return phases[size + tail], n, end[-1] + copies * drift, area, low, first


def unpack(answer, op):
    if op in ('clear', 'replace'):
        if answer is not None:
            raise AssertionError("mutator must return None")
        return None
    if type(answer) is not tuple or len(answer) != 2 or type(answer[1]) is not Balance:
        raise AssertionError("wrong answer type")
    state, b = answer
    values = state, b.ticks, b.net, b.area, b.low, b.first
    if any(type(x) is not int for x in values):
        raise AssertionError("wrong state or contribution field type")
    return values


def station(route, bias):
    return Station(route, tuple((3 * s + 2) % 7 - 3 + bias for s in range(len(route))))


def ordinary():
    rng = Random(1)
    run = (1, 2, 3, 4, 0, 6, 2, 1, 7)
    reset = (5, 6, 5, 5, 5, 6, 7, 8, 8)
    choices = tuple(station(route, b) for route in (run, reset) for b in (-1, 0, 1))
    items = tuple(rng.choice(choices) for _ in range(79))
    n = len(items)
    yield items, 7
    yield 'query', 0, n, 0
    yield 'replace', ()
    for t in range(56):
        i = rng.randrange(n)
        state = rng.randrange(9)
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        job = 'repeat', i, rng.choice((0, 1, 2, 8, 20, 95, 2500)), state
        yield 'query', a, b, state
        yield job
        if t % 2 == 0:
            yield 'replace', ((i, rng.choice(choices)), (n - 1, rng.choice(choices)),
                              (i, rng.choice(choices)))
        yield job
        yield 'query', 0, n, state
        if t % 9 == 0:
            yield 'clear',
            yield 'query', 0, n, state
    yield 'query', n, n, 0


def adversarial():
    # Paths from 11 and 14 enter different points of the first resolved route.
    branches = (1, 2, 3, 4, 5, 6, 0, 8, 9, 10, 4, 12, 13, 8, 15, 16, 5,
                18, 19, 20, 18, 22, 22)
    ring = tuple(range(1, 23)) + (0,)
    n, hot = 187, 37
    original = station(ring, 0)
    yield (original,) * n, 7
    cap = (1 << 63) - 1
    yield 'query', 0, n, 7
    yield 'repeat', hot, cap, 7
    for bias in (0, -1, 1):
        revised = station(branches, bias)
        yield 'replace', ((hot, original), (n - 1, revised), (hot, revised))
        yield 'query', 0, n, 7
        for state, counts in ((7, (4, 5, 10, 11, 6, 12)), (11, (4, 5, 6, 7)),
                              (14, (4, 8, 5, 9, 10)), (17, (4, 5, 6)), (21, (5,))):
            for c in counts:
                yield 'repeat', hot, c, state
        yield 'repeat', hot, cap, 7
        for state in range(23):
            for count in (0, 1, 2, 3, 4, 8, 19, 257, cap):
                yield 'repeat', hot, count, state
            yield 'query', state, n - state, state
        for turns in (15, 16, 17, 255, 256, 257, 4095, 4096, 4097,
                      0x123456789ABC, 0x123456789ABD, 0x123456789AAC):
            for phase in range(7):
                yield 'repeat', hot, 7 * turns + (4 - phase) % 7 + phase, phase
        yield 'query', 0, n, 7
    # Change the transition during a short unfinished walk.
    yield 'repeat', 1, 6, 3
    yield 'replace', ((1, original), (hot, original), (1, revised), (n - 1, original))
    yield 'repeat', 1, 7, 3
    yield 'query', 0, n, 7
    yield 'replace', ((1, original),)
    yield 'clear',
    # 179 positions with 23 transitions each exceed the edge budget.
    for i in range(179):
        yield 'repeat', i, 24, 0
    yield 'repeat', 178, cap, 1
    yield 'repeat', 0, 24, 0
    yield 'repeat', 0, cap, 1
    # Exceed the exact reply budget with overlapping ranges.
    for i in range(513):
        yield 'query', i % 97, n - i % 19, i % 23
    yield 'repeat', 0, 24, 0
    yield 'replace', ((0, revised), (hot, revised), (n - 1, revised))
    yield 'repeat', 0, 24, 0
    yield 'query', 0, n, 0
    yield 'clear',
    yield 'query', 0, n, 0


def audit(base, make, scenario):
    jobs = scenario()
    items, width = next(jobs)
    data = list(items)
    options = dict(width=width, states=len(items[0].advance))
    engines = (('reference', base(items, scan, join, EMPTY, **options)),
               ('candidate', make(base, items, scan, join, EMPTY, **options)))
    saved = []
    totals = Counter()
    for number, (op, *args) in enumerate(jobs, 1):
        totals[op] += 1
        want = expected(data, op, args)
        for name, engine in engines:
            label = (scenario.__name__, number, op, args if op != 'replace' else (), name)
            try:
                answer = getattr(engine, op)(*args)
                got = unpack(answer, op)
            except Exception as exc:
                raise AssertionError(label) from exc
            if got != want:
                raise AssertionError((label, 'expected', want, 'got', got))
            if want is not None:
                if want[1] == 0 and answer[1] is not EMPTY:
                    raise AssertionError(('wrong empty identity', label))
                saved.append((label, answer, want))
    for label, answer, want in saved:
        if unpack(answer, label[2]) != want:
            raise AssertionError(('saved answer changed', label))
    print(scenario.__name__, sum(totals.values()), dict(totals), 'saved replies', len(saved))


if __name__ == '__main__':
    _, base_path, target_path = sys.argv
    base = load('interval_reference', base_path).Interval
    make = load('interval_candidate', target_path).make
    for case in (ordinary, adversarial):
        audit(base, make, case)
    print('PASS for these traces and controller tables only')
