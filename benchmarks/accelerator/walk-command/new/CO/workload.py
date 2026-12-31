"""Estimate line wrapping penalties for caption previews on looping clips."""


def _numbers(seed):
    """Produce a reproducible stream of 56-bit samples using integer arithmetic."""
    state = seed & ((1 << 64) - 1)
    while True:
        state = (2862933555777941757 * state + 3037000493) & ((1 << 64) - 1)
        yield state >> 8


def _wrap(nxt, cost, words, width, after):
    """Append all possible first lines of a phrase with one moving right edge."""
    first = len(nxt)
    end = 0
    occupied = 0
    for word in words:
        # Occupancy includes a trailing space, used only if another word fits.
        while end < len(words) and occupied + words[end] <= width:
            occupied += words[end] + 1
            end += 1
        gap = width + 1 - occupied
        if end == len(words):
            nxt.append(after)
            cost.append(gap * gap // 4)
        else:
            nxt.append(first + end)
            cost.append(gap * gap + (64 if end + 1 == len(words) else 0))
        occupied -= word + 1


def generate(seed, n, m, horizon):
    samples = _numbers(seed)
    widths = (28, 32, 32, 36, 36, 40, 42)
    lengths = (1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 6, 6, 7, 8, 9, 11, 14)
    nxt, cost, phrases = [], [], []
    while len(nxt) < n:
        clip = len(nxt)
        size = 52 + next(samples) % 191 + next(samples) % 127
        if next(samples) % 8 == 0:
            size *= 4
        stop = clip + size
        if n - stop < 25:
            stop = n
        width = widths[next(samples) % len(widths)]
        while len(nxt) < stop:
            start = len(nxt)
            count = 2 + next(samples) % 10 + next(samples) % 9
            end = min(start + count, stop)
            phrases.append((start, end))
            words = [lengths[next(samples) % len(lengths)] for _ in range(end - start)]
            words[-1] += 1  # final punctuation
            _wrap(nxt, cost, words, width, clip if end == stop else end)

    # Nearby bookmarks model an editor advancing through the transcript.
    queries = []
    low = horizon // 2
    for index in range(m):
        if index == 0 or next(samples) % 4 == 0:
            bookmark = next(samples) % len(phrases)
        else:
            bookmark = (bookmark + next(samples) % 3) % len(phrases)
        start, end = phrases[bookmark]
        if next(samples) % 5 < 2:
            start += next(samples) % (end - start)
        steps = horizon
        if index:
            # One sample per preview keeps later bookmarks independent of the limit.
            steps = low + ((next(samples) * (horizon - low + 1)) >> 56)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[start]
            start = nxt[start]
        answers.append((start, total))
    return tuple(answers)
