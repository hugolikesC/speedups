from collections import defaultdict
from itertools import chain, islice
from operator import itemgetter

TITLE = "Layer pruning and stable bin lists"
IDEA = (
    "For one pick, the scan compares bins only when a row ties the best layer "
    "and keeps the first row on a complete tie. Grouping longer pick lists "
    "by layer and bin saves repeated comparisons but adds overhead when "
    "few rows share a pair."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()

    # Cabinet rows store carton, layer, bin, component and quantity in order.
    if limit == 1:
        remaining = iter(rows)
        best = next(remaining)
        layer, stock_bin = best[1], best[2]
        for row in remaining:
            if row[1] > layer:
                continue
            if row[1] < layer or row[2] < stock_bin:
                best = row
                layer, stock_bin = row[1], row[2]
        return (best,)

    if len(rows) < 16:
        return tuple(sorted(rows, key=itemgetter(1, 2))[:limit])

    take = len(rows) if limit is None else min(limit, len(rows))
    layers = defaultdict(lambda: defaultdict(list))
    if take == len(rows):
        for row in rows:
            layers[row[1]][row[2]].append(row)
    else:
        for row in rows:
            group = layers[row[1]][row[2]]
            # Later ties would have at least take rows ahead of them.
            if len(group) < take:
                group.append(row)

    groups = (layers[level][number]
              for level in sorted(layers)
              for number in sorted(layers[level]))
    return tuple(islice(chain.from_iterable(groups), take))
