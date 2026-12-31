"""Play blocks of animation samples and track horizontal displacement."""


def generate(seed, n, m, horizon):
    """Construct a synthetic clip library and an ordered batch of previews."""
    mask = (1 << 64) - 1
    word = (seed + 1013904223) & mask

    def choose(limit):
        # One integer update per draw, even when only one choice exists.
        nonlocal word
        word = (2862933555777941757 * word + 3037000493) & mask
        return word * limit >> 64

    nxt = list(range(1, n + 1))
    cost = [0] * n
    cues = []
    base = 0
    while base < n:
        size = 8 + choose(25)
        if choose(5) == 0:
            size += 32 + choose(96)
        if n - base - size < 6:
            size = n - base
        stop = base + size
        cues.append(base)
        mode = choose(5)
        direction = 1 if choose(2) else -1
        speed = 32 + choose(353)
        jitter = speed // 6

        if mode == 0 and size >= 2:
            # Play outward, optionally pause for one block, then retrace.
            # Reverse playback has its own directed states.
            for i in range(size // 2):
                dx = direction * (speed + choose(2 * jitter + 1) - jitter)
                cost[base + i] = dx
                cost[stop - 1 - i] = -dx
            nxt[stop - 1] = base
        elif mode == 1 and size >= 2:
            # A one-shot move eases to a stationary final pose.
            for pos in range(base, stop - 1):
                cost[pos] = direction * (speed * (stop - 1 - pos) // (size - 1))
            nxt[stop - 1] = stop - 1
        else:
            loop = base
            if mode >= 3 and size >= 6:
                # Two alternate entrances accelerate into the same stride.
                loop = base + size // 3
                alternate = base + 1 + choose(loop - base - 1)
                cues.extend((alternate, loop))
                nxt[alternate - 1] = loop
                for begin, end in ((base, alternate), (alternate, loop)):
                    for pos in range(begin, end):
                        cost[pos] = direction * (speed * (pos - begin + 1) // (end - begin + 1))
            for pos in range(loop, stop):
                cost[pos] = direction * (speed + choose(2 * jitter + 1) - jitter)
            nxt[stop - 1] = loop
        base = stop

    low = horizon // 2
    requests = []
    for i in range(m):
        start = cues[choose(len(cues))] if choose(5) < 3 else choose(n)
        steps = horizon if i == 0 else low + choose(horizon - low + 1)
        requests.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(requests)


def direct(nxt, cost, queries):
    """Return the next block and signed offset in sixteenths of a pixel."""
    result = []
    for state, count in queries:
        offset = 0
        for _ in range(count):
            offset += cost[state]
            state = nxt[state]
        result.append((state, offset))
    return tuple(result)
