"""Clockwork lighting cues and energy relative to a steady stage wash."""


def generate(seed, n, m, horizon):
    """Return the cue links, joule differences and rehearsal requests."""
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        # One update for every draw, even when the interval has size one.
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    nxt = [0] * n
    cost = [0] * n
    scenes = []
    first = 0
    while first < n:
        # Lay out a repeating cam track followed by its selectable entries.
        size = min(n - first, (10 + draw(39)) * (3 + draw(9)))
        end = first + size
        ring = max(1, size * (5 + draw(4)) // 10)
        direction = 1 - 2 * draw(2)
        phase = draw(ring)
        low = draw(4)
        high = 5 + draw(4)
        half = max(1, ring // 2)
        for offset in range(ring):
            angle = (offset + phase) % ring
            level = min(angle, ring - angle)
            banks = low + ((high - low) * level + half // 2) // half
            cue = first + offset
            nxt[cue] = first + (offset + direction) % ring
            cost[cue] = 5 * (banks - 4)

        # An opening strip begins at blackout, full light or a steady wash.
        # Each joins a chosen detent of the same scene's repeating track.
        entries = []
        cursor = first + ring
        strips = min(size - ring, 1 + draw(3))
        for j in range(strips):
            entries.append(cursor)
            spare = end - cursor - (strips - j)
            length = 1 + draw(spare + 1) if j + 1 < strips else end - cursor
            join = first + draw(ring)
            initial = (0, 8, 4)[j]
            final = 4 + cost[join] // 5
            for offset in range(length):
                banks = (initial * (length - offset) + final * offset + length // 2) // length
                nxt[cursor + offset] = cursor + offset + 1
                cost[cursor + offset] = 5 * (banks - 4)
            cursor += length
            nxt[cursor - 1] = join
        scenes.append((first, ring, size, entries or [first]))
        first = end

    # A rehearsal opens on a strip, then samples other cues of that scene.
    # Duration draws consume one value regardless of the requested horizon.
    requests = []
    remaining = 0
    lower = horizon // 2
    for i in range(m):
        if remaining == 0:
            first, ring, size, entries = scenes[draw(len(scenes))]
            remaining = 2 + draw(7)
            start = entries[draw(len(entries))]
        else:
            mode = draw(4)
            if mode == 0:
                start = entries[draw(len(entries))]
            elif mode == 1:
                start = first + draw(size)
            else:
                start = first + draw(ring)
        remaining -= 1
        steps = horizon if i == 0 else lower + draw(horizon - lower + 1)
        requests.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(requests)


def direct(nxt, cost, queries):
    answers = []
    for cue, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[cue]
            cue = nxt[cue]
        answers.append((cue, total))
    return tuple(answers)
