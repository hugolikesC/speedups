"""Pleat placement and accumulated spacing error on patterned curtain tape."""


def _placements(gaps, pitch):
    """Yield the next usable pocket and the signed error in millimetres."""
    positions = []
    repeat = 0
    for gap in gaps:
        positions.append(repeat)
        repeat += gap

    # Whole repeats change neither the pocket phase nor the spacing error.
    shift = pitch % repeat
    extended = positions + [x + repeat for x in positions]
    right = 0
    for x in positions:
        target = x + shift
        while extended[right] < target:
            right += 1
        chosen = right
        if right and target - extended[right - 1] < extended[right] - target:
            chosen -= 1
        yield chosen % len(positions), extended[chosen] - target


def generate(seed, n, m, horizon):
    """Build a catalogue of tapes and independent pleat marking orders."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    nxt = []
    cost = []
    edges = []
    while len(nxt) < n:
        base = len(nxt)
        size = min(n - base, 12 + draw(29) + draw(37))
        # A pinch takes up fabric between two visible sections of heading.
        take_up = 80 + 10 * draw(8)
        face = 72 + draw(49)
        pitch = take_up + face
        grid = (8, 10, 12)[draw(3)]
        gaps = [grid] * size
        # Reinforced stitching can close a short group of adjacent pockets.
        if draw(6):
            block = draw(min(size, 12))
            while block < size:
                gaps[block] += grid * (1 + draw(3))
                block += 7 + draw(14)
        for dest, error in _placements(gaps, pitch):
            nxt.append(base + dest)
            cost.append(error)
        edges.append(base)

    # New panels often begin at the registration mark. An existing run
    # can resume at any usable pocket. Draw all starts before step counts.
    starts = [
        edges[draw(len(edges))] if draw(5) < 3 else draw(n)
        for _ in range(m)
    ]
    low = horizon // 2
    span = horizon - low + 1
    queries = tuple(
        (start, horizon if i == 0 else low + draw(span))
        for i, start in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Mark each pleat in order and report the last pocket and total drift."""
    answers = []
    append = answers.append
    for pocket, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[pocket]
            pocket = nxt[pocket]
        append((pocket, drift))
    return tuple(answers)
