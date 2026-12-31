"""Preview image placements and LED energy budgets on digital billboards."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid placement count, preview count or horizon")

    # A fixed integer recurrence keeps the script independent of the host.
    modulus = 2147483647
    state = (seed * 48611 + 73139) % (modulus - 1) + 1

    def draw(count):
        nonlocal state
        state = state * 48271 % modulus
        return state * count // modulus

    def energy(level, watts, target):
        # A widescreen panel can display a full bleed image, a fitted
        # landscape image or a square. Black margins contribute no light.
        area = (100, 100, 100, 75, 56)[draw(5)]
        lit = (level * area + 50) // 100
        return 10 * watts * (lit - target)

    # Record IDs follow image ingestion, independent of playout order.
    ids = list(range(n))
    for end in range(n - 1, 0, -1):
        other = draw(end + 1)
        ids[end], ids[other] = ids[other], ids[end]

    nxt = [0] * n
    cost = [0] * n
    rotations = []
    specials = []
    cursor = 0
    while cursor < n:
        # Each bank of screens has one regular rotation. Most last
        # one or two minutes, with longer programs at some venues.
        watts = 20 + draw(101)
        target = 36 + draw(15)
        length = 6 + draw(7) if draw(7) else 18 + draw(19)
        size = min(length, n - cursor)
        first = cursor
        rotations.append(ids[first])
        for offset in range(size):
            slot = ids[first + offset]
            nxt[slot] = ids[first + (offset + 1) % size]
            cost[slot] = energy(10 + draw(43) + draw(43), watts, target)
        cursor += size

        # A temporary promotion can resume the rotation at a booked
        # position or lead into another already scheduled promotion.
        local = []
        for _ in range(draw(3) + draw(3)):
            if cursor == n:
                break
            if local and draw(3) == 0:
                resume = local[draw(len(local))]
            else:
                resume = ids[first + draw(size)]
            local.append(ids[cursor])
            specials.append(ids[cursor])
            duration = 1 + draw(6) if draw(6) else 12 + draw(79)
            end = min(n, cursor + duration)
            palette = 20 + draw(61)
            while cursor < end:
                slot = ids[cursor]
                cursor += 1
                nxt[slot] = ids[cursor] if cursor < end else resume
                cost[slot] = energy(palette + draw(21) - 10, watts, target)

    # Synchronized players may request the same starting image. Finish
    # selecting all starts before any preview duration is sampled.
    starts = []
    while len(starts) < m:
        mode = draw(10)
        if mode < 4 and specials:
            slot = specials[draw(len(specials))]
        elif mode < 6:
            slot = rotations[draw(len(rotations))]
        else:
            slot = draw(n)
        copies = 1 if draw(4) else 2 + draw(4)
        starts.extend([slot] * min(copies, m - len(starts)))

    low = horizon // 2
    width = horizon - low + 1
    queries = tuple((slot, horizon if i == 0 else low + draw(width))
                    for i, slot in enumerate(starts))
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    answers = []
    for slot, steps in queries:
        joules = 0
        for _ in range(steps):
            joules += cost[slot]
            slot = nxt[slot]
        answers.append((slot, joules))
    return tuple(answers)
