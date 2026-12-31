"""Count print routes and sum signed weights for the fixed queue schema."""

from collections import Counter, defaultdict
from operator import countOf, itemgetter


def _pair():
    return [0, 0]


def _leaf(rows, key):
    totals = defaultdict(_pair)
    for row in rows:
        tally = totals[row[key]]
        tally[0] += 1
        tally[1] += row[0]
    return totals


def _extend(rows, choices):
    """Both bins and jobs use column two to join and column one to group."""
    groups = defaultdict(_pair)
    lookup = choices.get
    for weight, label, key, _ in rows:
        hit = lookup(key)
        if hit is not None:
            tally = groups[label]
            tally[0] += hit[0]
            tally[1] += weight * hit[1]
    return groups


def solve(tables, edges, group):
    if group != 1 or edges != ((0, 2, 2), (1, 1, 1), (1, 3, 1), (3, 2, 3)):
        raise ValueError("Expected the queue, recipe, worker, bin and tray schema")
    jobs, recipes, workers, bins, trays = tables
    if not jobs or not recipes or not workers or not bins or not trays:
        return ()

    layouts = defaultdict(_pair)
    weight = itemgetter(0)
    # Check every weight before factoring any table out of a route.
    if all(countOf(map(weight, rows), rows[0][0]) == len(rows)
           for rows in (workers, bins, trays)):
        factor = workers[0][0] * bins[0][0] * trays[0][0]
        exits = Counter(map(itemgetter(3), trays))
        stocks = defaultdict(int)
        for _, stock, printer, _ in bins:
            n = exits.get(printer)
            if n is not None:
                stocks[stock] += n
        if not stocks:
            return ()

        profiles = Counter(map(itemgetter(1), workers))
        for sheets, profile, layout, stock in recipes:
            n = profiles.get(profile, 0) * stocks.get(stock, 0)
            if n:
                tally = layouts[layout]
                tally[0] += n
                tally[1] += sheets * n
    else:
        factor = 1
        stocks = _extend(bins, _leaf(trays, 3))
        if not stocks:
            return ()
        profiles = _leaf(workers, 1)
        for sheets, profile, layout, stock in recipes:
            worker = profiles.get(profile)
            route = stocks.get(stock)
            if worker is not None and route is not None:
                tally = layouts[layout]
                tally[0] += worker[0] * route[0]
                tally[1] += sheets * worker[1] * route[1]

    if not layouts:
        return ()
    queues = _extend(jobs, layouts)
    return tuple((q, n, total * factor) for q, (n, total) in sorted(queues.items()))
