from collections import defaultdict
from operator import itemgetter


TITLE = "Group by model and sort only the requested groups"
IDEA = (
    "Group lots by model in input order, visit model codes alphabetically "
    "and stably sort each group by tooth count until the prefix is full. "
    "A list per model can be costly when most codes are distinct."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    n = len(rows)
    if n == 1:
        return (rows[0],)
    if limit == 1:
        return (min(rows, key=itemgetter(0, 1)),)

    by_model = defaultdict(list)
    for row in rows:
        by_model[row[0]].append(row)

    teeth = itemgetter(1)
    remaining = n if limit is None or limit >= n else limit
    result = []
    for model in sorted(by_model):
        lots = by_model[model]
        if remaining == 1:
            result.append(min(lots, key=teeth))
            break
        size = len(lots)
        if size > 1:
            lots.sort(key=teeth)
        if size > remaining:
            result.extend(lots[:remaining])
            break
        result.extend(lots)
        remaining -= size
        if remaining == 0:
            break
    return tuple(result)
