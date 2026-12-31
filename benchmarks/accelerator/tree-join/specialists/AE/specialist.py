"""Exact observation counts and weighted totals for the aquarium schema."""


def solve(tables, edges, group):
    """Use the fixed habitat, tank, movement, round and day join columns."""
    if not all(tables):
        return ()
    habitats, tanks, movements, rounds, days = tables

    # Each habitat keeps the movement, root and open-day pairs in that order.
    roots = {}
    for w, h, _, _ in habitats:
        entry = roots.get(h)
        if entry is None:
            roots[h] = [0, 0, 1, w, 0, 0]
        else:
            entry[2] += 1
            entry[3] += w
    for w, _, _, h in days:
        entry = roots.get(h)
        if entry is not None:
            entry[4] += 1
            entry[5] += w
    roots = {h: entry for h, entry in roots.items() if entry[4]}
    if not roots:
        return ()

    # Equality of sizes proves no row was filtered and no ID occurred twice.
    dest = {t: roots[h] for w, t, h, _ in tanks if w == 1 and h in roots}
    direct = len(dest) == len(tanks)
    if not direct:
        # Allocate before collecting movements. Equal tank IDs share one sum.
        dest = {t: [0, 0] for _, t, h, _ in tanks if h in roots}
        if not dest:
            return ()

    factors = {}
    for w, species, _, _ in rounds:
        pair = factors.get(species)
        if pair is None:
            factors[species] = [1, w]
        else:
            pair[0] += 1
            pair[1] += w

    stream = iter(movements)
    try:
        for delta, _, t, species in stream:
            bucket = dest[t]
            count, observers = factors[species]
            bucket[0] += count
            bucket[1] += delta * observers
    except KeyError:
        # The failed row lacks a partner. Both lookups precede either update.
        # Resume with explicit checks so one call takes at most one exception.
        for delta, _, t, species in stream:
            bucket = dest.get(t)
            if bucket is not None and (pair := factors.get(species)) is not None:
                bucket[0] += pair[0]
                bucket[1] += delta * pair[1]

    if not direct:
        for w, t, h, _ in tanks:
            entry = roots.get(h)
            if entry is not None:
                count, total = dest[t]
                entry[0] += count
                entry[1] += total * w

    return tuple(sorted(
        (h, count * nr * nd, total * wr * wd)
        for h, (count, total, nr, wr, nd, wd) in roots.items()
        if count
    ))
