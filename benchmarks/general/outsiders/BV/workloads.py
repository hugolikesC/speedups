"""Recompute finishing ranks and parcel destinations after swap corrections."""

from random import Random


def label():
    return (
        "Update finishing ranks while reviewing passes lap by lap",
        "Reissue a parcel manifest after revisions to a short dock swap plan",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Starting position in entry order, then observed passes in time order.
    grid = list(range(24))
    for i in range(len(grid) - 1, 0, -1):
        j = pick(i + 1)
        grid[i], grid[j] = grid[j], grid[i]
    adjacent = tuple(bytes((i, i + 1)) for i in range(len(grid) - 1))
    passes = bytearray()
    rulings = []
    for _ in range(12):
        start = len(passes)
        count = 24 + pick(17)
        for _ in range(count):
            passes.append((pick(23) + pick(23)) // 2)
        for _ in range(1 + pick(2)):
            at = start + pick(count)
            rank = passes[at]
            # Review placed the pass one position higher or lower.
            correction = 1 if rank == 0 or (rank < 22 and pick(2)) else -1
            rulings.append((at, rank + correction))
    ordinary = 'sprite', (bytes(grid), adjacent), bytes(passes), tuple(rulings)

    # Parcels enter in consignments of up to sixteen for one destination.
    manifest = bytearray()
    while len(manifest) < 4096:
        manifest.extend(bytes([pick(12)]) * (1 + pick(16)))
    exchanges = tuple(bytes((i, j)) for i in range(12) for j in range(i + 1, 12))
    plan = bytes(pick(len(exchanges)) for _ in range(14))
    changes = tuple((pick(len(plan)), pick(len(exchanges))) for _ in range(8))
    adverse = 'sprite', (bytes(manifest[:4096]), exchanges), plan, changes
    return {'ordinary': ordinary, 'adverse': adverse}


def special(payload):
    """Maintain the full permutation and the inverse prefix at the edit cursor."""
    kind, (source, pairs), program, edits = payload
    if kind != 'sprite':
        raise ValueError("expected a history of swaps")
    steps = [pairs[code] for code in program]
    final = bytearray(range(256))
    for a, b in reversed(steps):
        final[a], final[b] = final[b], final[a]

    render = source.translate
    snapshots = [render(final)]
    inverse = list(range(256))
    cursor = 0
    for at, code in edits:
        old, new = steps[at], pairs[code]
        if old == new:
            snapshots.append(snapshots[-1])
            continue

        # The prefix excludes the edited step. Each crossing swaps the
        # original labels occupying two positions, in either direction.
        if at < cursor:
            crossed = reversed(steps[at:cursor])
        else:
            crossed = steps[cursor:at]
        for a, b in crossed:
            inverse[a], inverse[b] = inverse[b], inverse[a]
        cursor = at

        # Cancel the old exchange, then apply the new one in input space.
        for a, b in (old, new):
            x, y = inverse[a], inverse[b]
            final[x], final[y] = final[y], final[x]
        steps[at] = new
        snapshots.append(render(final))
    return tuple(snapshots)
