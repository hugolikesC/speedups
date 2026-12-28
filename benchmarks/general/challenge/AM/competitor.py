"""Online per-version scan budgets and two-digit successor tables."""

from itertools import accumulate


def _digits(successor):
    """Tables for 0..15 and 0,16,...,240 applications of successor."""
    n = len(successor)
    if n <= 256:
        identity = bytes(range(n))
        one = bytes(successor)
        step = one.ljust(256, b"\0")
        low = [identity, one]
        for _ in range(14):
            low.append(low[-1].translate(step))
        sixteen = low[-1].translate(step)
        stride = sixteen.ljust(256, b"\0")
        high = [identity, sixteen]
        for _ in range(14):
            high.append(high[-1].translate(stride))
    else:
        identity = range(n)
        low = [identity, successor]
        for _ in range(14):
            low.append([successor[v] for v in low[-1]])
        sixteen = [successor[v] for v in low[-1]]
        high = [identity, sixteen]
        for _ in range(14):
            high.append([sixteen[v] for v in high[-1]])
    return low, high


def competitor(payload):
    """Return all answers in request order. No state survives a job."""
    kind, versions, requests = payload
    indexes = [None] * len(versions)
    answers = []
    append = answers.append
    if kind == "sum":
        remaining = list(map(len, versions))
        for key, start, stop in requests:
            prefix = indexes[key]
            if prefix is None:
                remaining[key] -= stop - start
                source = versions[key]
                if remaining[key] >= 0:
                    append(sum(source[start:stop]))
                    continue
                prefix = list(accumulate(source, initial=0))
                indexes[key] = prefix
            append(prefix[stop] - prefix[start])
    elif kind == "recent":
        remaining = list(map(len, versions))
        for key, start, code in requests:
            last = indexes[key]
            if last is None:
                source = versions[key]
                remaining[key] -= len(source) - start
                if remaining[key] >= 0:
                    append(code in source[start:])
                    continue
                last = dict(zip(source, range(len(source)))).get
                indexes[key] = last
            append(last(code, -1) >= start)
    elif kind == "walk":
        remaining = [256 + 2 * len(v) if len(v) <= 256 else 30 * len(v)
                     for v in versions]
        for key, vertex, count in requests:
            table = indexes[key]
            if table is None:
                remaining[key] -= count
                source = versions[key]
                if remaining[key] >= 0:
                    for _ in range(count):
                        vertex = source[vertex]
                    append(vertex)
                    continue
                table = _digits(source)
                indexes[key] = table
            low, high = table
            append(high[count >> 4][low[count & 15][vertex]])
    else:
        raise ValueError(kind)
    return tuple(answers)
