"""Directed diamonds with paired reachability questions."""


def _chain(count, *, flipped=(), gap=None, extra=(), noisy=False):
    # Junction i has ID 3*i. Its two arms have the following IDs.
    n = 3 * count + 1
    rows = {v: () for v in range(n)}
    reverse = frozenset(flipped)
    for i in range(count):
        j = 3 * i
        left, right = (j + 3, j) if i in reverse else (j, j + 3)
        rows[left] += (j + 1, j + 2)
        if i != gap:
            rows[j + 1] += (right,)
            rows[j + 2] += (right,)
    if noisy:
        for v in range(n):
            rows[v] = (v,) + rows[v] * 2
    for src, dst in extra:
        rows[src] += (dst,)
    return tuple(rows[v] for v in range(n))


def _all(n):
    return tuple((s, t) for s in range(n) for t in range(n))


def _both(pairs):
    return pairs + tuple((t, s) for s, t in pairs)


def _probes(count, samples):
    # Sample siblings, a local edge and two paths across the middle.
    for k in range(samples):
        i = k * (count - 1) // (samples - 1)
        j = 3 * i
        opposite = 3 * (count - i)
        yield j + 1, j + 2
        yield j + 1 + k % 2, j + 3
        yield j, opposite
        yield j + 1, opposite - 1


def _permuted(graph, pairs):
    # An odd multiplier permutes the 4096 vertices of these two cases.
    n = len(graph)

    def label(v):
        return (1297 * v + 2053) % n

    rows = {label(v): tuple(map(label, row)) for v, row in enumerate(graph)}
    return (
        tuple(rows[v] for v in range(n)),
        tuple((label(s), label(t)) for s, t in pairs),
    )


def cases():
    yield "diamond", _chain(1), _all(4)
    yield "reverse", _chain(1, flipped=(0,)), _all(4)
    yield "one_arm", _chain(1, extra=((3, 1),), noisy=True), _all(4)
    yield "sink", _chain(2, flipped=(1,)), _all(7)
    yield "source", _chain(2, flipped=(0,)), _all(7)
    yield "broken", _chain(4, gap=1), _all(13)

    pocket = _chain(21, extra=((42, 21),))
    yield "pocket", pocket, _both(tuple(_probes(21, 8)))

    teeth = _chain(43, flipped=range(1, 43, 2))
    yield "alternating", teeth, _both(tuple(_probes(43, 16)))

    fan = tuple((126, (71 * i) % 256) for i in range(116))
    fan += ((126, 126), (126, 127), (126, 255), (126, 0))
    yield "hub", _chain(85), _both(fan)

    back = tuple((3 * i + 3, 3 * i + 1) for i in range(0, 341, 2))
    yield "islets", _chain(341, extra=back), _both(tuple(_probes(341, 30)))

    # Same labels, request order and graph except for one return edge.
    probes = tuple(_probes(1365, 29))
    probes += ((600, 3300), (599, 600), (3300, 3301), (600, 600))
    pairs = _both(probes)
    for label, extra in (("long", ()), ("long_return", ((3300, 600),))):
        graph = _chain(1365, noisy=True, extra=extra)
        yield label, *_permuted(graph, pairs)
