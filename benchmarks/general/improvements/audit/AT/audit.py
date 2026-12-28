"""Differential checks and a block certificate for dense stock histories."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reference(job):
    kind, x, size, data, groups = job
    states = [x]
    if kind == 'stock':
        for a, b in zip(*data):
            x = max(0, min(size - b, x + a - b))
            states.append(x)
    elif kind == 'viewport':
        for row in data:
            x = min(row, max(x, row + 1 - size))
            states.append(x)
        states = [(top, top + size) for top in states]
    else:
        assert kind == 'smooth'
        for pixel in data:
            x = (x + pixel) // 2
            states.append(x)
    build = bytes if kind == 'smooth' else tuple
    return tuple(build(states[t] for t in group) for group in groups)


def exact(got, expected, where):
    if type(got) is not type(expected):
        raise AssertionError((where, type(got), type(expected)))
    if type(got) is tuple:
        if len(got) != len(expected):
            raise AssertionError((where, len(got), len(expected)))
        for i, (a, b) in enumerate(zip(got, expected)):
            exact(a, b, (where, i))
    elif got != expected:
        raise AssertionError((where, got, expected))


def boundary_jobs():
    for kind, x, size, data in (('stock', 0, 0, (b'', b'')),
                                ('viewport', 0, 256, b''), ('smooth', 255, 255, b'')):
        for groups in ((), ((), ()), ((0, 0), (), (0,))):
            yield 'empty', (kind, x, size, data, groups)
    groups = ((3, 1, 3, 0), (), (2, 1), (0, 3, 2))
    for size in range(4):
        for x in range(size + 1):
            for digits in product(range(3), repeat=6):
                streams = bytes(digits[:3]), bytes(digits[3:])
                yield 'exhaustive', ('stock', x, size, streams, groups)

    # A constant positive pixel preserves the distinction between p-1 and p.
    for p in range(1, 256):
        data = bytes((p,)) * 97 + bytes((255 - p,)) + bytes((p,)) * 72
        groups = ((97, 0, 8, 9, 10, 64, 65), (), (170, 97, 98, 170, 1))
        for initial in (p - 1, p):
            yield 'carry', ('smooth', initial, 255, data, groups)
    rows = bytes((127,)) * 70 + bytes((0, 255, 1, 254)) + bytes((128,)) * 80
    groups = ((70, 1, 0), (71, 72, 73, 74, 154, 74), (), (154, 65))
    for height in range(1, 257):
        for x in {0, 256 - height}:
            yield 'heights', ('viewport', x, height, rows, groups)

    for n in (63, 64, 65, 255, 256, 257, 16383, 16384, 16385, 16640):
        cap = (1 << 192) + 47
        a = bytes(8 + (i % 3) for i in range(n))
        b = bytes(9 for _ in range(n))
        groups = ((n, n, 0), (), (n // 2, n - 1, n, 2, 1))
        for x in (0, cap // 2, cap):
            yield 'large-capacity', ('stock', x, cap, (a, b), groups)

    # Force positive and negative failures one step apart around half a block.
    for good in (112, 255, 256, 257, 511):
        delta = bytes([1]) * 112 + bytes(good - 112) + b'\1' + bytes(511 - good)
        groups = ((512, 0, good), (good + 1, good - 1, 512), ())
        for streams in ((delta, bytes(512)), (bytes(512), delta)):
            yield 'rebase', ('stock', 240, 500, streams, groups)

    # Adding the same amount to supply, sales and capacity preserves each
    # transition, even with an initial level above the smaller capacity.
    for common in (0, 1, 31, 127, 224):
        a = bytes(common + 2 + (i % 5) for i in range(312))
        b = bytes(common + 4 for _ in range(312))
        cap = common + 20
        for x in (0, 11, cap):
            yield 'shifted', ('stock', x, cap, (a, b), ((312, 2), (1, 0, 256, 312)))
    varied = bytes((0, 255, 1, 240)) * 152
    yield 'wide-flow', ('stock', 301, 400, (varied, varied), ((608, 600), (), (0, 608)))


def turnover(n, exception=None):
    """Target post-sale levels vary within 4..16. Normal pre-sale level is 18."""
    x = 11
    received, sold = bytearray(), bytearray()
    for i in range(1, n + 1):
        level = 4 + ((5 * i + i * i // 7) % 13)
        fill = 18
        if i == n // 2:
            if exception == 'upper':
                fill = 21
            elif exception == 'lower':
                level = -1
            elif exception == 'touch':
                fill, level = 20, 0
        received.append(fill - x)
        sold.append(fill - level)
        x = level
    return bytes(received), bytes(sold)


def virtual(streams):
    # Independently reconstruct the byte arrays available after validation.
    # This is test instrumentation, outside the proposed guard.
    p = 112
    post, filled = bytearray(), bytearray()
    for a, b in zip(*streams):
        assert 0 <= a <= 31 and 0 <= b <= 31
        filled.append(p + a)
        p += a - b
        assert 0 <= p <= 224
        post.append(p)
    return bytes(post), bytes(filled)


def block_guard(offset, cap, post, filled):
    """Accept a nonempty verified block exactly when no clip is needed."""
    return min(post) + offset >= 0 and max(filled) + offset <= cap


def main(trial, target):
    saved = []
    counts = Counter()

    def compare(label, job):
        expected = reference(job)
        counts[label] += 1
        case = label, counts[label]
        a = trial.direct(job)
        b = target.improved(job)
        exact(a, expected, (case, 'direct'))
        exact(b, expected, (case, 'improved'))
        saved.append((case, a, b, expected))
        return expected

    for label, job in boundary_jobs():
        compare(label, job)

    for n in (256, 4096, 16384):
        initial, cap = 11, 20
        points = tuple(range(n + 1))
        latest = ((n,), (), points)
        chronological = latest[::-1]
        for exception in (None, 'touch', 'upper', 'lower'):
            streams = turnover(n, exception)
            payload = 'stock', initial, cap, streams
            before = compare('latest-first', (*payload, latest))
            after = compare('latest-last', (*payload, chronological))
            exact(before, after[::-1], ('reordered', n, exception))
            post, filled = virtual(streams)
            offset = initial - 112
            allowed = block_guard(offset, cap, post, filled)
            assert allowed == (exception in (None, 'touch'))
            if allowed:
                levels = (initial,) + tuple(p + offset for p in post)
                exact(levels, before[2], ('guard', n, exception))
            else:
                assert before[2][n // 2] != post[n // 2 - 1] + offset

            if exception is None:
                # An unresolved suffix causes a sorted pass only in one order.
                assert target._stock(initial, cap, streams, latest) is None
                exact(target._stock(initial, cap, streams, chronological), after, 'sweep')
                table = {0: initial}
                end, last = target._pack(initial, cap, streams, points, table)
                assert (end, last) == (n, before[0][0])
                exact(tuple(table[t] for t in points), before[2], 'packed')
                # With C < 31 no event meets the initial "clean" test.
                # All n one-event gaps are valid and each needs min and max.
                assert cap < 31 and len(table) == n + 1
                assert max(post) + offset + max(streams[1]) > cap
                print('events', n, 'requested positions', n + 2,
                      'verified gaps', n, 'per-gap reductions', 2 * n,
                      'block reductions', 2, 'entries examined by each method', 2 * n)

    for case, a, b, expected in saved:
        exact(a, expected, (case, 'retained direct'))
        exact(b, expected, (case, 'retained improved'))
    print('PASS', sum(counts.values()), 'jobs', dict(counts))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('expected trial.py and improved.py')
    main(load('original', sys.argv[1]), load('candidate', sys.argv[2]))
