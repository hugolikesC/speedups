"""Directed reachability cases at powers of two."""


def _lanes(base, depth, sources, targets, step):
    width = 2 * base
    n = width * depth
    # Place lane base-1 at a power of two. A shorter side can end at n-1.
    near = 0 if min(sources, targets) < base else 1
    far = depth // 2
    middle = tuple(j for j in range(depth) if j != near and j != far)
    slots = (near,) + middle + (far,)
    if step < 0:
        slots = slots[::-1]
    levels = tuple(slots.index(j) for j in range(depth))

    def vertex(level, lane):
        return (slots[level] * width + lane + 1 - base) % n

    def neighbors(v):
        slot, lane = divmod((v + base - 1) % n, width)
        level = levels[slot]
        edges = ()
        if level + 1 < depth:
            edges = (vertex(level + 1, lane),)
            if level == 1:
                edges += edges
        if level > 0 and level % 2 == 0:
            edges += (vertex(level - 1, lane),)
        if lane == 0:
            edges += (v,)
        if level == 0 and step and 0 <= lane + step < width:
            edges += (vertex(0, lane + step),)
        return edges

    graph = tuple(neighbors(v) for v in range(n))
    # Vary the order of first appearances independently of the numeric IDs.
    offset = 1 if step > 0 else 0
    opening = tuple((i % sources, (i + offset) % targets)
                    for i in range(max(sources, targets)))
    if step < 0:
        opening = opening[::-1]
    if step:
        # Delay the last new ID with two repeated requests.
        opening = opening[:-1] + opening[:2] + opening[-1:]
    corners = ((sources - 1, 0), (0, targets - 1), (sources - 1, targets - 1), (0, 0))
    adjacent = tuple((i, i + 1) if step < 0 else (i + 1, i)
                     for i in range(min(sources, targets) - 2, -1, -1))
    queries = tuple((vertex(0, i), vertex(depth - 1, j))
                    for i, j in (opening + corners + adjacent)[:240])
    kind = "up" if step > 0 else "down" if step < 0 else "apart"
    return f"{kind}-{sources}-{targets}", graph, queries


def cases():
    yield "zero-step", ((),), ((0, 0), (0, 0))
    yield "tiny-3-5", ((1,), (), (2,), (4, 4), (3,), (1,)), (
        (3, 4), (4, 3), (5, 5), (4, 2), (5, 1), (3, 1), (5, 4), (4, 3))
    yield _lanes(8, 4, 7, 9, 1)
    yield _lanes(32, 4, 31, 31, 0)
    yield _lanes(32, 8, 32, 32, 1)
    yield _lanes(32, 16, 33, 33, -1)
    yield _lanes(64, 16, 63, 65, 1)
    yield _lanes(64, 8, 64, 64, 0)
    yield _lanes(64, 32, 65, 65, -1)
    yield _lanes(128, 16, 129, 127, -1)
    yield _lanes(128, 8, 128, 128, 1)
    yield _lanes(128, 16, 129, 129, 0)
