from bisect import bisect_right
from operator import itemgetter


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return rows
    take = n if limit is None else min(n, limit)

    order = list(zip(map(primary, rows), range(n)))
    order.sort(key=itemgetter(0))
    if primary is secondary:
        return tuple(rows[order[i][1]] for i in range(take))

    result = []
    i = 0
    while i < take:
        value, index = order[i]
        j = i + 1
        if j == n or order[j][0] != value:
            result.append(rows[index])
            i = j
            continue

        j += 1
        if j == n or order[j][0] != value:
            a, b = rows[index], rows[order[i + 1][1]]
            if secondary(b) < secondary(a):
                a, b = b, a
            result.append(a)
            if j <= take:
                result.append(b)
        else:
            # Stability puts equal keys in index order. No index reaches n.
            j = bisect_right(order, (value, n), j + 1)
            group = [rows[order[k][1]] for k in range(i, j)]
            if i + 1 == take:
                result.append(min(group, key=secondary))
            else:
                group.sort(key=secondary)
                if j > take:
                    del group[take - i:]
                result.extend(group)
        i = j
    return tuple(result)
