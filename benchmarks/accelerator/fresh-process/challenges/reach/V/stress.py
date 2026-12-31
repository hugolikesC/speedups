"""Directed chains with sparse return edges and controlled breaks."""


def _probes(n):
    if n <= 9:
        return tuple((s, t) for s in range(n) for t in range(n))

    mid = n // 2
    landmarks = (0, 1, 2, mid - 2, mid - 1, mid, mid + 1, n - 3, n - 2, n - 1)
    grid = tuple((s, t) for s in landmarks for t in landmarks)
    # Cross the middle in both directions, repeating the two extreme probes.
    sweep = tuple(i * (n - 1) // 139 for i in range(140))
    return grid + tuple((s, n - 1 - s) for s in sweep)


def _chain(label, n, extra=(), *, cut=None, stride=1, copies=1, idle=False):
    # Edges and requests are specified in path order before relabeling.
    inverse = pow(stride, -1, n)

    def vertex(i):
        return i * stride % n

    def neighbors(v):
        i = v * inverse % n
        row = ()
        if i + 1 < n and i != cut:
            row = (vertex(i + 1),) * copies
        return row + tuple(vertex(t) for s, t in extra if s == i)

    graph = tuple(neighbors(v) for v in range(n))
    requests = () if idle else tuple((vertex(s), vertex(t)) for s, t in _probes(n))
    return label, graph, requests


def _twins(n, prefix):
    middle = (n + 1) // 2
    left_return = (middle - 1, 1)
    # Moving one endpoint one step changes exactly the right-to-left crossings
    # between the two interior blocks.
    yield _chain(prefix + "-touch", n, (left_return, (n - 2, middle - 1)))
    yield _chain(prefix + "-apart", n, (left_return, (n - 2, middle)))


def cases():
    yield _chain("isolated", 1)
    yield _chain("loop-gap", 3, ((0, 0), (0, 1), (1, 1)), cut=1)
    yield from _twins(7, "small")
    yield _chain("back-bridge", 9, ((2, 1), (7, 6), (6, 2)), cut=4)
    yield _chain("idle-ring", 127, ((126, 0),), idle=True)
    yield _chain("tail-loop", 257, ((256, 255), (255, 255), (254, 255)))
    yield _chain(
        "reversed-copies", 4000,
        ((1, 0), (1999, 1997), (2001, 2001), (3999, 3998)),
        stride=-1, copies=4,
    )
    yield from _twins(4096, "deep")
    yield _chain(
        "interleaved", 4095, ((2047, 2045), (4094, 4091)), cut=2047, stride=2
    )
    yield _chain("permuted", 4093, ((2, 1), (2046, 2044), (4092, 4090)), stride=256)
