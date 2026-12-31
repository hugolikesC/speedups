"""Signed spark forecasts for the fictional board game Lantern Narrows."""

from math import isqrt


def generate(seed, n, m, horizon):
    if any(type(v) is not int for v in (seed, n, m, horizon)):
        raise TypeError("integer settings required")
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("board or forecast outside supported range")

    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return (state * limit) >> 64

    width = isqrt(n)
    heading = 1 if draw(2) else -1
    rewards = (0, 0, 0, 2, 2, 2, 2, 5)
    nxt, cost, crossings = [], [], []
    for left in range(0, n, width):
        right = min(n, left + width)
        bend = right - 1 if heading == 1 else left
        fog = int(draw(4) == 0)
        gap = 7 + draw(11)
        gate = left + draw(gap)
        for square in range(left, right):
            if square == bend or square == gate:
                crossings.append(square)
                if square == gate:
                    gate += gap
                # Cross in the marked column. The last row can be short.
                if square >= width and (square + width >= n or draw(5) < 2):
                    target = square - width
                elif square + width < n:
                    target = square + width
                else:
                    target = square  # Single-beacon board
                fare = 3
            else:
                target = square + heading
                fare = 1
            nxt.append(target)
            cost.append(rewards[draw(len(rewards))] - fare - fog)
        heading = -heading

    # Players compare sail lengths at a crossing or their current square.
    # A draw consumes one state update even when there is only one length.
    queries = []
    remaining = 0
    low = horizon // 2
    for i in range(m):
        if remaining == 0:
            if draw(5) < 2:
                start = crossings[draw(len(crossings))]
            else:
                start = draw(n)
            remaining = 1 + draw(4)
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
        remaining -= 1
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    results = []
    append = results.append
    for square, steps in queries:
        sparks = 0
        for _ in range(steps):
            sparks += cost[square]
            square = nxt[square]
        append((square, sparks))
    return tuple(results)
