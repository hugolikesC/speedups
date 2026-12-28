"""Bounded audit of online indexes for immutable integer versions."""

from bisect import bisect_left
import importlib.util
from itertools import accumulate, product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, versions, requests = job
    result = []
    for key, a, b in requests:
        data = versions[key]
        if kind == 'sum':
            total = 0
            for i in range(a, b):
                total += data[i]
            result.append(total)
        elif kind == 'recent':
            found = False
            for i in range(len(data) - 1, a - 1, -1):
                if data[i] == b:
                    found = True
                    break
            result.append(found)
        elif kind == 'walk':
            vertex = a
            for _ in range(b):
                vertex = data[vertex]
            result.append(vertex)
        else:
            raise ValueError(kind)
    return tuple(result)


def verify(name, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((name, 'wrong output container or length'))
    for i, (item, want) in enumerate(zip(actual, expected)):
        if type(item) is not type(want) or item != want:
            raise AssertionError((name, 'first incorrect reply', i, 'prefix length', i + 1))


def small_jobs():
    for kind in ('sum', 'recent', 'walk'):
        yield 'no-versions', (kind, (), ())
        yield 'no-requests', (kind, ((), (0,)), ())

    # Every tuple up to length five. Interleaving forces independent state.
    alphabet = (-1, 0, 2)
    versions = tuple(v for n in range(6) for v in product(alphabet, repeat=n))
    sums = tuple((i, a, b) for a in range(6) for b in range(a, 6)
                 for i, data in enumerate(versions) if b <= len(data))
    events = tuple((i, a, code) for a in range(6) for code in (*alphabet, 3)
                   for i, data in enumerate(versions) if a <= len(data))
    yield 'all-intervals', ('sum', versions, sums)
    yield 'all-suffixes', ('recent', versions, events)

    # Every function on one through four vertices, with every start.
    graphs = tuple(g for n in range(1, 5) for g in product(range(n), repeat=n))
    walks = tuple((i, v, steps) for steps in (0, 1, 2, 3, 4, 15, 16, 17, 255, 254)
                  for v in range(4) for i, g in enumerate(graphs) if v < len(g))
    yield 'all-small-graphs', ('walk', graphs, walks)

    # Force both byte and ordinary dense tables and exercise both digits.
    graphs = tuple(tuple(range(1, n)) + (n // 3,) for n in (255, 256, 257))
    warm = tuple((key, start, 255) for start in range(35) for key in range(3))
    probes = tuple((key, start, (73 * i) % 256)
                   for i in range(256) for key, g in enumerate(graphs)
                   for start in (0, len(g) - 1))
    yield 'digit-and-size-boundaries', ('walk', graphs, warm + probes)

    data = tuple((17 * i) % 67 - 33 for i in range(1025))
    versions = (data, data[::-1])
    spans = ((0, 127), (0, 1), (1010, 1025), (1025, 1025), (0, 256),
             (3, 4), (777, 1025), (1, 1025), (0, 0), (420, 512))
    yield 'moving-intervals', ('sum', versions,
                               tuple((k, a, b) for a, b in spans for k in (0, 1)))
    starts = (1025, 770, 769, 768, 1024, 510, 511, 3, 0, 1000, 1025)
    requests = tuple((k, a, code) for a in starts for k, v in enumerate(versions)
                     for code in (v[a] if a < len(v) else 0, -100, v[-1]))
    yield 'suffix-boundaries', ('recent', versions, requests)

    huge = 1 << 4096
    numbers = ((huge, -huge, -7, huge + 3, 0, -huge),)
    requests = tuple((0, a, b) for a in range(7) for b in range(a, 7))
    yield 'large-cancellation', ('sum', numbers, requests)
    codes = tuple((0, a, b) for a in range(7) for b in (*numbers[0], huge - 1))
    yield 'large-event-codes', ('recent', numbers, codes)


class TracedTuple(tuple):
    """For separate counting passes on selected jobs after plain-tuple checks."""

    def __new__(cls, values):
        value = super().__new__(cls, values)
        value.links = 0
        value.spans = []
        return value

    def __getitem__(self, index):
        if isinstance(index, slice):
            self.spans.append(index.indices(len(self)))
        else:
            self.links += 1
        return super().__getitem__(index)


def shared_successor(job, defer=False):
    """Illustrate path sharing after the first step, with lazy extension."""
    _, versions, requests = job
    rows = {}
    answers = []
    for key, vertex, steps in requests:
        if not steps:
            answers.append(vertex)
            continue
        data = versions[key]
        first = data[vertex]
        if steps == 1 or first == vertex:
            answers.append(first)
            continue
        slot = key, first
        if defer and slot not in rows:
            rows[slot] = None
            vertex = first
            for _ in range(steps - 1):
                vertex = data[vertex]
            answers.append(vertex)
            continue
        row = rows.get(slot)
        if row is None:
            row = rows[slot] = [first]
        while len(row) < steps:
            row.append(data[row[-1]])
        answers.append(row[steps - 1])
    sizes = [len(row) for row in rows.values() if row is not None]
    return tuple(answers), len(sizes), sum(sizes)


def walk_limits(compare, direct, improved):
    n, starts = 2048, 112
    merged = (starts,) * starts + tuple(range(starts + 1, n)) + (n - 1,)
    ring = tuple(range(1, n)) + (0,)
    requests = tuple((0, i, (128 + i, 128 - i, 255)[phase])
                     for phase in range(3) for i in range(starts))
    once = tuple((0, i, 255) for i in range(starts))
    for name, data, queries in (('merged', merged, requests), ('distinct', ring, once)):
        job = 'walk', (data,), queries
        want = compare(name, job)
        counts = []
        for method in (direct, improved):
            tracked = TracedTuple(data)
            result = method(('walk', (tracked,), queries))
            verify(name, result, want)
            assert not tracked.spans
            counts.append(tracked.links)
        storage = []
        for defer in (False, True):
            tracked = TracedTuple(data)
            result, rows, slots = shared_successor(('walk', (tracked,), queries), defer)
            verify(name, result, want)
            assert not tracked.spans
            counts.append(tracked.links)
            storage.append((rows, slots))
        if name == 'merged':
            assert counts == [57232, 49112, 590, 717]
            assert storage == [(1, 255), (1, 255)]
        else:
            assert counts == [28560] * 4
            assert storage == [(112, 28560), (0, 0)]
        print(name, 'links direct/improved/shared/deferred', counts,
              'shared and deferred (rows, destinations)', storage)


def split_prefix(data, left, right):
    """One local region with a separate sorted list of large entries."""
    prefix = [0]
    offsets = []
    for i in range(left, right):
        value = data[i]
        if value.bit_length() > 63:
            offsets.append(i)
            value = 0
        prefix.append(prefix[-1] + value)

    def query(a, b):
        assert left <= a <= b <= right
        total = prefix[b - left] - prefix[a - left]
        for j in range(bisect_left(offsets, a), bisect_left(offsets, b)):
            total += data[offsets[j]]
        return total

    return query, sum(value.bit_length() for value in prefix), len(offsets)


def prefix_limit(compare, improved):
    width, bits = 256, 32768
    left, right = width // 2, 5 * width // 2
    data = (1,) * left + (1 << (bits - 1),) + (1,) * (4 * width - left - 1)
    requests = tuple((0, width + i, 2 * width - i) for i in range(16))
    job = 'sum', (data,), requests
    want = compare('unrequested-large-value', job)
    tracked = TracedTuple(data)
    verify('traced-prefix', improved(('sum', (tracked,), requests)), want)
    assert tracked.spans == [(width, 2 * width, 1), (left, right, 1)]
    ordinary = list(accumulate(data[left:right], initial=0))
    significant = sum(value.bit_length() for value in ordinary)
    assert significant == (right - left) * bits
    query, small_bits, outliers = split_prefix(data, left, right)
    assert small_bits == 4097 and outliers == 1
    more = ((0, left, left), (0, left, left + 1), (0, left + 1, right),
            (0, left, right), (0, right, right))
    extended = requests + more
    want = compare('outlier-in-and-out', ('sum', (data,), extended))
    verify('split-prefix', tuple(query(a, b) for _, a, b in extended), want)
    print('local prefix significant bits', significant, 'split prefix bits',
          small_bits, 'outlier offsets', outliers)


def main():
    if len(sys.argv) != 3:
        raise SystemExit('audit.py requires trial.py and improved.py')
    direct = load('original', sys.argv[1]).direct
    improved = load('proposal', sys.argv[2]).improved
    retained = []

    def compare(name, job):
        want = reference(job)
        if job[0] == 'walk':
            for defer in (False, True):
                verify((name, 'shared', defer), shared_successor(job, defer)[0], want)
        if job[0] == 'sum' and name.startswith('large-cancellation'):
            data = job[1][0]
            query, _, _ = split_prefix(data, 0, len(data))
            verify((name, 'split'), tuple(query(a, b) for _, a, b in job[2]), want)
        for method in (direct, improved):
            result = method(job)
            label = name, job[0], method.__name__
            verify(label, result, want)
            retained.append((label, result, want))
        return want

    for name, job in small_jobs():
        compare(name, job)
        if job[2]:
            kind, versions, requests = job
            compare(name + '-reverse', (kind, versions, requests[::-1]))
    walk_limits(compare, direct, improved)
    prefix_limit(compare, improved)
    for label, result, want in reversed(retained):
        verify(label, result, want)
    print('passed', len(retained) // 2, 'jobs', sum(len(r) for _, r, _ in retained) // 2,
          'replies per method, retained outputs rechecked')


if __name__ == '__main__':
    main()
