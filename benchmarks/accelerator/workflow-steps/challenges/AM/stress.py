"""Eight weighted walks with a single tail feeding a short cycle."""


def _case(label, tail, ring, requests, layout):
    # Construct in travel order, then give the states potentially unrelated
    # numeric identifiers. The answers never need to follow successor links.
    length, period = len(tail), len(ring)
    n = length + period
    if layout == 'forward':
        ids = tuple(range(n))
    elif layout == 'reverse':
        ids = tuple(reversed(range(n)))
    elif layout == 'interleave':
        ids = tuple(range(0, n, 2)) + tuple(range(1, n, 2))
    elif layout == 'fold':
        ids = tuple(i//2 if i % 2 else n - 1 - i//2 for i in range(n))
    elif layout == 'ring first':
        ids = tuple(range(period, n)) + tuple(range(period))
    else:
        raise ValueError(layout)

    nxt, cost = [0]*n, [0]*n
    charges = tail + ring
    for j, state in enumerate(ids):
        nxt[state] = ids[j+1] if j+1 < n else ids[length]
        cost[state] = charges[j]

    cumulative = [0]
    for charge in tail:
        cumulative.append(cumulative[-1] + charge)
    lap = sum(ring)
    doubled = ring + ring
    queries, answers = [], []
    for start, steps in requests:
        queries.append((ids[start], steps))
        position = start
        total = 0
        if start < length:
            used = min(length - start, steps)
            position += used
            total = cumulative[position] - cumulative[start]
            steps -= used
        if steps:
            phase = position - length
            turns, rest = divmod(steps, period)
            total += turns * lap + sum(doubled[phase:phase+rest])
            position = length + (phase + rest) % period
        answers.append((ids[position], total))
    return label, tuple(nxt), tuple(cost), tuple(queries), tuple(answers)


def cases():
    huge = 10**15
    limit = 1000000
    examples = []

    # Distinct charges on the final tail edge and the first cyclic edge.
    length = 4096
    tail = tuple(2*i - 4095 for i in range(length-1)) + (-123456,)
    queries = [(0, k) for k in (length, 0, length-1, length+1, length+2,
                               length+3, length+4, huge, 1, huge-1, length)]
    examples.append(_case('entry fence', tail, (limit, -limit, 17), queries, 'forward'))

    # Both three steps and five steps can sum to zero at the cycle entry.
    length = 3073
    tail = (limit, -limit) * (length//2) + (limit,)
    queries = [(s, k) for s in (length, 0, length+2, length-1, length+4)
               for k in (0, 3, 5, 6, huge-5, huge)]
    examples.append(_case('zero lap', tail, (800000, -17, -799983, 31, -31),
                          queries, 'reverse'))

    # At twice the tail length, the negative fixed point cancels the tail.
    length = 5999
    queries = [(0, k) for k in (huge, 2*length-1, 2*length, 2*length+1, length, 0)]
    queries += [(length, huge), (length-1, 1), (length-1, 2), (0, huge)]
    examples.append(_case('negative fixed point', (limit,)*length, (-limit,),
                          queries, 'interleave'))

    length = 4095
    tail = (67,) + (0,)*(length-2) + (-81,)
    queries = [(s, k) for s in (length+1, length-1, length, 0, 7)
               for k in (1, huge, huge-1, 2, 3, length, length+1)]
    examples.append(_case('alternating charges', tail, (limit, 1-limit), queries, 'fold'))

    # The entry has state ID zero. Every phase wraps at a different step.
    length = 4993
    ring = (limit, 990000, 975000, -60000, 750000, 910111, 840001)
    tail = tuple(-500000 + 111*i for i in range(length))
    queries = [(length+j, k) for j in range(7) for k in (huge, 1, 7, 8, huge-1, 0)]
    queries += [(0, k) for k in (length-1, length, length+7, huge, huge-7)]
    examples.append(_case('entry at zero', tail, ring, queries, 'ring first'))

    # First see a short suffix. Extend it several times and then revisit
    # interior starts in an order different from the numeric state order.
    length = 5000
    tail = tuple((i-2500) * (1 if i % 3 else -2) for i in range(length))
    starts = (4980, 4850, 4037, 2999, 1024, 127, 0, 3137)
    queries = [(s, k) for s in starts for k in
               (length-s-1, length-s, length-s+1, 9, length-s+4, huge, huge-13)]
    examples.append(_case('growing suffix', tail, (-91, 17, 7, -13), queries, 'fold'))

    # Equal step counts on either side of the join straddle the signed
    # 64-bit boundary because the last tail edge is one unit cheaper.
    length = 3071
    rate, boundary = 32768, 2**48
    tail = (rate,)*(length-1) + (rate-1,)
    queries = [(s, k) for s in (length-1, length, 0, length+3)
               for k in (boundary, boundary-1, boundary+1, 0, 1, huge)]
    examples.append(_case('one unit short', tail, (rate,)*4, queries, 'interleave'))

    # Tiny direct work on a large graph is a control for setup costs.
    length = 5801
    tail = tuple(7*i-500 for i in range(length))
    queries = ((19, 0), (4, 1), (length-1, 2), (890, 3), (length+2, 1), (4, 1))
    examples.append(_case('short control', tail, (3, -7, 11), queries, 'reverse'))
    return tuple(examples)
