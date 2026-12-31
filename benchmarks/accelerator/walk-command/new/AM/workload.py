"""Logical byte traffic for a sprite animation interpreter."""


def generate(seed, n, m, horizon):
    # A local integer sequence makes the constructed programs reproducible.
    state = 1 + seed % 2147483646

    def draw(size):
        nonlocal state
        state = state * 48271 % 2147483647
        return (state - 1) * size // 2147483646

    for _ in range(4):
        draw(1)

    widths = (8, 16, 16, 24, 32, 32, 48, 64, 64, 96, 128, 192, 256)
    fields = (4, 8, 8, 8, 16, 24)
    nxt = list(range(1, n+1))
    cost = [4] * n
    clips = []
    frames = []
    pc = 0
    while pc < n:
        width = widths[draw(len(widths))]
        height = width if draw(3) else width // 2
        blend = 4 + 12 * width * height
        rest = pc
        entries = []

        # An actor owns a rest loop or a parked pose, followed by actions
        # whose final yield jumps into an earlier clip of the same actor.
        for slot in range(2 + draw(7)):
            if pc == n:
                break
            entry = pc
            clips.append(entry)
            if slot == 0:
                target = rest
            elif draw(5) < 3:
                target = rest
            else:
                target = entries[draw(len(entries))]
            entries.append(entry)
            if slot == 0 and draw(6) == 0:
                frames.append(pc)
                nxt[pc] = pc
                pc += 1
                continue

            length = 4 + draw(21) if slot == 0 else 2 + draw(11)
            for _ in range(length):
                frames.append(pc)
                # A short final frame drops updates first, then its blend.
                end = min(n, pc + 3 + draw(4))
                for j in range(pc, end-2):
                    cost[j] += 2 * fields[draw(len(fields))]
                if end-pc >= 2:
                    cost[end-2] = blend
                pc = end
                if pc == n:
                    break
            nxt[pc-1] = target

    starts = []
    for _ in range(m):
        kind = draw(10)
        if kind < 6:
            starts.append(clips[draw(len(clips))])
        elif kind < 9:
            starts.append(frames[draw(len(frames))])
        else:
            starts.append(draw(n))

    # Draw durations only after fixing every instruction and starting PC.
    lo = horizon // 2
    span = horizon - lo + 1
    queries = []
    for i, start in enumerate(starts):
        if i == 0:
            steps = horizon
        else:
            sample = (draw(1 << 28) << 28) + draw(1 << 28)
            steps = lo + ((sample * span) >> 56)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for pc, steps in queries:
        traffic = 0
        for _ in range(steps):
            traffic += cost[pc]
            pc = nxt[pc]
        answers.append((pc, traffic))
    return tuple(answers)
