"""Exact broadcast-plan counts and signed totals by fixture category."""


def _options(rows, column):
    totals = {}
    get = totals.get
    for row in rows:
        key = row[column]
        count, weight = get(key, (0, 0))
        totals[key] = count + 1, weight + row[0]
    return totals


def _categories(venues, cameras, outlets):
    by_site = _options(cameras, 1)
    groups = {}
    for weight, site, _, label in venues:
        kits = by_site.get(site)
        if kits is None:
            continue
        bucket = groups.get(label)
        if bucket is None:
            # Three count/total pairs for fixtures, equipped venues and outlets.
            groups[label] = [0, 0, kits[0], weight * kits[1], 0, 0]
        else:
            bucket[2] += kits[0]
            bucket[3] += weight * kits[1]

    for weight, label, _, _ in outlets:
        bucket = groups.get(label)
        if bucket is not None:
            bucket[4] += 1
            bucket[5] += weight
    return {label: bucket for label, bucket in groups.items() if bucket[4]}


def solve(tables, edges, group):
    if group != 2 or edges != ((0, 2, 3), (1, 1, 1), (0, 1, 2), (0, 3, 2), (0, 2, 1)):
        raise ValueError("Expected the six-table league broadcast schema")
    if not all(tables):
        return ()
    fixtures, venues, cameras, home, away, outlets = tables
    groups = _categories(venues, cameras, outlets)
    if not groups:
        return ()
    hosts = _options(home, 2)
    visitors = _options(away, 2)

    for weight, host, label, visitor in fixtures:
        # Finish all probes before making any change to a category.
        try:
            bucket = groups[label]
            hn, hw = hosts[host]
            vn, vw = visitors[visitor]
        except KeyError:
            continue
        bucket[0] += hn * vn
        bucket[1] += weight * hw * vw

    return tuple(sorted(
        (label, count * sites * channels, total * site_weight * channel_weight)
        for label, (count, total, sites, site_weight, channels, channel_weight)
        in groups.items() if count
    ))
