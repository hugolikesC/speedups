"""Exact capacity times distance for the four moving tables."""


def _moments(rows, scale):
    # Subset products in bit order. A bit selects one of the three axes.
    groups = {}
    for key, x, y, z in rows:
        x *= scale
        y *= scale
        z *= scale
        xy = x * y
        sums = groups.get(key)
        if sums is None:
            groups[key] = [1, x, y, xy, z, x * z, y * z, xy * z]
        else:
            sums[0] += 1
            sums[1] += x
            sums[2] += y
            sums[3] += xy
            sums[4] += z
            sums[5] += x * z
            sums[6] += y * z
            sums[7] += xy * z
    return groups


def _multiple(lines, distances, models, linings):
    weights = {}
    for move, model, quantity, lining in lines:
        weight = quantity * distances.get(move, 0)
        if weight:
            pair = model, lining
            weights[pair] = weights.get(pair, 0) + weight
    if not weights:
        return 0

    crates = _moments(models, 1)
    pads = _moments(linings, -2)
    total = 0
    for (model, lining), weight in weights.items():
        c = crates.get(model)
        p = pads.get(lining)
        if weight and c is not None and p is not None:
            # Each crate subset pairs with the complementary lining subset.
            total += weight * (
                c[0] * p[7] + c[1] * p[6] + c[2] * p[5] + c[3] * p[4]
                + c[4] * p[3] + c[5] * p[2] + c[6] * p[1] + c[7] * p[0]
            )
    return total


def solve(data):
    lines = data["manifest"]
    models = data["models"]
    linings = data["linings"]
    legs = data["legs"]
    if not lines or not models or not linings or not legs:
        return 0

    distances = {}
    for _, _, move, km in legs:
        distances[move] = distances.get(move, 0) + km

    total = 0
    if 3 * len(models) * len(linings) <= len(lines):
        # This table of volumes costs at most one pair per three lines.
        offsets = [(k, 2 * x, 2 * y, 2 * z) for k, x, y, z in linings]
        volumes = {}
        for model, x, y, z in models:
            row = volumes.setdefault(model, {})
            for lining, dx, dy, dz in offsets:
                row[lining] = row.get(lining, 0) + (x - dx) * (y - dy) * (z - dz)
        for move, model, quantity, lining in lines:
            try:
                total += quantity * distances[move] * volumes[model][lining]
            except KeyError:
                continue
        return total

    crates = {row[0]: row for row in models}
    pads = {row[0]: row for row in linings}
    if len(crates) == len(models) and len(pads) == len(linings):
        for move, model, quantity, lining in lines:
            try:
                c = crates[model]
                p = pads[lining]
                distance = distances[move]
            except KeyError:
                continue
            total += (quantity * distance * (c[1] - 2 * p[1])
                      * (c[2] - 2 * p[2]) * (c[3] - 2 * p[3]))
        return total

    del crates, pads
    return _multiple(lines, distances, models, linings)
