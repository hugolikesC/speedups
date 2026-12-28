"""Differential audit of interval processing for batches of print jobs."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys


class _Opaque:
    __slots__ = ('raw',)
    __hash__ = None

    def __init__(self, raw):
        object.__setattr__(self, 'raw', raw)

    def _reject(self, *args):
        raise AssertionError('opaque value used outside its contract')

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = _reject
    __setattr__ = __delattr__ = __bool__ = __repr__ = _reject


def _scan(piece, offset, state):
    if type(piece) is not tuple or not piece or type(offset) is not int:
        raise AssertionError('invalid piece or offset')
    elapsed = waiting = 0
    for pos, item in enumerate(piece, offset):
        duration, advance = item.raw
        elapsed += duration + pos + 2 * state
        waiting += elapsed
        state = advance[state]
    return state, _Opaque((len(piece), elapsed, waiting))


def _join(left, right):
    n, t, w = left.raw
    m, u, v = right.raw
    return _Opaque((n+m, t+u, w+v+m*t))


def _expected(items, op):
    # A job at ordinal j contributes its duration to all n-j finish times
    # counting itself. The oracle never calls the scanner or the reducer.
    kind, a, b, s = op
    n = b-a if kind == 'query' else b
    elapsed = waiting = 0
    limit = min(n, 13) if kind == 'repeat' else n
    for j in range(limit):
        i = a+j if kind == 'query' else a
        duration, transitions = items[i].raw
        delta = duration + 2*s + i
        elapsed += delta
        waiting += (n-j)*delta
        s = transitions[s]
    if n > limit:
        # In these test profiles every state after 13 steps lies on a loop
        # of length 1, 2 or 5. Sum each residue class independently.
        wheel = [s]
        for _ in range(10):
            wheel.append(transitions[wheel[-1]])
        if wheel[10] != s:
            raise AssertionError('invalid test profile')
        left = n-limit
        for j in range(10):
            copies = (left + 9 - j) // 10
            delta = duration + 2*wheel[j] + a
            elapsed += copies * delta
            waiting += delta * copies * (left-j-5*(copies-1))
        s = wheel[left % 10]
    return s, (n, elapsed, waiting)


def _verify(answer, expected, context):
    if expected is None:
        if answer is not None:
            raise AssertionError((context, 'mutator returned a value'))
        return
    if (type(answer) is not tuple or len(answer) != 2 or
            type(answer[0]) is not int or type(answer[1]) is not _Opaque):
        raise AssertionError((context, 'wrong reply shape or type'))
    value = answer[1].raw
    if type(value) is not tuple or any(type(x) is not int for x in value):
        raise AssertionError((context, 'wrong inner types'))
    observed = answer[0], value
    if observed != expected:
        raise AssertionError((context, 'expected', expected, 'received', observed))


def _ordinary():
    rng = Random(1)
    profiles = tuple(tuple((s+d) % 5 for s in range(5)) for d in (1, 2, 4))

    def job():
        return _Opaque((1 + rng.randrange(25), rng.choice(profiles)))

    items = tuple(job() for _ in range(59))
    ops = []
    for i in range(96):
        if i and i % 31 == 0:
            ops.append(('clear',))
        elif i % 7 == 3:
            pos = rng.randrange(59)
            ops.append(('replace', ((pos, job()), (pos, job()), (58, job()))))
        elif i % 4 == 0:
            ops.append(('repeat', rng.randrange(8), rng.randrange(50), i % 5))
        else:
            lo, hi = sorted((rng.randrange(60), rng.randrange(60)))
            ops.append(('query', lo, hi, i % 5))
    return 'collator', items, 6, 5, ops


def _anchor():
    # 0 enters 1,2,3,4,5 at 1. Later 12 enters at 3 via 8,7,6.
    # The other component cycles through 9 and 10. State 11 is fixed.
    profile = (1, 2, 3, 4, 5, 1, 3, 6, 7, 10, 9, 11, 8)
    old = _Opaque((2, profile))
    new = _Opaque((9, tuple(reversed(range(13)))))
    items = (old,) * 43
    ops = [('query', 2, 43, 12), ('query', 0, 43, 1)]
    maximum = (1 << 63) - 1
    for start in (0, 2, 6, 12, 8, 3, 1, 4, 5, 7, 9, 10, 11):
        for n in (1, 12, 13, 14, 0, 2, 3, 4, 5, 6, 7, 8, maximum, maximum-1):
            ops.append(('repeat', 17, n, start))
    # Different lap counts cross the per-cycle totals cache limit.
    for k in range(3, 43):
        ops.append(('repeat', 17, k*5+3, 1))
    ops += [('repeat', 18, maximum, 12), ('replace', ((17, old), (17, new))),
            ('repeat', 17, maximum, 12), ('repeat', 18, maximum, 12),
            ('query', 0, 43, 1), ('replace', ((17, old),)), ('clear',),
            ('repeat', 17, maximum, 12), ('query', 2, 43, 12)]
    return 'rotated laps', items, 4, 13, ops


def _clipped():
    # Nine blocks occupy a 16-leaf tree. Only one item occupies its right half.
    items = tuple(_Opaque((i+1, (0,))) for i in range(57))
    spans = [(1, 57), (0, 57), (42, 57), (0, 56), (13, 56), (7, 7)]
    ops = []
    for i in (56, 55, 0, 7, 56, 14):
        batch = tuple(('query', lo, hi, 0) for lo, hi in spans)
        run = ('repeat', i, 1001, 0)
        ops.extend(batch)
        ops.extend((run, ('replace', ((i, items[i]), (i, _Opaque((100+i, (0,)))))), run))
        ops.extend(reversed(batch))
    ops.extend((('replace', ()), ('clear',), ('query', 0, 57, 0)))
    return 'clipped edits', items, 7, 1, ops


def _evictions():
    # Identical objects at different offsets must retain distinct service times.
    shared = _Opaque((11, (0,)))
    ops = []
    for i in range(257):
        ops.extend((('repeat', i, 2, 0), ('query', i, i+4, 0)))
    ops.extend((('repeat', 0, 2, 0), ('query', 0, 4, 0),
                ('replace', ((0, _Opaque((20, (0,)))),)),
                ('query', 0, 4, 0), ('repeat', 0, 2, 0)))
    return 'evictions', (shared,) * 260, 2, 1, ops


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _audit(base, make, case):
    name, initial, width, states, ops = case
    items = list(initial)
    args = initial, _scan, _join, _Opaque((0, 0, 0))
    kwargs = dict(width=width, states=states)
    engines = (base(*args, **kwargs), make(base, *args, **kwargs))
    saved = []
    counts = dict(query=0, repeat=0, replace=0, clear=0)
    for step, op in enumerate(ops):
        method = op[0]
        counts[method] += 1
        expected = None
        if method == 'replace':
            for index, item in op[1]:
                items[index] = item
        elif method != 'clear':
            expected = _expected(items, op)
        for role, engine in zip(('base', 'candidate'), engines):
            context = name, role, step, method
            result = getattr(engine, method)(*op[1:])
            _verify(result, expected, context)
            if expected is not None:
                saved.append((result, expected, context))
    del engine, engines
    for reply, expected, context in saved:
        _verify(reply, expected, context)
    print(name, len(ops), counts, 'saved replies', len(saved))


def main(original, target):
    base = _load('reference_interval', original).Interval
    make = _load('tested_candidate', target).make
    for case in (_ordinary(), _anchor(), _clipped(), _evictions()):
        _audit(base, make, case)
    print('ok')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
