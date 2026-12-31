"""Exact balances for short catch-up lists feeding regular service circuits."""


def _enter(nxt, cost, a):
    # A catch-up list has at most seven appointments. Even a start
    # midway through one must have reached its regular circuit by now.
    b = nxt[a]
    c = nxt[b]
    d = nxt[c]
    e = nxt[d]
    f = nxt[e]
    g = nxt[f]
    return nxt[g], cost[a] + cost[b] + cost[c] + cost[d] + cost[e] + cost[f] + cost[g]


def _mark_circuit(nxt, cost, records, anchor):
    route = []
    prefix = [0]
    total = 0
    x = anchor
    while True:
        records[x] = (len(route), total, route, prefix)
        route.append(x)
        total += cost[x]
        prefix.append(total)
        x = nxt[x]
        if x == anchor:
            return


def _finish_sparse(nxt, cost, pending, answers):
    # Every key is on a circuit. A single turn gathers all other
    # requests on that circuit, even when they arrive at different stops.
    while pending:
        anchor, index = pending.popitem()
        hits = [(index, 0, 0)]
        route = [anchor]
        prefix = [0]
        total = cost[anchor]
        x = nxt[anchor]
        while x != anchor:
            if x in pending:
                hits.append((pending.pop(x), len(route), total))
            route.append(x)
            prefix.append(total)
            total += cost[x]
            x = nxt[x]

        period = len(route)
        for index, rank, prior in hits:
            while index >= 0:
                previous, remaining, paid = answers[index]
                turns, end = divmod(rank + remaining, period)
                answers[index] = (route[end], paid + turns * total + prefix[end] - prior)
                index = previous


def solve(nxt, cost, queries):
    """Return each next appointment and the signed minute balance."""
    count = len(queries)
    if not count:
        return ()
    n = len(nxt)
    if n == 1:
        unit = cost[0]
        return tuple((0, steps * unit) for _, steps in queries)

    # Direct work totals at most 7*count + 3*n steps. Sparse queries
    # gather their circuit entry points before building any prefix sums.
    cutoff = min(128, 7 + 3 * n // count)
    sparse = n > 48 * count
    pending = {}
    records = None
    answers = [None] * count
    for i, query in enumerate(queries):
        start, steps = query
        if steps <= cutoff:
            if steps == 0:
                answers[i] = query
            elif steps == 1:
                answers[i] = (nxt[start], cost[start])
            else:
                x = start
                paid = 0
                for _ in range(steps):
                    paid += cost[x]
                    x = nxt[x]
                answers[i] = (x, paid)
            continue

        if sparse:
            anchor, paid = _enter(nxt, cost, start)
            answers[i] = (pending.get(anchor, -1), steps - 7, paid)
            pending[anchor] = i
            continue

        if records is None:
            records = [None] * n
        record = records[start]
        if record is None:
            anchor, paid = _enter(nxt, cost, start)
            if records[anchor] is None:
                _mark_circuit(nxt, cost, records, anchor)
            record = records[start]
            if record is None:
                # Encode the first seven steps as shifts of the anchor's
                # position and prefix. Only walks longer than seven use it.
                rank, prior, route, prefix = records[anchor]
                record = (rank - 7, prior - paid, route, prefix)
                records[start] = record

        rank, prior, route, prefix = record
        turns, end = divmod(rank + steps, len(route))
        answers[i] = (route[end], turns * prefix[-1] + prefix[end] - prior)

    if pending:
        _finish_sparse(nxt, cost, pending, answers)
    return tuple(answers)
