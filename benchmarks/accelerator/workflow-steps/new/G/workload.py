"""Net feed and next instruction for a programmable reinforced seam."""


def generate(seed, n, m, horizon):
    """Lay out independent stitch programmes and requests from saved positions."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("outside the stitch workload limits")

    # This recurrence uses only integer operations. Each draw consumes one
    # word regardless of the requested bound, including a bound of one.
    word = (seed * 65537 + 89) % 2147483646 + 1

    def draw(bound):
        nonlocal word
        word = word * 48271 % 2147483647
        return word * bound // 2147483647

    nxt = [0] * n
    cost = [0] * n
    launches, sections = [], []
    base = 0
    if n < 3:
        # A plain running stitch tape has no room for three passes.
        launches.append(0)
        sections.append(0)
        for i in range(n):
            nxt[i] = (i + 1) % n
            cost[i] = 16 + draw(15)
        base = n

    while base < n:
        # Short repeats predominate. Some decorative bands use a long repeat.
        capacity = 360 + draw(1201) if draw(5) == 0 else 24 + draw(217)
        size = min(capacity, n - base)
        if n - base - size < 3:
            size = n - base
        end = base + size
        allowance = draw(1 + min(48, size // 4))
        intervals = (size - allowance) // 3
        leader = base + 3 * intervals
        pitch = 17 + draw(15)

        # Each interval has three consecutive instruction addresses for
        # outward, reverse and finishing stitches, executed in pass order.
        first = base
        while first < leader:
            sections.append(first)
            after = min(leader, first + 3 * (2 + draw(7)))
            for f in range(first, after, 3):
                feed = pitch + draw(5) - 2
                cost[f], cost[f+1], cost[f+2] = feed, -feed, feed
                nxt[f] = f+3 if f+3 < after else f+1
                nxt[f+1] = f-2 if f > first else f+2
                if f+3 < after:
                    nxt[f+2] = f+5
                else:
                    nxt[f+2] = after if after < leader else base
            first = after

        # The optional single-pass leader is stored after the repeat but
        # stitched only at startup, before entering its first section.
        launches.append(leader if leader < end else base)
        for address in range(leader, end):
            cost[address] = 10 + draw(9)
            nxt[address] = address + 1 if address + 1 < end else base
        base = end

    low = horizon // 2
    jobs = []
    for index in range(m):
        choice = draw(5)
        if choice == 0:
            start = launches[draw(len(launches))]
        elif choice <= 2:
            start = sections[draw(len(sections))]
        else:
            start = draw(n)
        count = horizon if index == 0 else low + draw(horizon - low + 1)
        jobs.append((start, count))
    return tuple(nxt), tuple(cost), tuple(jobs)


def direct(nxt, cost, queries):
    """Execute the specified number of needle moves for each request."""
    results = []
    append = results.append
    for pc, moves in queries:
        feed = 0
        for _ in range(moves):
            feed += cost[pc]
            pc = nxt[pc]
        append((pc, feed))
    return tuple(results)
