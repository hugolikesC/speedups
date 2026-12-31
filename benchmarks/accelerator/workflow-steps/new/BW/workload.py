"""Compare crew labour for two ways to move scenery through a cue sheet."""


def generate(seed, n, m, horizon):
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(width):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * width) >> 64

    def move():
        pieces = 1 + draw(4)
        carry = 2 * pieces * (22 + draw(20))
        roll = 2 * (12 + draw(12) + pieces * (9 + draw(11)))
        return carry - roll

    def alignment():
        # A wheeled unit requires extra positioning work.
        return (5 + draw(10)) - 2 * (10 + draw(8))

    nxt = [0] * n
    cost = [0] * n
    openings = []
    changes = []
    pickups = []
    cursor = 0
    while cursor < n:
        opening = cursor
        openings.append(opening)
        previous = None
        for scene in range(3 + draw(10)):
            if cursor == n:
                break
            start = cursor
            changes.append(start)
            if previous is not None:
                nxt[previous] = start
            # Clear the previous set, place the incoming units and align.
            end = min(n, start + 3 + draw(7))
            for cue in range(start, end - 1):
                nxt[cue] = cue + 1
                cost[cue] = move()
            previous = end - 1
            cost[previous] = alignment() if previous > start else move()
            cursor = end

            # Rehearsals can start from several storage layouts. Their
            # preparation lists share a staging check and bypass clearance.
            if cursor < n and (scene == 0 or draw(3) != 0):
                staging = cursor
                nxt[staging] = start + 1
                cost[staging] = alignment()
                cursor += 1
                pickups.append(staging)
                for _ in range(1 + draw(3)):
                    if cursor == n:
                        break
                    pickups.append(cursor)
                    end = min(n, cursor + 1 + draw(4))
                    for cue in range(cursor, end):
                        cost[cue] = move()
                        nxt[cue] = cue + 1 if cue + 1 < end else staging
                    cursor = end
        # The next performance starts by clearing the closing set.
        nxt[previous] = opening

    queries = []
    low = horizon // 2
    remaining = 0
    for i in range(m):
        # Price several run lengths from a common cue, then move on.
        if remaining == 0:
            kind = draw(10)
            if i == 0 or kind < 2:
                start = openings[draw(len(openings))]
            elif kind < 6:
                start = changes[draw(len(changes))]
            elif kind < 9 and pickups:
                start = pickups[draw(len(pickups))]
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
    for cue, steps in queries:
        saved = 0
        for _ in range(steps):
            saved += cost[cue]
            cue = nxt[cue]
        append((cue, saved))
    return tuple(results)
