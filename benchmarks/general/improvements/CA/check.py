"""Compare complete ordered answers from all implementations on bounded jobs."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(payload):
    kind, data, requests = payload
    if kind == "track":
        def cell(i):
            return (data[i + 1][0] - data[i][0], data[i + 1][1] - data[i][1])
    elif kind == "html":
        substitutions = {'&': '&amp;', '<': '&lt;', '>': '&gt;',
                         '"': '&quot;', "'": '&#x27;'}

        def cell(i):
            return ''.join(substitutions.get(c, c) for c in data[i])
    else:
        def cell(i):
            r, g, b = data[i]
            return (77 * r + 150 * g + 29 * b) // 256

    pack = bytes if kind == "rgb" else tuple
    return tuple(pack(cell(i) for i in range(lo, hi)) for lo, hi in requests)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def sources(n):
    huge = 1 << 130
    yield "track", tuple((huge * (-1)**i, i * i - 3 * i) for i in range(n + 1))
    text = ('', ''.join(map(chr, range(128))), '''"'<&>&amp;''', 'plain')
    yield "html", tuple(text[i % len(text)] for i in range(n))
    yield "rgb", tuple((i % 256, (255 - i) % 256, 101 * i % 256) for i in range(n))


def examples():
    for kind, data in sources(0):
        yield kind, data, ()
        yield kind, data, ((0, 0),) * 3

    windows = tuple((a, b) for a in range(4) for b in range(a, 4))
    for kind, data in sources(3):
        for requests in product(windows, repeat=3):
            yield kind, data, requests
        yield kind, data, ((0, 3),)
        yield kind, data, ([0, 1], [2, 3], [1, 3], [0, 1])

    # Thirty-two separated regions recur in rotation across batch boundaries.
    rotating = tuple((24*i + d, 24*i + d + 12)
                     for d in (0,) + (1, 2, 3, 0) * 5 for i in range(32))
    for kind, data in sources(768):
        yield kind, data, rotating
        # A late bridge connects multiple pivots, including empty endpoints.
        yield kind, data, ((0, 0), (768, 768), (3, 5), (4, 11), (420, 600),
                           (209, 300), (597, 690), (10, 450), (23, 23), (4, 11))
        # A spread sample misses the overlapping odd slots.
        yield kind, data, tuple(pair for i in range(16)
                                for pair in ((i * 45, i * 45 + 2), (i + 5, i + 55)))
        yield kind, data, tuple((i * 3, i * 3 + 2) for i in reversed(range(256)))
        yield kind, data, ((1, 768),) * 67 + ((0, 767),) * 3
        # Every unique narrow start can become a separate pivot.
        yield kind, data, tuple((i, i + 2) for i in range(100, 0, -1)) + ((0, 767),)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: check.py trial.py competitor.py")
    trial = load("original", sys.argv[1])
    rival = load("challenger", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    count = 0

    def verify(payload, keep=False):
        nonlocal count
        expected = oracle(payload)
        for fn in methods:
            actual = fn(payload)
            if not exact(actual, expected):
                raise AssertionError((count, payload[0], fn.__name__))
            if keep:
                saved.append((actual, expected))
        count += 1

    for seed in (1, 2):
        for payload in trial.cases(seed).values():
            verify(payload, True)
    for payload in examples():
        verify(payload)
    for result, original in saved:
        if not exact(result, original):
            raise AssertionError("saved result changed")
    print(count, "jobs passed with", len(methods), "methods")


if __name__ == "__main__":
    main()
