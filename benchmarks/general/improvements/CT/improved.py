"""Batch lower envelopes on a requested integer price domain."""

from bisect import bisect_left, bisect_right
from itertools import accumulate


def _domain(fees, low, high):
    # Bound the extra slots spent avoiding sorting and per-quote binary search.
    if high - low < 4 * len(fees):
        return range(low, high + 1)
    return sorted(set(fees))


def _index(xs, x):
    if type(xs) is range:
        return x - xs.start
    return bisect_left(xs, x)


def _emit(fees, xs, lines):
    if type(xs) is range:
        low = xs.start
        answers = []
        for x in fees:
            a, b = lines[x - low]
            answers.append((a + b * x, b))
        return tuple(answers)
    quotes = {x: (a + b * x, b) for x, (a, b) in zip(xs, lines)}
    return tuple(map(quotes.__getitem__, fees))


def _support(solve, scale, fees, low, high):
    """solve(h) minimizes scale * intercept + h * slope."""
    def integer(x):
        value, units = divmod(solve(x * scale + 1), scale)
        return value - x * units, units

    left = integer(low)
    if low == high:
        a, b = left
        return ((a + b * low, b),) * len(fees)
    right = integer(high)
    if left[1] == right[1]:
        a, b = left
        return tuple((a + b * x, b) for x in fees)

    gap = left[1] - right[1]
    # When the possible number of switches is high, distinguish holes in
    # the price set even if a direct table would fit.
    xs = sorted(set(fees)) if gap * gap > len(fees) else _domain(fees, low, high)
    sparse = type(xs) is list
    n = len(xs)
    lines = [None] * n
    lines[0], lines[-1] = left, right
    # Each nonempty slice has a supporting line on each side. Project a
    # crossing outside the slice onto the nearest unresolved price.
    stack = [(1, n - 1, left, right)]
    while stack:
        i, j, left, right = stack.pop()
        while i < j:
            a, b = left
            c, d = right
            p, q = c - a, b - d
            if not q:
                lines[i:j] = [left] * (j - i)
                break
            if q > 1:
                if p <= q * xs[i]:
                    left = lines[i] = integer(xs[i])
                    i += 1
                    continue
                if p > q * xs[j - 1]:
                    j -= 1
                    right = lines[j] = integer(xs[j])
                    continue
                if q >= j - i:
                    # Many possible slopes and few prices. On consecutive
                    # prices, solve the first one on the right directly.
                    k = _index(xs, -(-p // q))
                    if xs[k] - xs[k - 1] == 1:
                        mid = lines[k] = integer(xs[k])
                        if k + 1 < j:
                            stack.append((k + 1, j, mid, right))
                        right, j = mid, k
                        continue

                # q*h = p*scale + delta. The slack times any feasible
                # unit count fits below scale, even at a rational tie.
                h, residue = divmod(p * scale, q)
                numerator, tail = divmod(q * solve(h + 1), scale)
                slope = tail // (q - residue)
                if slope != d:
                    mid = (numerator - p * slope) // q, slope
                    cut = _index(xs, -(-p // q))
                    if sparse:
                        # At the crossing no line improves the known pair by
                        # more than drop/q. A different integral slope loses
                        # at least one unit of that advantage per price unit.
                        drop = q * a + p * b - numerator
                        begin = bisect_left(xs, -(-(p - drop) // q), i, cut)
                        end = bisect_left(xs, -(-(p + drop) // q), cut, j)
                        lines[i:begin] = [left] * (begin - i)
                        lines[end:j] = [right] * (j - end)
                        i, j = begin, end
                    first = cut
                    if q * xs[first] == p:
                        lines[first] = mid
                        first += 1
                    if first < j:
                        stack.append((first, j, mid, right))
                    right, j = mid, cut
                    continue

            # Adjacent slopes or a certified crossing. Clamp to this slice.
            cut = max(i, min(j, _index(xs, -(-p // q))))
            lines[i:cut] = [left] * (cut - i)
            lines[cut:j] = [right] * (j - cut)
            break
    return _emit(fees, xs, lines)


def _route(rows, scale):
    incoming = [(row[0][0], row[0][1] * scale,
                 [(u, c * scale) for u, c in row[1:]]) for row in rows]

    def solve(h):
        costs = [0]
        for first, cost, row in incoming:
            best = costs[first] + cost
            for u, c in row:
                price = costs[u] + c
                if price < best:
                    best = price
            costs.append(best + h)
        return costs[-1]
    return solve


def _links(jobs, scale, low):
    # The same compatible prefix gives the same base solution for every fee.
    # A later job extending it must strictly improve the best such reward.
    ends = []
    links = []
    best = [low] * (len(jobs) + 1)
    for start, end, reward in jobs:
        prev = bisect_right(ends, start)
        if reward > best[prev]:
            best[prev] = reward
            ends.append(end)
            links.append((prev, reward * scale))
    return links


def _schedule(links):
    def solve(h):
        costs = [0]
        value = 0
        for prev, credit in links:
            candidate = costs[prev] + h - credit
            if candidate < value:
                value = candidate
            costs.append(value)
        return value
    return solve


def _independent(jobs, fees):
    """Recognize disjoint groups, each sharing a point internally."""
    if not jobs:
        return ((0, 0),) * len(fees)
    it = iter(jobs)
    _, end, reward = next(it)
    rewards = [reward]
    first_end = end
    barrier = None
    for start, stop, reward in it:
        if start >= end:
            barrier, first_end = end, stop
            rewards.append(reward)
        elif start >= first_end or (barrier is not None and start < barrier):
            return None
        elif reward > rewards[-1]:
            rewards[-1] = reward
        end = stop

    rewards.sort()
    prefix = list(accumulate(rewards, initial=0))
    total = prefix[-1]
    n = len(rewards)
    result = []
    for x in fees:
        i = bisect_right(rewards, x)
        count = n - i
        result.append((x * count + prefix[i] - total, count))
    return tuple(result)


def _compress(parents, costs, scale, low, high):
    """Fold fixed-sign independent-set gains into their parent exactly once."""
    base = [c * scale for c in costs]
    n = len(costs)
    units = [1] * n
    fixed, slope = sum(base), n
    lo, hi = low * scale + 1, high * scale + 1
    variable = [False] * n
    active = []
    for i in range(n - 1, -1, -1):
        a, b = base[i], units[i]
        if not variable[i]:
            lower, upper = a + b * lo, a + b * hi
            if lower <= 0 and upper <= 0:
                continue
            if lower >= 0 and upper >= 0:
                fixed -= a
                slope -= b
                if i:
                    parent = parents[i - 1]
                    base[parent] -= a
                    units[parent] -= b
                continue
        active.append(i)
        if i:
            variable[parents[i - 1]] = True
    index = {v: j for j, v in enumerate(active)}
    terms = [(base[v], units[v]) for v in active]
    links = [index[parents[v - 1]] for v in active[:-1]]
    return fixed, slope, terms, links


def _tree(fixed, slope, terms, links):
    def solve(h):
        # Complement a maximum-weight independent set.
        gain = [a + b * h for a, b in terms]
        total = fixed + slope * h
        for i, parent in enumerate(links):
            if gain[i] > 0:
                gain[parent] -= gain[i]
                total -= gain[i]
        return total - max(0, gain[-1])
    return solve


def _branches(parents, costs, fees, low, high):
    """Compile depth-two choices and clip them by one root-skipped line."""
    if min(costs) + low < 0:
        return None
    n = len(costs)
    size = [0] * n
    subtotal = [0] * n
    a, b = costs[0], 1
    c = d = 0
    events = []
    for i in range(n - 1, 0, -1):
        parent = parents[i - 1]
        if parent:
            if size[i]:
                return None
            size[parent] += 1
            subtotal[parent] += costs[i]
            continue
        c += costs[i]
        d += 1
        if not size[i]:
            continue
        extra, saving = costs[i] - subtotal[i], size[i] - 1
        if extra <= saving * low:
            a += costs[i]
            b += 1
        else:
            a += subtotal[i]
            b += size[i]
            if extra <= saving * high:
                events.append((-(-extra // saving), extra, saving))

    # The root-skipped plan (c,d) beats every selected-root alternative
    # on an intersection of half-lines, hence on one contiguous interval.
    xs = _domain(fees, low, high)
    lines = []
    start, stop = low, high + 1
    events.sort()
    events.append((stop, 0, 0))
    for x, extra, saving in events:
        if b > d:
            start = max(start, -((a - c) // (b - d)))
        elif b < d:
            stop = min(stop, -((c - a) // (d - b)))
        elif a <= c:
            stop = low
        lines.extend([(a, b)] * (_index(xs, x) - len(lines)))
        a += extra
        b -= saving
    if start < stop:
        i, j = _index(xs, start), _index(xs, stop)
        lines[i:j] = [(c, d)] * (j - i)
    return _emit(fees, xs, lines)


def improved(payload):
    kind, data, fees = payload
    if not fees:
        return ()
    if kind == "book":
        result = _independent(data, fees)
        if result is not None:
            return result
    low, high = min(fees), max(fees)
    if kind == "cover":
        parents, costs = data
        result = _branches(parents, costs, fees, low, high)
        if result is not None:
            return result
        n = len(costs)
        scale = n * n + 1
        fixed, slope, terms, links = _compress(parents, costs, scale, low, high)
        if not terms:
            base = fixed // scale
            return tuple((base + slope * x, slope) for x in fees)
        solve = _tree(fixed, slope, terms, links)
    else:
        n = len(data)
        scale = n * n + 1
        if kind == "route":
            solve = _route(data, scale)
        elif kind == "book":
            solve = _schedule(_links(data, scale, low))
        else:
            raise ValueError("unknown application")
    return _support(solve, scale, fees, low, high)
