"""Resolve pending requests as their rows arrive, keeping the input immutable."""

from itertools import pairwise


def _dependencies(rows, roots):
    # A first declaration can still be requested by an undiscovered edge.
    # Nonnegative positions are deferred, None is awaited, -1 is retired.
    states = {}
    register = states.setdefault
    source = enumerate(rows)
    batches = [roots]
    results = []
    for batch in batches:
        for name in batch:
            position = register(name, None)
            if position is None:
                # Only this key has a pending marker during the scan.
                for position, row in source:
                    if register(row[0], position) is None:
                        break
                else:
                    position = -1
            elif position == -1:
                continue
            states[name] = -1
            results.append((name, position))
            if position >= 0:
                children = rows[position][1]
                if children:
                    batches.append(children)
    return tuple(results)


def _picking(rows, orders):
    # A FIFO per requested key. Build backwards to link each order to its
    # successor. Only an order split across lots needs a mutable pick list.
    waiting = {}
    lookup = waiting.get
    out = [None] * len(orders)
    for slot in range(len(orders) - 1, -1, -1):
        sku, demand = orders[slot]
        waiting[sku] = (slot, demand, (), lookup(sku))
    if not waiting:
        return ()

    for i, (sku, stock) in enumerate(rows):
        request = lookup(sku)
        if request is None:
            continue
        while True:
            slot, demand, picks, tail = request
            # Same tie direction and residual type as min(stock, demand).
            units = demand if demand < stock else stock
            demand -= units
            if demand:
                if not picks:
                    picks = []
                picks.append((i, units))
                waiting[sku] = (slot, demand, picks, tail)
                break
            if picks:
                picks.append((i, units))
                out[slot] = (tuple(picks), demand)
            else:
                out[slot] = (((i, units),), demand)
            if tail is None:
                del waiting[sku]
                if not waiting:
                    return tuple(out)
                break
            stock -= units
            if not stock:
                waiting[sku] = tail
                break
            request = tail

    # Exhausted stock. Only the head of each remaining queue can have picks.
    for request in waiting.values():
        while request is not None:
            slot, demand, picks, request = request
            out[slot] = (tuple(picks), demand)
    return tuple(out)


def _transcript(rows, queries):
    n = len(rows)
    out = [()] * len(queries)
    starts = {}
    for slot, (start, words) in enumerate(queries):
        if words and start <= n - len(words):
            starts.setdefault(start, []).append(slot)

    if not starts:
        return tuple(out)
    # Order the start buckets by a dense traversal or sparse integer sort.
    count = len(starts)
    if n <= count * count.bit_length():
        limits = list(filter(starts.__contains__, range(n)))
    else:
        limits = sorted(starts)
    limits.append(n)
    waiting = {}
    enroll = waiting.setdefault
    take = waiting.pop
    horizon = 0
    for start, stop in pairwise(limits):
        # Any next match for a search needing L rows must occur by n - L.
        for slot in starts.pop(start):
            words = queries[slot][1]
            bound = n - len(words) + 1
            if bound > horizon:
                horizon = bound
            seq = iter(words)
            enroll(next(seq), []).append((slot, seq, []))
        for i in range(start, stop):
            if i >= horizon:
                waiting.clear()
                break
            word, timestamp = rows[i]
            batch = take(word, None)
            if batch is None:
                continue
            # Each live search has advanced by at most one on this row.
            horizon += 1
            # Detach the batch before re-enrolling repeated words. A single
            # row may advance many searches, but each at most once.
            for search in batch:
                slot, remaining, times = search
                times.append(timestamp)
                following = next(remaining, None)
                if following is None:
                    out[slot] = tuple(times)
                else:
                    enroll(following, []).append(search)
            if not waiting:
                horizon = 0
                break
    return tuple(out)


def improved(payload):
    """Return the complete immutable results for one ordered-lookup job."""
    kind, rows, queries = payload
    if kind == "dependencies":
        return _dependencies(rows, queries)
    if kind == "picking":
        return _picking(rows, queries)
    if kind == "transcript":
        return _transcript(rows, queries)
    raise ValueError("unknown job")
