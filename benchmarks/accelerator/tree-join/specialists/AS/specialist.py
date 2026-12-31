"""Exact statistics for the fixed BQ battery inventory schema."""


def _options(rows, column):
    # Each cell has the local count and weight sum, then room for a branch.
    index = {}
    find = index.get
    for row in rows:
        key = row[column]
        cell = find(key)
        if cell is None:
            index[key] = [1, row[0], 0, 0]
        else:
            cell[0] += 1
            cell[1] += row[0]
    return index


def _attach(rows, sources, targets):
    # Both fits and stock carry a source in field one and a target in two.
    source = sources.get
    target = targets.get
    for weight, src, dst, _ in rows:
        branch = source(src)
        if branch is None:
            continue
        cell = target(dst)
        if cell is not None:
            cell[2] += branch[0]
            cell[3] += weight * branch[1]


def solve(tables, edges, group):
    """Use BQ's fixed edges and root label. All row values are unrestricted."""
    if not all(tables):
        return ()
    stock, fits, models, kits, slots = tables

    # Each compatible model can be paired with every kit for the same pack.
    packs = _options(kits, 1)
    _attach(fits, _options(models, 3), packs)
    packs = {
        pack: (kits_n * models_n, kits_w * models_w)
        for pack, (kits_n, kits_w, models_n, models_w) in packs.items()
        if models_n
    }
    if not packs:
        return ()

    # A depot's slot factor is common to all its matching movements.
    by_depot = _options(slots, 3)
    _attach(stock, packs, by_depot)
    groups = (
        (depot, slots_n * moves_n, slots_w * moves_w)
        for depot, (slots_n, slots_w, moves_n, moves_w) in by_depot.items()
        if moves_n
    )
    return tuple(sorted(groups))
