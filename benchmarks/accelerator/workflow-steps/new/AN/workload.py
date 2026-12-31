"""Elapsed display time and the next card on theatre intermission signs."""


def generate(seed, n, m, horizon):
    """Compile synthetic venue playlists and requests without playing them."""
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(size):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * size) >> 64

    links = []
    durations = []
    openings = []

    def block(count, target, fewest, most):
        # Shared closing cards are entered first in the signage catalog.
        # A block with no later destination repeats until the operator cuts.
        start = len(links)
        stop = min(n, start + count)
        openings.append(start)
        links.extend(range(start + 1, stop))
        links.append(start if target is None else target)
        for _ in range(start, stop):
            words = fewest + pick(most - fewest + 1)
            fade = 250 * pick(4)
            durations.append(2000 + 400 * words + fade)
        return start

    while len(links) < n:
        notices = block(3 + pick(10), None, 6, 22)
        if len(links) == n:
            break
        venue = block(5 + pick(24), notices, 12, 32)
        for _ in range(2 + pick(6)):
            if len(links) == n:
                break
            production = block(3 + pick(12), venue, 10, 28)
            for _ in range(1 + pick(5)):
                if len(links) == n:
                    break
                block(1 + pick(5), production, 4, 18)

    # Most previews begin at a playlist boundary. An interrupted preview
    # can resume on any card. A duration draw always consumes one word.
    requests = []
    lower = horizon // 2
    for i in range(m):
        start = openings[pick(len(openings))] if pick(5) < 3 else pick(n)
        count = horizon if i == 0 else lower + pick(horizon - lower + 1)
        requests.append((start, count))
    return tuple(links), tuple(durations), tuple(requests)


def direct(nxt, cost, queries):
    results = []
    for card, count in queries:
        elapsed = 0
        for _ in range(count):
            elapsed += cost[card]
            card = nxt[card]
        results.append((card, elapsed))
    return tuple(results)
