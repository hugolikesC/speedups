"""Simulated museum guide previews with a one-minute cue sheet."""


def _draws(seed):
    """Use the high 56 bits of a fixed integer recurrence on every platform."""
    mask = (1 << 64) - 1
    state = seed & mask
    while True:
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        yield state >> 8


def generate(seed, n, m, horizon):
    draws = _draws(seed)
    nxt = [0] * n
    cost = [0] * n
    entrances = []
    highlights = []
    first = 0
    while first < n:
        size = min(n - first, 36 + next(draws) % 85)
        if n - first - size < 12:
            size = n - first
        # Catalogue numbers follow acquisition order, unrelated to playback.
        clips = list(range(first, first + size))
        for i in range(size - 1, 0, -1):
            j = next(draws) % (i + 1)
            clips[i], clips[j] = clips[j], clips[i]

        ring = min(size, 5 + next(draws) % max(1, size // 3))
        highlights.append(clips[0])
        entrances.append(clips[ring] if ring < size else clips[0])
        for i in range(ring):
            clip = clips[i]
            nxt[clip] = clips[(i + 1) % ring]
            narration = 40 + next(draws) % 41
            pause = 2 + next(draws) % 7
            cost[clip] = narration + pause - 60

        # The entrance introduction feeds the first highlight. Object notes
        # can join the loop directly or share the end of an earlier trail.
        pos = ring
        while pos < size:
            end = min(size, pos + 2 + next(draws) % 7)
            if pos == ring:
                target = clips[0]
            else:
                bound = ring if next(draws) % 4 else pos
                target = clips[next(draws) % bound]
            for i in range(pos, end):
                clip = clips[i]
                nxt[clip] = clips[i + 1] if i + 1 < end else target
                narration = 16 + next(draws) % 60
                pause = 2 + next(draws) % 7
                cost[clip] = narration + pause - 60
            pos = end
        first += size

    # Every request consumes the same draws regardless of its duration.
    low = horizon // 2
    span = horizon - low + 1
    queries = []
    for i in range(m):
        mode = next(draws) % 5
        choice = next(draws)
        if mode < 2:
            start = entrances[choice % len(entrances)]
        elif mode == 2:
            start = highlights[choice % len(highlights)]
        else:
            start = choice % n
        duration = next(draws)
        steps = horizon if i == 0 else low + duration % span
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for clip, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[clip]
            clip = nxt[clip]
        append((clip, drift))
    return tuple(answers)
