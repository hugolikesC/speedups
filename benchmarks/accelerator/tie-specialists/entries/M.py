from math import isqrt
from operator import itemgetter


TITLE = "Sampled arrival cutoff with shared delay decoding"
IDEA = (
    "Keep every arrival through a sampled minute cutoff, then decode distinct reports "
    "only within ties that reach the requested prefix. A skewed sample can leave "
    "almost every row to sort or force a return to the full input."
)


def rank(rows, primary, secondary, limit=None):
    if limit == 0:
        return ()
    n = len(rows)
    if n < 2:
        return tuple(rows)
    k = n if limit is None else min(n, limit)
    minute = itemgetter(0)

    if n >= 64 and 4 * k < n:
        stride = isqrt(n) // 2
        sample = sorted(map(minute, rows[::stride]))
        cutoff = sample[min(len(sample) - 1, 2 * k // stride + 2)]
        ranked = [row for row in rows if row[0] <= cutoff]
        # Any discarded row comes strictly after every retained row.
        if len(ranked) < k:
            ranked = list(rows)
    else:
        ranked = list(rows)
    ranked.sort(key=minute)

    delays = {}

    def delay(row):
        report = row[2]
        value = delays.get(report)
        if value is None:
            value = delays[report] = secondary(row)
        return value

    size = len(ranked)
    start = 0
    while start < k:
        end = start + 1
        scheduled = ranked[start][0]
        # Include the entire tie even when the limit falls inside it.
        while end < size and ranked[end][0] == scheduled:
            end += 1
        if end == start + 2:
            a, b = ranked[start], ranked[start + 1]
            if a[2] != b[2] and delay(a) > delay(b):
                ranked[start], ranked[start + 1] = b, a
        elif end > start + 2:
            ranked[start:end] = sorted(ranked[start:end], key=delay)
        start = end
    return tuple(ranked[:k])
