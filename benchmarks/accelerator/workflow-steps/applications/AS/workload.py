"""Plan line skips through a repeating, justified news display."""


def _picker(seed):
    """Return a local deterministic integer sampler with fixed word size."""
    mask = (1 << 64) - 1
    state = seed & mask

    def below(limit):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return (state * limit) >> 64

    return below


def _bulletin(seed, n):
    draw = _picker(3 * seed)
    measure = 240 + 8 * draw(11)
    word_lengths = (1, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 6, 7, 8, 9, 11, 13)
    widths = []
    bookmarks = []
    remaining = 0
    for i in range(n):
        if not remaining:
            bookmarks.append(i)
            remaining = 5 + draw(13)
            pitch = 6 + draw(3)
        letters = word_lengths[draw(len(word_lengths))]
        width = letters * pitch + draw(5) - 2
        remaining -= 1
        if not remaining or i == n - 1:
            width += 3  # punctuation at the end of a news item
        widths.append(width)
    return tuple(widths), measure, tuple(bookmarks)


def _line_table(widths, measure):
    """Find the maximal fitting line from every possible first word."""
    n = len(widths)
    nxt, cost = [], []
    right = words = ink = 0
    for left_width in widths:
        # One more word would leave exactly 'words' interword gaps.
        while ink + widths[right] + 3 * words <= measure:
            ink += widths[right]
            words += 1
            right += 1
            if right == n:
                right = 0
        nxt.append(right)
        cost.append(measure - ink - 6 * (words - 1))
        # The overlapping suffix still fits at the next start.
        ink -= left_width
        words -= 1
    return tuple(nxt), tuple(cost)


def generate(seed, n, m, horizon):
    """Return line transitions, signed pixel adjustments and skip requests."""
    widths, measure, bookmarks = _bulletin(seed, n)
    nxt, cost = _line_table(widths, measure)
    choose = _picker(3 * seed + 1)
    distance = _picker(3 * seed + 2)
    low = horizon // 2
    queries = []
    for i in range(m):
        kind = choose(10)
        if i and kind < 2:
            start = queries[-1][0]
        elif kind < 7:
            start = bookmarks[choose(len(bookmarks))]
        else:
            start = choose(n)
        steps = horizon if i == 0 else low + distance(horizon - low + 1)
        queries.append((start, steps))
    return nxt, cost, tuple(queries)


def direct(nxt, cost, queries):
    """Advance one rendered line per step, charging its starting word."""
    answers = []
    for word, lines in queries:
        adjustment = 0
        for _ in range(lines):
            adjustment += cost[word]
            word = nxt[word]
        answers.append((word, adjustment))
    return tuple(answers)
