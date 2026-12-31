"""Preview elevator display clips and total their timing drift in microseconds."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200_000 and 0 <= m <= 200_000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid preview dimensions")

    # Fixed integer draws make the catalogue reproducible across Python builds.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(count):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * count) >> 64

    nxt = [0] * n
    cost = [0] * n
    plans = []
    base = 0
    while base < n:
        # A preset fixes a building height and a destination. Every other
        # floor has a door-closing cue and a moving floor-number cue.
        kind = draw(12)
        if kind < 6:
            floors = 3 + draw(7)
        elif kind < 11:
            floors = 10 + draw(20)
        else:
            floors = 30 + draw(51)
        origins = floors - 1
        pages = 1 + draw(3) + draw(3)
        left = n - base
        if left <= 2 * origins + pages + 2:
            # Complete the final preset with whole cue pairs. A catalogue
            # of one or two states can contain just a landing display.
            origins = min(origins, max(1, (left - pages) // 2)) if left >= 3 else 0
            pages = left - 2 * origins

        target = 0 if draw(3) == 0 else draw(origins + 1)
        usual = 0 if target else max(0, origins - 1)
        landing = base + 2 * origins
        cruise = 12 + draw(7)
        door = 30 + draw(10)
        for rank in range(origins):
            # Origins are stored in floor order with the target omitted.
            floor = rank if rank < target else rank + 1
            close = base + 2 * rank
            moving = close + 1
            nxt[close] = moving
            close_frames = door + (4 if floor == 0 else 0)
            cost[close] = (close_frames - 25) * 40_000

            direction = 1 if floor < target else -1
            arriving = floor + direction == target
            nxt[moving] = landing if arriving else moving + 2 * direction
            frames = cruise + draw(3) - 1
            if floor == 0 or floor + direction == 0:
                frames += 4
            if arriving:
                frames += 8 + draw(5)
            cost[moving] = (frames - 25) * 40_000

        # Some showroom panels replay a demonstration ride. Others stay
        # on a repeating directory of the selected floor.
        end = landing + pages
        for pos in range(landing, end):
            frames = 27 + draw(8) if pos == landing else 19 + draw(11)
            cost[pos] = (frames - 25) * 40_000
            nxt[pos] = pos + 1
        nxt[end - 1] = base + 2 * usual if origins and draw(5) < 2 else landing
        plans.append((base, origins, pages, usual))
        base = end

    # An editor usually previews several points in one preset before
    # selecting a different destination. Draw all starts before lengths.
    starts = []
    for i in range(m):
        if i == 0 or draw(3) == 0:
            base, origins, pages, usual = plans[draw(len(plans))]
        cue = draw(20)
        if not origins or cue >= 17:
            start = base + 2 * origins + draw(pages)
        else:
            rank = usual if draw(5) < 2 else draw(origins)
            start = base + 2 * rank + int(cue >= 12)
        starts.append(start)

    low = horizon // 2
    width = horizon - low + 1
    queries = tuple(
        (start, horizon if i == 0 else low + draw(width))
        for i, start in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    answers = []
    for x, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        answers.append((x, total))
    return tuple(answers)
