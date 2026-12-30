from collections import defaultdict
from heapq import nsmallest
from operator import itemgetter


TITLE = "Select rolls using the minimum cut dimensions"
IDEA = (
    "The cut requires at least 150 cm of width and 1000 cm of length, so exact "
    "fits can fill the requested prefix in arrival order. Without enough exact "
    "fits the scan reaches the end and larger requests may need a length sort "
    "within each width group."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0 or not rows:
        return ()
    if limit == 1:
        remaining = iter(rows)
        best = rows[0]
        for row in remaining:
            width = row[0]
            if width == 150:
                best = row
                break
            if width < best[0] or (width == best[0] and row[1] < best[1]):
                best = row
        else:
            return (best,)

        # At minimum width, only a strictly shorter roll can improve the fit.
        length = best[1]
        if length > 1000:
            for row in remaining:
                if row[1] < length and row[0] == 150:
                    best = row
                    length = row[1]
                    if length == 1000:
                        break
        return (best,)

    take = len(rows) if limit is None else min(len(rows), limit)
    output = []
    groups = defaultdict(list)
    for row in rows:
        if row[0] == 150 and row[1] == 1000:
            output.append(row)
            if len(output) == take:
                return tuple(output)
        else:
            groups[row[0]].append(row)

    by_length = itemgetter(1)
    for width in sorted(groups):
        group = groups[width]
        needed = take - len(output)
        if 8 * needed < len(group):
            output.extend(nsmallest(needed, group, key=by_length))
            break
        group.sort(key=by_length)
        output.extend(group if needed >= len(group) else group[:needed])
        if len(output) == take:
            break
    return tuple(output)
