"""Differential tests and a prefix-sharing experiment on reviewed modules."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import cycle, islice, product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def row_for(tag, source, n):
    out = []
    if tag == 'columns':
        column = 0
        for pos in range(n):
            column = 8 * (column // 8 + 1) if source[pos] == 9 else column + 1
            out.append(column)
    elif tag == 'inventory':
        stock, cap, changes = source
        for change in islice(cycle(changes), n):
            stock = min(cap, max(0, stock + change))
            out.append(stock)
    else:
        start, finish, width = source
        for x in range(n):
            whole, remainder = divmod((width-x)*start + x*finish, width)
            out.append(whole + int(2*remainder >= width))
    return tuple(out)


def reference(payload):
    tag, sources, requests = payload
    return tuple(row_for(tag, sources[i], n) for i, n in requests)


def shared_gather(payload):
    """Demonstrate an alternative gather using only one longest row per ID."""
    tag, sources, requests = payload
    groups = {}
    for pos, (i, n) in enumerate(requests):
        groups.setdefault(i, []).append((n, pos))
    rows = [(row_for(tag, sources[i], max(uses)[0]), uses)
            for i, uses in groups.items()]
    rows.sort(key=lambda pair: pair[0])

    # Rows sharing any given prefix are consecutive. Keep all lengths
    # in the common part, even ones the previous row did not request.
    slots = [()]
    previous = ()
    answers = [None] * len(requests)
    for row, uses in rows:
        common = 0
        for a, b in zip(previous, row):
            if a != b:
                break
            common += 1
        slots[common+1:] = [None] * (len(row) - common)
        for n, pos in uses:
            if slots[n] is None:
                slots[n] = row[:n]
            answers[pos] = slots[n]
        previous = row
    return tuple(answers)


def verify(actual, expected, name, method, requests):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((name, method, 'outer tuple', type(actual), len(expected)))
    for pos, (got, want) in enumerate(zip(actual, expected)):
        if (type(got) is not tuple or got != want
                or any(type(value) is not int for value in got)):
            raise AssertionError((name, method, pos, requests[pos], got, want))


def edge_cases():
    for tag, source in (('columns', b''), ('line', (-1, 0, 1)),
                        ('inventory', (0, 0, (0,)*7))):
        yield 'empty', (tag, (), ())
        yield 'zero', (tag, (source,), ((0, 0),) * 3)

    # All two-character layouts on seven cells, including typed spaces.
    labels = tuple(bytes(s) for s in product((9, 32), repeat=7))
    jobs = tuple((i, n) for n in (7, 0, 1, 6, 2, 5, 3, 4, 7)
                 for i in reversed(range(len(labels))))
    yield 'tabs', ('columns', labels, jobs)

    # Probe both the 24-cell cutoff and both sides of the tab-density test.
    labels = tuple(bytes(s) + b' ' * (size-7)
                   for size in (23, 24, 25) for s in product((65, 9), repeat=7))
    jobs = tuple((i, n) for i, s in enumerate(labels) for n in (8, len(s), 0, 7))
    yield 'expansion', ('columns', labels, jobs)

    # Exact half ties in both directions and all prefix lengths.
    lines = tuple(product(range(-2, 3), range(-2, 3), range(1, 9)))
    jobs = tuple((i, n) for i, (_, _, w) in enumerate(lines)
                 for n in range(w+1, -1, -1))
    yield 'small lines', ('line', lines, jobs)

    # Scaling both rise and span by three preserves each integer sample.
    # Include descending short lines beside a much longer common ramp.
    endpoints = ((-128, 127), (127, -128), (0, 255), (255, 0), (-1, 128))
    lines, jobs = [], []
    for w in (1, 2, 255, 256, 257):
        for a, b in endpoints:
            for factor in (1, 3):
                i = len(lines)
                lines.append((a, a + factor*(b-a), factor*w))
                jobs.extend((i, n) for n in (w+1, 0, w, w//2, 1, w+1))
    huge = 1 << 140
    jobs.extend(((len(lines), 5), (len(lines), 1)))
    lines.append((huge, -huge, huge + 7))
    yield 'scaled lines', ('line', tuple(lines), tuple(jobs))

    # Positive, negative and zero drift. Cross week and bulk cutoffs,
    # including partial weeks after the last unclipped week.
    plans = [(0, 0, (1, -1, 0, 0, 0, 0, 0)),
             (huge, 2*huge, (huge, -huge, 0, 0, 0, 0, -1))]
    for a, b, c in product((-2, 0, 2), repeat=3):
        for gain in (-1, 0, 1):
            plans.append((8, 16, (a, b, c, -a, -b, -c, gain)))
    jobs = tuple((i, n) for n in (104, 105, 106, 7, 6, 141, 0, 105)
                 for i in reversed(range(len(plans))))
    yield 'drift', ('inventory', tuple(plans), jobs)

    # Numeric aliases with different maxima and many inactive IDs.
    same = (4, 20, (-1, 3, -1, 2, -1, -1, 0))
    for count in (12, 13):
        yield 'index density', ('inventory', (same,)*count,
                                ((count-1, 17), (1, 3000), (0, 3)))

    # On either side of each gather threshold, mix empty and repeated slices.
    for peak, count in ((64, 64), (64, 65), (191, 24), (192, 24)):
        jobs = ((0, peak),) + tuple((0, (i % 4)*9) for i in range(count-1))
        yield 'gather boundary', ('columns', (b'\t' * peak,), jobs)

    # A repeated short prefix must survive an intervening non-requester.
    yield 'missing middle', ('columns', (b'xxAAA', b'xxA\tA', b'xx\tAA'),
                             ((0, 2), (1, 5), (0, 5), (2, 2), (2, 5), (0, 2)))


def pressure(s):
    common = range(3*s, 3*s//2, -1)
    requests = tuple((i, n) for n in (5*s, *common) for i in reversed(range(s)))
    # Distinct maxima, but every shorter requested answer agrees across IDs.
    labels = tuple(b'a'*(3*s + 2*i) + b'\t' + b'Z'*(2*s - 2*i - 1)
                   for i in range(s))
    lines = tuple((0, 1, 2*(3*s+i)) for i in range(s))
    plans = tuple((0, 3*s+i, (1,)*7) for i in range(s))
    yield 'late tabs', ('columns', labels, requests)
    yield 'late rounding', ('line', lines, requests)
    yield 'late clipping', ('inventory', plans, requests)
    # Each positive length here has a different first value for every ID.
    disjoint = tuple((i+1, s+1, (0,)*7) for i in range(s))
    yield 'no sharing', ('inventory', disjoint, requests)


def positions(rows):
    # All tuples remain alive. Count their item slots once per object.
    return sum({id(row): len(row) for row in rows}.values())


def run(original, target):
    saved = []
    total = 0
    for name, payload in (*edge_cases(), *pressure(32)):
        requests = payload[2]
        expected = reference(payload)
        direct = original.direct(payload)
        submitted = target.improved(payload)
        grouped = shared_gather(payload)
        for method, actual in (('direct', direct), ('improved', submitted),
                               ('shared gather', grouped)):
            verify(actual, expected, name, method, requests)
            saved.append((actual, expected, name, method, requests))
        if name == 'scaled lines':
            for i in range(0, len(expected)-2, 12):
                if expected[i:i+6] != expected[i+6:i+12]:
                    raise AssertionError(('scaling', i))
        minimum = sum(map(len, set(expected)))
        if positions(grouped) != minimum:
            raise AssertionError((name, 'redundant gather slots'))
        if name in ('late tabs', 'late rounding', 'late clipping', 'no sharing'):
            print(name, len(requests), 'queries, retained inner slots',
                  'direct', positions(direct), 'improved', positions(submitted),
                  'shared gather', positions(grouped), 'distinct minimum', minimum)
        total += len(requests)
    for record in saved:
        verify(*record)
    print('PASS', len(saved)//3, 'batches', total, 'requests per method',
          len(saved), 'saved batches rechecked')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('expected trial.py and improved.py arguments')
    run(load('original', sys.argv[1]), load('submission', sys.argv[2]))
