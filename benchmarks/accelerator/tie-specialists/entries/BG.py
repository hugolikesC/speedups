from bisect import bisect_right
from operator import itemgetter


TITLE = "District prefixes with local defect sorting"
IDEA = (
    "For a prefix, sort by district and use binary search to include each "
    "relevant district in full before ordering it by total open defects. "
    "A large first district can still require summing nearly every ticket."
)


def _defects(row):
    return sum(row[2])


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)

    district = itemgetter(0)
    if limit is None or limit >= n:
        # Two stable passes preserve arrival order when both keys tie.
        ordered = sorted(rows, key=_defects, reverse=True)
        ordered.sort(key=district)
        return tuple(ordered)

    ordered = sorted(rows, key=district)
    answer = []
    while len(answer) < limit:
        start = len(answer)
        code = ordered[start][0]
        # There is always a next row because this is a strict prefix.
        if ordered[start + 1][0] != code:
            answer.append(ordered[start])
            continue

        end = bisect_right(ordered, code, start + 2, key=district)
        group = ordered[start:end]
        needed = limit - start
        if needed == 1:
            answer.append(max(group, key=_defects))
        else:
            group.sort(key=_defects, reverse=True)
            answer.extend(group if end <= limit else group[:needed])
    return tuple(answer)
