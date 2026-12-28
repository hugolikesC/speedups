"""Direct evaluation with selective sharing inside one job."""

from operator import itemgetter


def _fill(table, previous, score, post, fields):
    for x in table:
        if previous is not None and x in previous:
            table[x] = previous[x]
        elif fields is None:
            table[x] = post(score(x))
        else:
            table[x] = post(score(x, fields.__getitem__))


def _rank(values, k, table):
    if k == 1:
        return (values.index(max(values)),)

    # When a typical key has k copies, the leading grade may fill the reply.
    # Search disjoint ranges so equal grades of different keys interleave.
    if table is not None and k * len(table) <= len(values):
        best = max(values)
        if values.count(best) >= k:
            result = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                result.append(i)
                start = i + 1
            return tuple(result)

    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    previous = memo = None
    replies = []
    for changes, items in frames:
        if changes:
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    previous = memo = None
        if items == previous:
            replies.append(replies[-1])
            continue
        previous = items
        if not items:
            replies.append(())
            continue

        n = len(items)
        first = items[0]
        copies = 1 if n == 1 else items.count(first)
        if copies == n:
            if k:
                replies.append(tuple(range(k)))
            elif memo is not None and first in memo:
                replies.append((memo[first],) * n)
            else:
                raw = score(first) if fields is None else score(first, fields.__getitem__)
                replies.append((post(raw),) * n)
            continue

        # A previous table might cover a new order or a subset exactly.
        if memo is not None and first in memo:
            try:
                values = itemgetter(*items)(memo)
            except KeyError:
                pass
            else:
                replies.append(_rank(values, k, memo) if k else values)
                continue

        # Probe without allocating a set. Count the middle key only when
        # the first is unique. Admission requires at least a quarter saved.
        if 8 <= n <= 4096 and (copies > 1 or items.count(items[n // 2]) > 1):
            table = dict.fromkeys(items)
            if 4 * len(table) <= 3 * n:
                _fill(table, memo, score, post, fields)
                memo = table
                if k == 1:
                    # The new table is ordered by first occurrence.
                    winner = max(table, key=table.__getitem__)
                    replies.append((items.index(winner),))
                else:
                    values = itemgetter(*items)(table)
                    replies.append(_rank(values, k, table) if k else values)
                continue

        if fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            values = [post(score(x, fields.__getitem__)) for x in items]
        replies.append(_rank(values, k, None) if k else tuple(values))
    return tuple(replies)
