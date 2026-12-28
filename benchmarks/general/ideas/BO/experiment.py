"""Maintain the first match of a fixed-width local test across splices."""

from sys import maxsize


def _plain(data, find, key):
    def replace(lo, hi, block):
        data[lo:hi] = block
        return find(key)

    return replace


def direct(data, find, key, width):
    """Return the initial answer and a splice function that always rescans."""
    return find(key), _plain(data, find, key)


def watch(data, find, key, width, *, cutoff=-1):
    """Like direct, reusing a first hit or absence. See idea.md for the contract."""
    p = find(key)
    halo = width - 1
    if cutoff >= 0 and (p + 1 if p >= 0 else len(data) - halo) <= cutoff:
        return p, _plain(data, find, key)

    def replace(lo, hi, block):
        nonlocal p
        data[lo:hi] = block
        if p >= 0 and p + width <= lo:
            return p

        start = lo - halo
        if start < 0:
            start = 0
        if 0 <= p < hi:
            # Old winner touched. The suffix after it was never certified.
            p = find(key, start)
        else:
            # Old absence or a surviving winner in the translated suffix.
            end = lo + len(block)
            q = find(key, start, end + halo) if start < end else -1
            if q >= 0:
                p = q
            elif p >= 0:
                p += end - hi
        return p

    return p, replace


# Three adapters. The byte search goes directly to the built-in method.
def marker(data):
    return data.find


def vacancy(data):
    index = data.index

    def find(key, start=0, end=maxsize):
        try:
            return index(key, start, end)
        except ValueError:
            return -1

    return find


def jump(data):
    def find(limit, start=0, end=maxsize):
        for i in range(start, min(end, len(data)) - 1):
            if abs(data[i + 1] - data[i]) >= limit:
                return i
        return -1

    return find


class Meter:
    """Demonstration only. Count search calls, misses and logical start spans."""

    def __init__(self, data, find, width):
        self.data, self.find, self.width = data, find, width
        self.calls = self.misses = self.span = 0

    def __call__(self, key, *bounds):
        p = self.find(key, *bounds)
        self.calls += 1
        start = bounds[0] if bounds else 0
        if p >= 0:
            self.span += p - start + 1
        else:
            self.misses += 1
            end = len(self.data)
            if len(bounds) == 2:
                end = min(end, bounds[1])
            self.span += max(0, end - start - self.width + 1)
        return p

    def counts(self):
        return self.calls, self.misses, self.span


def cases():
    edits = [(0, 0, b'+'), (0, 1, b''), (4300, 4301, b'a'), (1000, 1001, b'!'),
             (0, 0, b'-'), (0, 1, b''), (4300, 4301, b'.'), (1000, 1001, b'.')]
    yield 'editor', bytearray(b'.' * 4096 + b'END\n' + b'.' * 252), marker, b'END\n', 4, edits * 16

    edits = [(4080, 4081, (0,)), (16, 17, (2,)), (4090, 4091, (2,)), (4080, 4081, (1,)),
             (4080, 4081, (0,)), (16, 17, (1,)), (4090, 4091, (1,)), (4080, 4081, (1,))]
    yield 'slots', [1] * 4095 + [0], vacancy, 0, 1, edits * 16

    edits = [(1024, 1025, (30,)), (1025, 1026, (30,)), (1024, 1026, (0, 0)),
             (3000, 3001, (1,)), (3000, 3001, (0,))]
    yield 'sensor', [0] * 4095 + [100], jump, 20, 2, edits * 24

    edits = [(0, 1, b'.'), (0, 1, b'!')]
    yield 'churn', bytearray(b'!' + b'.' * 4094 + b'!'), marker, b'!', 1, edits * 64
    edits = [(0, 4096, (2,) * 4096), (0, 4096, (1,) * 4096)]
    yield 'bulk', [1] * 4096, vacancy, 0, 1, edits * 64
    edits = [(0, 1, (1,))] + [(0, 1, (2,)), (0, 1, (1,))] * 63 + [(0, 1, (2,))]
    yield 'cold-start', [0] + [1] * 4095, vacancy, 0, 1, edits

    for n in (1, 8, 32, 33, 34, 256, 4096):
        edits = [(0, 1, (2,)), (0, 1, (1,))]
        yield f'miss-{n}', [1] * n, vacancy, 0, 1, edits * 64


def replay(build, original, adapter, key, width, edits, **opts):
    data = original.copy()
    meter = Meter(data, adapter(data), width)
    initial, replace = build(data, meter, key, width, **opts)
    setup = meter.counts()
    results = [initial]
    for edit in edits:
        results.append(replace(*edit))
    changes = tuple(x - y for x, y in zip(meter.counts(), setup))
    return results, data, setup, changes


def maintenance(results, width, edits):
    """Count the watch branches off the hot path, using the verified answers."""
    keep = lost = local = writes = 0
    for i, (lo, hi, _) in enumerate(edits):
        p = results[i]
        if p >= 0 and p + width <= lo:
            keep += 1
        elif 0 <= p < hi:
            lost += 1
            writes += 1
        else:
            local += 1
            writes += p >= 0 or results[i + 1] >= 0
    return keep, lost, local, writes


def main():
    print('case edits setup direct watch cutoff33 (calls, misses, logical span)',
          'watch maintenance (kept, lost, local, writes)')
    for name, *args in cases():
        ref = replay(direct, *args)
        fast = replay(watch, *args)
        gated = replay(watch, *args, cutoff=33)
        if not ref[:3] == fast[:3] == gated[:3]:
            raise AssertionError(name)
        print(name, len(args[-1]), ref[2], ref[3], fast[3], gated[3],
              maintenance(fast[0], args[-2], args[-1]))


if __name__ == '__main__':
    main()
