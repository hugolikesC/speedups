"""First profitable neighbor swap after a route edit."""

from itertools import product


def distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def improves(route, i):
    a, b, c, d = route[i], route[i + 1], route[i + 2], route[i + 3]
    return distance(a, b) + distance(c, d) > distance(a, c) + distance(b, d)


class Search:
    def __init__(self, data, width):
        self.data = data
        self.width = width
        self.calls = self.tests = self.reads = self.writes = 0

    def __call__(self, test, start=0, end=None):
        self.calls += 1
        stop = len(self.data) if end is None else min(end, len(self.data))
        for i in range(start, stop - self.width + 1):
            self.tests += 1
            if test(self.data, i):
                return i
        return -1

    def counts(self):
        return self.calls, self.tests, self.reads, self.writes


def direct(data, find, key, width):
    def edit(lo, hi, block):
        data[lo:hi] = block
        return find(key)
    return find(key), edit


def indexed(data, find, key, width, size=32):
    """Independent competitor. Cache the first hit per group of starts."""
    heads = []

    def refresh(first, stop):
        count = max(0, len(data) - width + 1)
        groups = (count + size - 1) // size
        if len(heads) > groups:
            find.writes += len(heads) - groups
            del heads[groups:]
        last = groups if stop is None else (min(stop, count) + size - 1) // size
        for j in range(first // size, last):
            start = j * size
            hit = find(key, start, start + size + width - 1)
            find.writes += 1
            if j == len(heads):
                heads.append(hit)
            else:
                heads[j] = hit
        for hit in heads:
            find.reads += 1
            if hit >= 0:
                return hit
        return -1

    def edit(lo, hi, block):
        data[lo:hi] = block
        stop = hi if len(block) == hi - lo else None
        return refresh(max(0, lo - width + 1), stop)

    return refresh(0, None), edit


def shift(hit, delta):
    return -1 if hit < 0 else hit + delta


def carry(pair, first, hi, delta):
    """Transport one known suffix answer through a splice, or forget it."""
    start, hit = pair
    if 0 <= hit < first:
        return pair
    if 0 <= hit < hi:
        return None
    return max(start, hi) + delta, shift(hit, delta)


def witness(data, find, key, width, *, spare=True):
    """With spare=False, independently reproduce the one-hit search bounds."""
    p = find(key)
    find.writes += 1
    tail = None
    halo = width - 1

    def edit(lo, hi, block):
        nonlocal p, tail
        data[lo:hi] = block
        a, b = max(0, lo - halo), lo + len(block)
        delta = b - hi
        find.reads += 1
        saved = None
        if tail is not None:
            find.reads += 1
            saved = carry(tail, a, hi, delta)

        if not 0 <= p < a:
            if 0 <= p < hi:
                # The old first hit was damaged. Try the displaced suffix.
                cert, saved = saved, None
            else:
                cert = (b, shift(p, delta))
            if cert is None:
                answer = find(key, a)
            else:
                start, hit = cert
                q = find(key, a, start + halo) if a < start else -1
                if q < 0:
                    answer = hit
                else:
                    answer = q
                    if spare:
                        saved = cert
            if p >= 0 or answer >= 0:
                p = answer
                find.writes += 1
        if tail != saved:
            tail = saved
            find.writes += 1
        return p

    return p, edit


def one(*args):
    return witness(*args, spare=False)


def programs():
    points = [(10 * i, i % 3) for i in range(1027)]
    points[-3], points[-2] = points[-2], points[-3]
    base = tuple(points)

    def flip(j):
        return (j, j + 2, (base[j + 1], base[j])), (j, j + 2, base[j:j + 2])

    on, off = flip(1)
    mid_on, mid_off = flip(7)
    yield 'interior', base, tuple((i, i + 1, ((10 * i, 4),)) for i in range(200, 264))
    yield 'toggle', base, (on, off) * 32
    yield 'insert', base, ((2, 2, ((5, 0),)), (2, 3, ())) * 32
    yield 'nested', base, (mid_on, on, off, mid_off) * 16
    early = base[:1] + on[2] + base[3:]
    yield 'front', early, ((0, 1, ((0, 1),)), (0, 1, ((0, 0),))) * 32


def replay(build, base, edits, test=improves, width=4):
    data = list(base)
    search = Search(data, width)
    initial, edit = build(data, search, test, width)
    setup = search.counts()
    answers = [initial]
    visits = []
    expected = base
    for lo, hi, block in edits:
        before = search.calls, search.tests
        answers.append(edit(lo, hi, block))
        visits.append((search.calls - before[0], search.tests - before[1]))
        expected = expected[:lo] + block + expected[hi:]
        assert tuple(data) == expected
    changes = tuple(x - y for x, y in zip(search.counts(), setup))
    del edit, search, data
    assert all(type(answer) is int for answer in answers)
    return tuple(answers), setup, changes, visits


def compare(base, edits, test, width, reference):
    plain = replay(direct, base, edits, test, width)
    single = replay(one, base, edits, test, width)
    extra = replay(witness, base, edits, test, width)
    groups = replay(indexed, base, edits, test, width)
    assert plain[0] == single[0] == extra[0] == groups[0]
    for (calls, tests), (a, b) in zip(extra[3], single[3]):
        assert calls <= a and tests <= b
    if reference is not None:
        original = replay(reference, base, edits, test, width)
        assert original[0] == single[0]
        assert original[1][:2] == single[1][:2] and original[3] == single[3]
    return plain, single, extra, groups


def verify(reference=None):
    """Optionally cross-check the supplied one-hit implementation itself."""
    print('case method setup/edits = (searches, starts, cache reads, cache writes)')
    for name, base, edits in programs():
        runs = compare(base, edits, improves, 4, reference)
        for build, actual in zip((direct, one, witness, indexed), runs):
            print(name, build.__name__, *actual[1:3])


def small(reference=None):
    # Overlapping hits, empty sequences, seam crossings and absence.
    total = 0
    for width in (1, 2, 3):
        def match(data, i):
            return all(data[j] for j in range(i, i + width))

        for base in product((0, 1), repeat=5):
            for i in range(6):
                for j in range(i, 6):
                    for block in ((), (0,), (1,), (1, 1)):
                        segment = base[i:j]
                        undo = (i, i + len(block), segment)
                        edits = ((i, j, block), (0, 0, (1,) * width),
                                 (0, width, ()), undo, (0, 5, ()), (0, 0, base))
                        compare(base, edits, match, width, reference)
                        total += 1
    print('verified short histories', total)

    # Edit the cached suffix while an earlier hit hides it. Move the group
    # boundary over a match, then damage the hidden match before promotion.
    base = (0,) * 62 + (1,) * 4
    edits = ((0, 0, (1, 1, 1)), (32, 33, (1, 1, 1)), (0, 3, ()),
             (0, 0, (1, 1, 1)), (33, 34, (0,)), (0, 3, ()),
             (0, 1, (1, 1, 1)), (40, 50, ()), (0, 3, ()))
    compare(base, edits, lambda data, i: all(data[i:i + 3]), 3, reference)


if __name__ == '__main__':
    verify()
    small()
