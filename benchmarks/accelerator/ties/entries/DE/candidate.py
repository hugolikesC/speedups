"""Stable two-key ordering with selective refinement of primary ties."""


def _one_key(rows, key, stop):
    if stop == 1:
        return (min(rows, key=key),)
    ranked = sorted(rows, key=key)
    if stop < len(ranked):
        del ranked[stop:]
    return tuple(ranked)


def rank(rows, primary, secondary, limit=None):
    n = len(rows)
    if not n or limit == 0:
        return ()
    if n == 1:
        return rows
    stop = n if limit is None or limit >= n else limit
    if primary is secondary:
        return _one_key(rows, primary, stop)

    keys = list(map(primary, rows))
    order = sorted(range(n), key=keys.__getitem__)
    if keys[order[0]] == keys[order[-1]]:
        # The whole input is one tie, already in its original order.
        del keys, order
        return _one_key(rows, secondary, stop)

    result = []
    start = 0
    while start < stop:
        first = order[start]
        value = keys[first]
        end = start + 1
        if end == n or keys[order[end]] != value:
            result.append(rows[first])
        else:
            # A tie crossing the cutoff still needs every contender.
            run = [rows[first], rows[order[end]]]
            end += 1
            while end < n and keys[order[end]] == value:
                run.append(rows[order[end]])
                end += 1
            if start + 1 == stop:
                result.append(min(run, key=secondary))
                break
            run.sort(key=secondary)
            if end > stop:
                del run[stop - start:]
            result.extend(run)
        start = end
    return tuple(result)
