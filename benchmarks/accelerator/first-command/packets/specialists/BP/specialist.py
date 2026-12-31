"""One-shot calculations for rental quotes and equipment trials."""

from math import gcd


def _quotes(rigs, heads):
    if len(rigs) == 1 or len(heads) == 1:
        total = 0
        for mass, day, fee, copies in rigs:
            for limit, rate, prep, stock in heads:
                if mass <= limit:
                    total += (day + fee + rate + prep) * copies * stock
        return total

    ordered = sorted(rigs)
    size = len(ordered)
    i = units = price = total = 0
    for limit, rate, prep, stock in sorted(heads):
        while i < size and ordered[i][0] <= limit:
            _, day, fee, copies = ordered[i]
            units += copies
            price += (day + fee) * copies
            i += 1
        total += (price + (rate + prep) * units) * stock
    return total


def _carousel(state, schedule, ticks):
    if not ticks:
        return state
    periods, tail = divmod(ticks, len(schedule))
    # Consecutive writes before each rotation go to the same physical card.
    # The last phase always rotates. Save the incomplete period as well.
    packets = []
    pending = 0
    for phase, matrix in enumerate(schedule):
        if phase == tail:
            tail_turns = len(packets)
            tail_write = pending
        if matrix[0][0]:
            pending += matrix[0][-1]
        else:
            packets.append(pending + matrix[-1][-1])
            pending = 0

    size = len(state)
    turns = len(packets)
    stride = gcd(size, turns)
    cycles, remaining = divmod(periods, size // stride)
    if not cycles:
        cards = list(state)
    elif stride == 1:
        gain = sum(packets) * cycles
        cards = [value + gain for value in state]
    else:
        # Packet j visits exactly the cards congruent to j modulo stride.
        gain = [sum(packets[j::stride]) * cycles for j in range(stride)]
        cards = [value + gain[i % stride] for i, value in enumerate(state)]

    count = remaining * turns + tail_turns
    for i in range(count):
        cards[i % size] += packets[i % turns]
    front = count % size
    cards[front] += tail_write
    if front:
        return tuple(cards[front:] + cards[:front])
    return tuple(cards)


def _tour(nxt, costs, queries):
    size = len(nxt)
    if len(queries) == 1 and queries[0][1] <= 2 * size:
        at, hops = queries[0]
        total = 0
        for _ in range(hops):
            total += costs[at]
            at = nxt[at]
        return ((at, total),)

    # Only the first lead-in state lacks a predecessor. A pure loop can
    # start anywhere. Following the arrows now visits every state once.
    index = [-1] * size
    for dest in nxt:
        index[dest] = 0
    at = index.index(-1) if -1 in index else 0
    order = [0] * size
    prefix = [0]
    running = 0
    for i in range(size):
        order[i] = at
        index[at] = i
        running += costs[at]
        prefix.append(running)
        at = nxt[at]
    entry = index[at]
    period = size - entry
    lap = running - prefix[entry]

    answers = []
    for start, hops in queries:
        begin = index[start]
        end = begin + hops
        if end < size:
            charge = prefix[end] - prefix[begin]
        else:
            loops, offset = divmod(end - entry, period)
            end = entry + offset
            charge = loops * lap + prefix[end] - prefix[begin]
        answers.append((order[end], charge))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "ranges":
            n = data["n"]
            result = data["frame_mb"] * n * (n + 1) * (3 * data["lead"] + (n + 2) * data["burst"]) // 6
        elif kind == "sum":
            result = _quotes(data["rigs"], data["heads"])
        elif kind == "step":
            result = _carousel(*data)
        elif kind == "walk":
            result = _tour(*data)
        else:
            raise ValueError("unknown job kind")
        results.append(result)
    return tuple(results)
