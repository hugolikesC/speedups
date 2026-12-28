"""Pass the reviewed trial.py as the only argument. Use Python 3.10+."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def scalar(tag, mode, row):
    if tag == 'bitmap':
        bits = bin(row)[2:]
        return (len(bits) if row else 0) if mode else bits.count('1')
    if tag == 'levels':
        return sorted(row)[-mode]
    if mode:
        return sum(x != 32 for x in row)
    return sum(x != 32 and (not i or row[i - 1] == 32) for i, x in enumerate(row))


def reference(payload):
    tag, initial, requests = payload
    rows = list(initial)
    replies = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            for offset, value in enumerate(patch):
                rows[start + offset] = value
        replies.append(bytes(scalar(tag, mode, rows[i]) for i in range(lo, hi)))
    return tuple(replies)


def compare(target, payload):
    expected = reference(payload)
    saved = []
    for method in (competitor, target.direct, target.strong, target.optimized, competitor):
        result = method(payload)
        assert type(result) is tuple and all(type(x) is bytes for x in result)
        assert result == expected, (payload[0], method.__name__)
        saved.append(result)
    assert all(x == expected for x in saved)
    return saved[0], expected


def counts(payload):
    # Independent replay of logical work, outside both implementations.
    _, initial, requests = payload
    n = len(initial)
    valid = [set(), set()]
    active = set()
    promoted = set()
    direct = lazy = eager = searches = copies = 0
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            k = len(patch)
            for v in valid:
                v.difference_update(range(start, start + k))
            if k == n:
                active.clear()
                promoted.clear()
            elif k:
                copies += (len(active) - len(promoted)) * n
                promoted.update(active)
                eager += len(active) * k
        if lo == hi:
            continue
        direct += hi - lo
        if mode not in active:
            if (hi - lo) * 8 < n:
                eager += hi - lo
            else:
                active.add(mode)
                eager += n
        clean = valid[mode]
        prev = False
        searches += 1
        for i in range(lo, hi):
            stale = i not in clean
            if stale:
                lazy += 1
                clean.add(i)
                if not prev:
                    searches += 2
            prev = stale
        searches -= int(prev)
    return direct, lazy, eager, searches, copies


def stress(target, seed):
    rng = Random(seed)
    samples = {
        'copy': (b'', b' ' * 255, b'a' * 255, b'A bb  c', b'  W  D e  '),
        'levels': (b'\x00', b'\xff', bytes(range(256)), b'\x02\x04\x01'),
        'bitmap': (0, (1 << 255) - 1, 1 << 254, 9, 8, 9, 0),
    }
    for tag, pool in samples.items():
        def patch(k):
            return tuple(rng.choice(pool) for _ in range(k))

        for n in (0, 1, 8, 9, 32, 67):
            requests = [(0, (), 0, n), (1, (), 0, n)]
            for step in range(44):
                edits = []
                for i in range(rng.randrange(5)):
                    k = rng.choice((0, n, min(n, 1), min(n, 9), rng.randrange(n+1)))
                    edits.append((rng.randrange(n-k+1), patch(k)))
                a = rng.randrange(n+1)
                b = rng.randrange(a, n+1)
                requests.append((step % 2, tuple(edits), a, b))
            # Overwrites on an empty reply, then overlapping patches in both modes.
            requests.extend(((0, ((0, patch(n)),), n, n),
                             (1, ((0, patch(n//2)), (n//4, patch(n//2))), 0, n),
                             (0, (), 0, n)))
            compare(target, (tag, patch(n), tuple(requests)))


def outside():
    initial = (b'An example',) * 128
    reqs = [(0, (), 0, 128), (1, (), 0, 128)]
    for i in range(32):
        change = (b'new line' if i % 2 else b'new',) * 64
        reqs.append((0, ((64, change),), 0, 1))
    return 'copy', initial, tuple(reqs)


def stripes():
    initial = tuple(range(256))
    reqs = [(0, (), 0, 256), (1, (), 0, 256)]
    for frame in range(1, 9):
        writes = tuple((i, (i + 256 * frame,)) for i in range(0, 256, 2))
        reqs.extend(((0, writes, 0, 256), (1, (), 0, 256)))
    return 'bitmap', initial, tuple(reqs)


def main(path):
    spec = spec_from_file_location('target_trial', path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    print('case, direct rows, target rows, competitor rows, target finds, promotion bytes')
    retained = []
    for seed in (1, 2):
        for name, payload in target.cases(seed).items():
            retained.append(compare(target, payload))
            print(seed, name, *counts(payload))
        stress(target, seed)
    for name, job in (('offscreen', outside()), ('stripes', stripes())):
        compare(target, job)
        print(name, *counts(job))
    assert all(x == expected for x, expected in retained)
    print('All replies, types, order and retained results agree.')


if __name__ == '__main__':
    main(sys.argv[1])
