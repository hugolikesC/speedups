"""Roll stock consumed by a sequence of package label jobs."""


def generate(seed, n, m, horizon):
    """Build independent print lanes and resumable one-label reprints."""
    stream = (1 + seed % 2147483646) * 16807 % 2147483647

    def pick(count):
        nonlocal stream
        stream = (16807 * stream) % 2147483647
        return stream * count // 2147483647

    nxt = [0] * n
    stock = [0] * n
    first_jobs = []
    repeat_jobs = []
    replacements = []
    lengths = (35000, 44000, 58000, 82000, 102000, 152000)
    lanes = 1 + pick(min(12, 1 + n // 72))
    width, remainder = divmod(n, lanes)
    base = 0
    for lane in range(lanes):
        size = width + (lane < remainder)
        spares = size // 7
        ordinary = size - spares
        # Job numbers follow intake order. The dispatch list uses the
        # order in which cartons will arrive at the labelling station.
        deck = list(range(base, base + ordinary))
        for i in range(ordinary - 1, 0, -1):
            j = pick(i + 1)
            deck[i], deck[j] = deck[j], deck[i]
        cycle = min(ordinary, max(2, (ordinary + 1) // 2), 4 + pick(45))
        first_jobs.append(deck[0])
        repeat_jobs.append(deck[-cycle])
        gap = (1800, 2500, 3000)[pick(3)]
        for i, job in enumerate(deck):
            following = deck[i + 1] if i + 1 < ordinary else deck[-cycle]
            nxt[job] = following
            pitch = lengths[pick(len(lengths))] + gap
            if job - base < spares:
                # Multi-face cartons have a one-copy replacement option.
                copies = 2 + pick(3)
                spare = job + ordinary
                replacements.append(spare)
                nxt[spare] = following
                stock[spare] = pitch
            else:
                copies = 1 + pick(2)
            stock[job] = copies * pitch
        base += size

    # Select all starts before sampling the requested lengths.
    starts = []
    for _ in range(m):
        kind = pick(10)
        if kind == 0 and replacements:
            starts.append(replacements[pick(len(replacements))])
        elif kind < 3:
            starts.append(first_jobs[pick(lanes)])
        elif kind < 5:
            starts.append(repeat_jobs[pick(lanes)])
        else:
            starts.append(pick(n))
    low = horizon // 2
    queries = tuple((x, horizon if i == 0 else low + pick(horizon - low + 1))
                    for i, x in enumerate(starts))
    return tuple(nxt), tuple(stock), queries


def direct(nxt, cost, queries):
    """Return the next job and the stock consumed in micrometres."""
    answers = []
    for job, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[job]
            job = nxt[job]
        answers.append((job, total))
    return tuple(answers)
