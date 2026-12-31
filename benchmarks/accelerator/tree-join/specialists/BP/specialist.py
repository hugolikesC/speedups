"""Aggregate the CJ trail survey on its fixed five-table schema."""


def _leaf(rows, column):
    totals = {}
    lookup = totals.get
    for row in rows:
        key = row[column]
        n, score = lookup(key, (0, 0))
        totals[key] = n + 1, score + row[0]
    return totals


def _extend(rows, column, child):
    # Both routes and turns look up their child using column one.
    totals = {}
    lookup = totals.get
    match = child.get
    for row in rows:
        pair = match(row[1])
        if pair is not None:
            key = row[column]
            n, score = lookup(key, (0, 0))
            totals[key] = n + pair[0], score + row[0] * pair[1]
    return totals


def _flush(groups, reports, period, label, n, score):
    weather = reports.get(period)
    if n and weather is not None:
        count, total = groups.get(label, (0, 0))
        groups[label] = count + n * weather[0], total + score * weather[1]


def solve(tables, edges, group):
    """Return signed-label-ordered counts and scores for the CJ join."""
    if not all(tables):
        return ()
    observations, routes, turns, markers, reports = tables
    paths = _leaf(markers, 2)
    paths = _extend(turns, 3, paths)
    if not paths:
        return ()
    paths = _extend(routes, 2, paths)
    if not paths:
        return ()
    weather = _leaf(reports, 3)

    # Only equal period AND label permit factoring the report contribution.
    groups = {}
    lookup = paths.get
    _, _, period, label = observations[0]
    n = score = 0
    for flow, site, t, sky in observations:
        if t != period or sky != label:
            _flush(groups, weather, period, label, n, score)
            period, label = t, sky
            n = score = 0
        count, weight = lookup(site, (0, 0))
        n += count
        score += flow * weight
    _flush(groups, weather, period, label, n, score)
    return tuple((key, count, total) for key, (count, total) in sorted(groups.items()))
