"""Differential audit for an editable label-printing queue."""

import importlib.util
import sys
from random import Random


EMPTY = (0, 0, 0, 0, None, None)
MAX_COUNT = (1 << 63) - 1
CHANGE = 7


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def forbidden(self, *args):
        raise AssertionError('unexpected operation on an opaque value')

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __repr__ = __bool__ = __iter__ = __getitem__ = __reduce__ = forbidden
    __setattr__ = __delattr__ = forbidden


def callbacks(capacity):
    def scan(piece, offset, state):
        if type(piece) is not tuple or not piece:
            raise AssertionError('invalid scanner slice')
        first = offset, state
        elapsed = waste = completion = 0
        for i, job in enumerate(piece, offset):
            last = i, state
            units, spacing = job.value
            skip = (-state) % spacing
            rolls, state = divmod(state + skip + units, capacity)
            waste += skip
            # A serial conveyor delivers the batch to bin i + 1.
            elapsed += skip + units + CHANGE * rolls + i + 1
            completion += elapsed
        return state, Opaque((len(piece), elapsed, waste, completion, first, last))

    def join(left, right):
        n, t, w, cost, first, last = left.value
        m, u, z, other, head, tail = right.value
        return Opaque((n + m, t + u, w + z, cost + other + m * t,
                       first if n else head, tail if m else last))

    return scan, join


def simulate(jobs, indices, capacity, initial):
    """An absolute feed cursor gives all completion times without joining."""
    cursor = initial
    printed = travel = elapsed = total = 0
    first = last = None
    for i in indices:
        last = i, cursor % capacity
        if first is None:
            first = last
        units, spacing = jobs[i]
        cursor = ((cursor + spacing - 1) // spacing) * spacing + units
        printed += units
        travel += i + 1
        elapsed = cursor - initial + CHANGE * (cursor // capacity) + travel
        total += elapsed
    return cursor % capacity, (len(indices), elapsed, cursor - initial - printed,
                               total, first, last)


def repeat_oracle(job, index, count, capacity, initial):
    """Sum the arithmetic progression of feed positions by residue classes."""
    if not count:
        return initial, EMPTY
    units, spacing = job
    first = ((initial + spacing - 1) // spacing) * spacing + units
    stride = ((units + spacing - 1) // spacing) * spacing
    final = first + (count - 1) * stride
    # Advancing capacity jobs adds exactly stride to the roll count.
    changes = 0
    for j in range(min(count, capacity)):
        n = 1 + (count - j - 1) // capacity
        changes += n * ((first + j * stride) // capacity) + stride * n * (n - 1) // 2
    total = count * (first - initial) + stride * count * (count - 1) // 2
    total += CHANGE * changes + (index + 1) * count * (count + 1) // 2
    elapsed = final - initial + CHANGE * (final // capacity) + (index + 1) * count
    waste = final - initial - count * units
    prior = initial if count == 1 else (final - stride) % capacity
    return final % capacity, (count, elapsed, waste, total, (index, initial), (index, prior))


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(b) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


class Audit:
    def __init__(self, base, candidate, jobs, capacity, width):
        self.capacity = capacity
        self.jobs = list(jobs)
        self.identity = Opaque(EMPTY)
        args = (tuple(map(Opaque, jobs)), *callbacks(capacity), self.identity)
        self.engines = (base(*args, width=width, states=capacity),
                        candidate.make(base, *args, width=width, states=capacity))
        self.saved = []
        self.counts = dict.fromkeys(('query', 'repeat', 'replace', 'clear'), 0)

    def verify(self, actual, expected, where):
        if expected is None:
            if actual is not None:
                raise AssertionError((where, 'mutator must return None'))
            return
        if type(actual) is not tuple or len(actual) != 2 or type(actual[1]) is not Opaque:
            raise AssertionError((where, 'incorrect reply type'))
        plain = actual[0], actual[1].value
        if not exact(plain, expected):
            raise AssertionError((where, 'expected', expected, 'received', plain))
        if not expected[1][0] and actual[1] is not self.identity:
            raise AssertionError((where, 'empty operation lost supplied identity'))

    def call(self, name, *args):
        self.counts[name] += 1
        if name == 'query':
            lo, hi, state = args
            expected = simulate(self.jobs, range(lo, hi), self.capacity, state)
        elif name == 'repeat':
            i, count, state = args
            expected = repeat_oracle(self.jobs[i], i, count, self.capacity, state)
            if count <= 128:
                literal = simulate(self.jobs, (i,) * count, self.capacity, state)
                if not exact(expected, literal):
                    raise AssertionError(('oracle disagreement', args))
        else:
            expected = None
            if name == 'replace':
                for i, job in args[0]:
                    self.jobs[i] = job
                args = (tuple((i, Opaque(job)) for i, job in args[0]),)
        for which, engine in zip(('base', 'candidate'), self.engines):
            where = which, name, self.counts[name]
            answer = getattr(engine, name)(*args)
            self.verify(answer, expected, where)
            if expected is not None:
                self.saved.append((answer, expected, where))

    def finish(self):
        self.engines = ()
        for answer, expected, where in self.saved:
            self.verify(answer, expected, ('retained', where))
        return self.counts


def ordinary(base, candidate):
    rng = Random(1)

    def job():
        return rng.randrange(1, 18), rng.choice((1, 2, 3, 4, 6))

    audit = Audit(base, candidate, tuple(job() for _ in range(67)), 36, 6)
    call = audit.call
    call('query', 0, 67, 0)
    for batch in range(24):
        start = rng.randrange(62)
        call('replace', tuple((start + rng.randrange(5), job())
                              for _ in range(rng.randrange(4))))
        call('query', 0, 67, 0)
        call('query', start, rng.randrange(start, 68), rng.randrange(36))
        call('repeat', start, rng.randrange(100), rng.randrange(36))
        if batch % 8 == 7:
            call('clear')
    return audit.finish()


def shifting_edits(base, candidate):
    audit = Audit(base, candidate, ((1, 1),) * 69, 48, 4)
    call = audit.call
    call('query', 1, 69, 7)
    # Span the block boundary at 32. Alternate phase changes with an extra
    # whole roll that changes the contribution but keeps the suffix state.
    call('replace', ((31, (2, 1)),))
    call('query', 1, 69, 7)
    for i in (32, 30, 33, 31, 32, 34, 35, 34, 35, 0, 68):
        for units in (3, 51):
            call('replace', ((i, (9, 3)), (i, (units, 1))))
            call('query', 1, 69, 7)
    call('replace', ((31, (8, 4)),))
    call('query', 0, 0, 19)
    call('replace', ((68, (1, 2)),))
    call('query', 1, 69, 7)

    # A transient joins a 12-state cycle. Seed other paths before discovery.
    call('replace', ((32, (3, 2)),))
    for state in (0, 3, 7, 11):
        call('repeat', 32, 3, state)
    call('repeat', 32, MAX_COUNT, 0)
    for phase in range(12):
        state = 3 + 4 * phase
        distance = (-phase) % 12
        for count in (0, max(0, distance - 1), distance, distance + 1,
                      distance + 12, MAX_COUNT - phase, 3):
            call('repeat', 32, count, state)
    for _ in range(3):
        for state in (7, 11, 15, 19, 23):
            call('repeat', 32, 5, state)
    call('replace', ((32, (1, 1)), (32, (5, 4))))
    call('repeat', 32, MAX_COUNT, 0)
    call('query', 1, 69, 7)
    call('clear')
    call('repeat', 32, MAX_COUNT, 0)
    call('query', 1, 69, 7)
    return audit.finish()


def cache_pressure(base, candidate):
    # Interleave a one-state machine with an independent many-state machine.
    fixed = Audit(base, candidate, ((2, 1),) * 95, 1, 3)
    many = Audit(base, candidate, ((1, 1),) * 257, 48, 1)
    for i in range(144):
        fixed.call('query', i % 13, 95 - i // 13, 0)
        if i < 48:
            many.call('query', 120, 128, i)
    # Invalidate after endpoint expansion and after tile state eviction.
    fixed.call('replace', ((47, (4, 1)), (48, (1, 1)), (94, (3, 1))))
    many.call('replace', ((256, (7, 1)),))
    many.call('query', 120, 128, 0)
    many.call('query', 120, 128, 1)
    many.call('replace', ((125, (7, 2)),))
    for i in range(48):
        fixed.call('query', i % 13, 95 - i // 13, 0)
        many.call('query', 120, 128, i)
    many.call('replace', tuple((i, (4, 2)) for i in range(0, 257, 2)))
    many.call('query', 0, 257, 3)
    fixed.call('repeat', 94, MAX_COUNT, 0)
    fixed.call('clear')
    fixed.call('query', 0, 95, 0)
    empty = Audit(base, candidate, (), 12, 3)
    empty.call('query', 0, 0, 11)
    empty.call('replace', ())
    empty.call('clear')
    return fixed.finish(), many.finish(), empty.finish()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(reference, target):
    base = load('reference_interval', reference).Interval
    candidate = load('candidate_interval', target)
    normal = ordinary(base, candidate)
    risks = (shifting_edits(base, candidate), *cache_pressure(base, candidate))
    adverse = {k: sum(row[k] for row in risks) for k in normal}
    print('Ordinary', normal)
    print('Adversarial', adverse)
    print('PASS', sum(normal.values()) + sum(adverse.values()), 'operations per engine')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
