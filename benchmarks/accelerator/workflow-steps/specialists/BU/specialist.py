"""Exact paper balances for contiguous pallet and repacking lists."""

from itertools import accumulate


def _sparse(nxt, cost, queries, longest):
    # A station has at most 120 regular cartons and three groups of
    # at most 12 extras. No trajectory can visit more than 156 states.
    answers = []
    previous = None
    for start, steps in queries:
        if start != previous:
            previous = start
            order = []
            sums = [0]
            seen = {}
            node = start
            while len(order) < longest and node not in seen:
                seen[node] = len(order)
                order.append(node)
                sums.append(sums[-1] + cost[node])
                node = nxt[node]
            end = len(order)
            order.append(node)
            if end < longest:
                entry = seen[node]
                period = end - entry
                gain = sums[end] - sums[entry]
        if steps <= end:
            answers.append((order[steps], sums[steps]))
        else:
            laps, tail = divmod(steps - entry, period)
            index = entry + tail
            answers.append((order[index], sums[index] + laps * gain))
    return tuple(answers)


def _lists(nxt, prefix):
    # Store a single descriptor per physical list. Every list advances by
    # one until the final carton, which returns to a smaller or equal index.
    info = []
    begin = 0
    for last, resume in enumerate(nxt):
        if resume > last:
            continue
        stop = last + 1
        if resume == begin:
            base = begin
            period = stop - base
            gain = prefix[stop] - prefix[base]
            ready, shift, credit = base, base, 0
        else:
            # Landing inside an earlier list shifts the virtual position
            # by stop-resume and bypasses the corresponding prefix slice.
            parent = info[resume]
            ready = stop + max(0, parent[2] - resume)
            shift = stop - resume + parent[3]
            credit = prefix[stop] - prefix[resume] + parent[4]
        record = stop, resume, ready, shift, credit, base, period, gain
        info.extend([record] * (stop - begin))
        begin = stop
    return info


def solve(nxt, cost, queries):
    """Answer signed area differences and return each next carton in order."""
    if not queries:
        return ()
    n, m = len(nxt), len(queries)
    # Preserve correctness if a caller reorders the planning windows.
    if queries[0][1] <= 8 or m * 64 < n:
        longest = max(steps for _, steps in queries)
        if not longest:
            return queries
        if longest <= 8:
            answers = []
            for node, steps in queries:
                total = 0
                for _ in range(steps):
                    total += cost[node]
                    node = nxt[node]
                answers.append((node, total))
            return tuple(answers)
        if m * 64 < n:
            return _sparse(nxt, cost, queries, longest)

    prefix = list(accumulate(cost, initial=0))
    info = _lists(nxt, prefix)
    answers = []
    append = answers.append
    previous = None
    for start, steps in queries:
        if start != previous:
            previous = start
            stop, resume, ready, shift, credit, base, period, gain = info[start]
            initial = prefix[start]
        target = start + steps
        if target < stop:
            end = target
            total = prefix[end] - initial
        elif target >= ready:
            laps, offset = divmod(target - shift, period)
            end = base + offset
            total = credit + laps * gain + prefix[end] - initial
        else:
            # The walk stops on a repacking list. Follow only the crossed
            # boundaries, never the individual cartons between them.
            end = target
            total = -initial
            edge, landing = stop, resume
            while end >= edge:
                end -= edge - landing
                total += prefix[edge] - prefix[landing]
                parent = info[landing]
                edge, landing = parent[0], parent[1]
            total += prefix[end]
        append((end, total))
    return tuple(answers)
