"""Seek a sprite animation and recover its horizontal displacement."""


def generate(seed, n, m, horizon):
    # Scaling the same integer sequence to different horizons never changes
    # which animation or starting pose is chosen for a later preview.
    state = seed & ((1 << 64) - 1)

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    nxt = []
    cost = []
    entries = []
    while len(nxt) < n:
        # A sheet ends in a held pose, a rocking idle or a walking cycle.
        base = len(nxt)
        entries.append(base)
        mode = draw(8)
        direction = 1 if draw(2) else -1
        speed = 0 if mode < 3 else 5 + draw(16)
        period = 1 if mode == 0 else (6, 8, 10, 12, 16)[draw(5)]
        period = min(period, n - base)
        half = period // 2
        sway = 1 + draw(4)
        for phase in range(period):
            # The side-to-side offsets cancel even on a truncated last sheet.
            shift = sway if phase < half else -sway if phase >= period - half else 0
            cost.append(direction * (speed + shift))
            nxt.append(base + phase + 1 if phase + 1 < period else base)

        # Start from rest or slow down from a faster approach. The last
        # frame hands off to one of the two foot positions in the cycle.
        for variant in range(1 + draw(3)):
            first = len(nxt)
            if first == n:
                break
            entries.append(first)
            duration = min(3 + draw(10), n - first)
            incoming = 0 if speed and variant == 0 else speed + 6 + draw(20)
            target = base if variant != 1 else base + half
            for tick in range(1, duration + 1):
                motion = (incoming * (duration - tick) + speed * tick) // duration
                cost.append(direction * motion)
                nxt.append(first + tick if tick < duration else target)

    # Previews can start at a clip entry or resume at any recorded frame.
    queries = []
    lower = horizon // 2
    for index in range(m):
        start = entries[draw(len(entries))] if draw(5) < 3 else draw(n)
        steps = horizon if index == 0 else lower + draw(horizon - lower + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for frame, steps in queries:
        distance = 0
        for _ in range(steps):
            distance += cost[frame]
            frame = nxt[frame]
        answers.append((frame, distance))
    return tuple(answers)
