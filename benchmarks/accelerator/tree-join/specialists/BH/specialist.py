"""Exact freight audit statistics for the six-table BW schema."""


def _group(rows, column):
    totals = {}
    find = totals.get
    for row in rows:
        key = row[column]
        count, weight = find(key, (0, 0))
        totals[key] = count + 1, weight + row[0]
    return totals


def _origins(warehouses, desks):
    options = _group(desks, 1)
    totals = {}
    for exposure, _, origin, pool in warehouses:
        desk = options.get(pool)
        if desk is not None:
            n, total = totals.get(origin, (0, 0))
            totals[origin] = n + desk[0], total + exposure * desk[1]
    return totals


def _loads(packages, statuses, checks, manifest_count):
    # Dense slots cover a bounded key interval. Any other signed key goes
    # into a separate dictionary, including negatives that could alias slots.
    size = len(packages)
    hits = [0] * size
    credit = [0] * size
    other_status = {}
    for weight, _, _, package in statuses:
        if 0 <= package < size:
            hits[package] += 1
            credit[package] += weight
        else:
            n, total = other_status.get(package, (0, 0))
            other_status[package] = n + 1, total + weight

    kinds = _group(checks, 2)
    counts = [0] * manifest_count
    scores = [0] * manifest_count
    other_loads = {}
    for value, package, manifest, kind in packages:
        if 0 <= package < size:
            scans = hits[package]
            points = credit[package]
        else:
            scans, points = other_status.get(package, (0, 0))
        if not scans:
            continue
        check = kinds.get(kind)
        if check is None:
            continue
        choices = scans * check[0]
        score = points * check[1] * value
        if 0 <= manifest < manifest_count:
            counts[manifest] += choices
            scores[manifest] += score
        else:
            n, total = other_loads.get(manifest, (0, 0))
            other_loads[manifest] = n + choices, total + score
    return counts, scores, other_loads


def solve(tables, edges, group):
    """Group freight audit options by destination, preserving all row copies."""
    if group != 2 or edges != ((0, 1, 2), (0, 3, 2), (1, 3, 1), (2, 1, 3), (2, 3, 2)):
        raise ValueError("Expected the BW freight audit schema")
    if not all(tables):
        return ()
    manifests, warehouses, packages, desks, statuses, checks = tables
    origins = _origins(warehouses, desks)
    if not origins:
        return ()
    size = len(manifests)
    counts, scores, other = _loads(packages, statuses, checks, size)
    groups = {}
    for priority, origin, zone, manifest in manifests:
        if 0 <= manifest < size:
            count, score = counts[manifest], scores[manifest]
        else:
            count, score = other.get(manifest, (0, 0))
        if not count:
            continue
        warehouse = origins.get(origin)
        if warehouse is None:
            continue
        n, total = groups.get(zone, (0, 0))
        groups[zone] = n + count * warehouse[0], total + priority * score * warehouse[1]
    return tuple((zone, *groups[zone]) for zone in sorted(groups))
