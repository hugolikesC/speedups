"""Count overlapping matches by sweeping the requested start positions."""


def _period(word):
    """Minimum distance between occurrences that can overlap, or len(word)."""
    p = word.find(word[0], 1)
    while p >= 0:
        if word.startswith(word[p:]):
            return p
        p = word.find(word[0], p + 1)
    return len(word)


def _overlap_ranks(data, word, p, block, bounds, rank):
    """Fill prefix counts for one connected interval of possible starts."""
    m = len(word)
    stop = bounds[-1] + m - 1
    pos = data.find(word, bounds[0], stop)
    last = -p - 1
    total = 0
    for x in bounds:
        while 0 <= pos < x:
            total += 1
            # A second close match suggests a run. Check 32 more at once.
            if pos == last + p and data.startswith(block, pos + m, stop):
                pos += len(block)
                total += 32
            last = pos
            pos = data.find(word, last + p, stop)
        # Remove verified starts at or beyond x from this prefix only.
        rank[x] = total if last < x else total - 1 - (last - x) // p


def _sweep(data, word, p, group, answers):
    tail = len(word) - 1
    rank = {}
    for left, right, _ in group:
        stop = right - tail
        rank[left] = rank.get(left, 0) + 1
        rank[stop] = rank.get(stop, 0) - 1

    active = 0
    if p == len(word):
        # Include the next m - 1 bytes for starts just before the boundary.
        total = previous = 0
        for x in sorted(rank):
            if active:
                total += data.count(word, previous, x + tail)
            active += rank[x]
            rank[x] = total
            previous = x
    else:
        block = word[-p:] * 32
        bounds = []
        for x in sorted(rank):
            bounds.append(x)
            active += rank[x]
            if not active:
                _overlap_ranks(data, word, p, block, bounds, rank)
                bounds = []

    for request in group:
        left, right, _ = request
        answers[request] = rank[right - tail] - rank[left]


def solve(data, requests):
    answers = dict.fromkeys(requests, 0)
    groups = {}
    for request in answers:
        left, right, word = request
        if right - left == len(word):
            answers[request] = int(data.startswith(word, left))
        elif right - left > len(word):
            groups.setdefault(word, []).append(request)

    for word, group in groups.items():
        m = len(word)
        if len(group) == 1:
            left, right, _ = group[0]
            if m == 1:
                answers[group[0]] = data.count(word, left, right)
                continue
            span = right - left
        else:
            left, right = 0, len(data)
            span = sum(r - l for l, r, _ in group)

        # A sparse word may need no boundary table at all.
        if span >= right - left:
            first = data.find(word, left, right)
            if first < 0:
                continue
            if data.find(word, first + 1, right) < 0:
                for request in group:
                    l, r, _ = request
                    answers[request] = int(l <= first and first + m <= r)
                continue

        p = _period(word)
        if p == m and (len(group) <= 2 or span <= 128 * len(group)):
            for request in group:
                l, r, _ = request
                answers[request] = data.count(word, l, r)
        else:
            _sweep(data, word, p, group, answers)

    return tuple(map(answers.__getitem__, requests))
