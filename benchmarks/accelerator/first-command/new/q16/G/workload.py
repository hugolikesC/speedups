"""Cumulative climbing relative to a trail plan of 40 vertical metres per km."""


def _leg(start, middle, end):
    # Count gains on both 125 m halves, including any climb out of a dip.
    return max(middle - start, 0) + max(end - middle, 0) - 10


def generate(seed, n, m, horizon):
    state = seed & ((1 << 64) - 1)

    def draw(width):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & ((1 << 64) - 1)
        return (state * width) >> 64

    nxt = [0] * n
    cost = [0] * n
    trailheads = []
    reversible = []
    base = 0
    while base < n:
        size = 20 + draw(51) + draw(52)
        if draw(7) == 0:
            size += 80 + draw(80)
        size = min(size, n - base)
        directions = 2 if size >= 12 and draw(4) else 1
        access = size * (8 + draw(23)) // 100
        length = (size - access) // directions

        # Sample a climb and descent with a variable summit location.
        valley = 900 + draw(900)
        summit = (length * (40 + draw(21)) + 50) // 100
        rise = min(summit, length - summit) * (7 + draw(25))
        heights = [valley]
        for i in range(1, length):
            if i <= summit:
                above = rise * i // summit
            else:
                above = rise * (length - i) // (length - summit)
            heights.append(valley + above + draw(13) - 6)

        # On a two-way circuit, adjacent IDs stand for opposite directions
        # at the same marker. Both directions share the midpoint sample.
        for i, start in enumerate(heights):
            j = (i + 1) % length
            end = heights[j]
            middle = (start + end) // 2 + draw(13) - 6
            here = base + directions * i
            there = base + directions * j
            nxt[here] = there
            cost[here] = _leg(start, middle, end)
            if directions == 2:
                reversible.append(here)
                nxt[there + 1] = here + 1
                cost[there + 1] = _leg(end, middle, start)

        # Build access paths outward from the valley or a junction on an
        # earlier path. Hikers on the same approach share the onward route.
        junctions = [(base + way, valley) for way in range(directions)]
        trailheads.extend(range(base, base + directions))
        marker = base + directions * length
        while marker < base + size:
            target, high = junctions[draw(len(junctions))]
            count = min(2 + draw(9), base + size - marker)
            for k in range(count):
                low = high - (draw(25) - 6)
                middle = (low + high) // 2 + draw(11) - 5
                nxt[marker] = target
                cost[marker] = _leg(low, middle, high)
                if k == count // 2:
                    junctions.append((marker, low))
                target, high = marker, low
                marker += 1
            trailheads.append(target)
        base += size

    # Paired forecasts compare travel in both directions over equal distances.
    shortest = horizon // 2
    queries = []
    while len(queries) < m:
        steps = horizon if not queries else shortest + draw(horizon - shortest + 1)
        mode = draw(10)
        if mode < 3 and reversible and len(queries) + 1 < m:
            marker = reversible[draw(len(reversible))]
            queries.append((marker, steps))
            queries.append((marker + 1, steps))
        elif mode < 7:
            queries.append((trailheads[draw(len(trailheads))], steps))
        else:
            queries.append((draw(n), steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for marker, steps in queries:
        excess = 0
        for _ in range(steps):
            excess += cost[marker]
            marker = nxt[marker]
        answers.append((marker, excess))
    return tuple(answers)
