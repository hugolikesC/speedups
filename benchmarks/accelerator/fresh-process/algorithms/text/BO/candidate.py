"""Count overlapping byte words in half-open ranges."""

from bisect import bisect_left


def _starts(data, word, lo, stop):
    """Find every start in [lo, stop), including matches inside earlier ones."""
    found = []
    find = data.find
    end = stop + len(word) - 1
    pos = find(word, lo, end)
    while pos >= 0:
        found.append(pos)
        pos = find(word, pos + 1, end)
    return found


def _answer(starts, windows, out):
    if starts:
        for i, lo, stop in windows:
            out[i] = bisect_left(starts, stop) - bisect_left(starts, lo)


def _scan(data, word, windows, volume, out):
    pad = len(word) - 1
    # A second overlapping match would repeat the first byte inside the word.
    if volume <= 4 * len(data) and word.count(word[0]) == 1:
        for i, lo, stop in windows:
            out[i] = data.count(word, lo, stop + pad)
        return

    if len(windows) > 1:
        lo = min(a for _, a, _ in windows)
        stop = max(b for _, _, b in windows)
        if volume > stop - lo:
            _answer(_starts(data, word, lo, stop), windows, out)
            return

    find = data.find
    for i, lo, stop in windows:
        end = stop + pad
        pos = find(word, lo, end)
        total = 0
        while pos >= 0:
            total += 1
            pos = find(word, pos + 1, end)
        out[i] = total


def _layer(data, width, jobs, out):
    """Resolve one anchor width and pass crowded groups to a wider index."""
    # Collect positions only for requested prefixes and suffixes.
    index = {}
    for word in jobs:
        index[word[:width]] = []
        if len(word) > width:
            index[word[-width:]] = []
    lookup = index.get
    for pos in range(len(data) - width + 1):
        bucket = lookup(data[pos:pos + width])
        if bucket is not None:
            bucket.append(pos)

    # Each group shares a word length, direction and anchor.
    groups = {}
    for word, (windows, _) in jobs.items():
        length = len(word)
        if length == width:
            _answer(index[word], windows, out)
            continue
        left = index[word[:width]]
        right = index[word[-width:]]
        if not left or not right:
            continue
        if len(left) <= len(right):
            candidates, offset = left, 0
        else:
            candidates, offset = right, length - width
        if len(candidates) == 1:
            start = candidates[0] - offset
            if start >= 0 and data.startswith(word, start):
                for i, lo, stop in windows:
                    out[i] = int(lo <= start < stop)
            continue
        anchor = word[offset:offset + width]
        groups.setdefault((length, offset, anchor), []).append(word)

    # Count prospective visits per group, even when many words share a list.
    # If common anchors dominate, try longer ones in a single fresh pass.
    wider = 2 * width
    visits = sum(len(index[a]) for m, _, a in groups if m >= wider)
    pending = {}
    for (length, offset, anchor), words in groups.items():
        if visits > 2 * len(data) and length >= wider:
            for word in words:
                pending[word] = jobs[word]
            continue
        matches = {word: [] for word in words}
        lookup = matches.get
        last = len(data) - length
        for pos in index[anchor]:
            start = pos - offset
            if 0 <= start <= last:
                bucket = lookup(data[start:start + length])
                if bucket is not None:
                    bucket.append(start)
        for word, starts in matches.items():
            _answer(starts, jobs[word][0], out)
    return pending


def _periodic(data, period, groups, out):
    for word, windows in groups.items():
        starts = _starts(data, word, 0, period)
        if not starts:
            continue
        if len(starts) == period:
            for i, lo, stop in windows:
                out[i] = stop - lo
            continue
        for i, lo, stop in windows:
            a, x = divmod(lo, period)
            b, y = divmod(stop, period)
            out[i] = ((b - a) * len(starts) + bisect_left(starts, y)
                      - bisect_left(starts, x))


def _batch(data, requests):
    out = [0] * len(requests)
    groups = {}
    for i, (lo, end, word) in enumerate(requests):
        # The exclusive stop is in start positions, not source bytes.
        stop = end - len(word) + 1
        if stop == lo + 1:
            out[i] = int(data.startswith(word, lo))
        elif lo < stop:
            groups.setdefault(word, []).append((i, lo, stop))
    if not groups:
        return tuple(out)

    # One verified period suffices even for words crossing several cycles.
    n = len(data)
    if n >= 128:
        period = data.find(data[:64], 1, 128)
        if period > 0 and data.startswith(memoryview(data)[:-period], period):
            _periodic(data, period, groups, out)
            return tuple(out)

    by_width = {}
    for word, windows in groups.items():
        if len(windows) == 1:
            _, a, b = windows[0]
            volume = b - a
        else:
            volume = sum(b - a for _, a, b in windows)
        if volume <= 64:
            _scan(data, word, windows, volume, out)
        else:
            width = min(4, len(word))
            by_width.setdefault(width, {})[word] = (windows, volume)

    for width, jobs in by_width.items():
        # Each repeated word can instead share one search of the full text.
        if sum(min(n, volume) for _, volume in jobs.values()) >= 128 * n:
            while jobs:
                jobs = _layer(data, width, jobs, out)
                width *= 2
        else:
            for word, (windows, volume) in jobs.items():
                _scan(data, word, windows, volume, out)
    return tuple(out)


def solve(data, requests):
    """Count complete, possibly overlapping matches in the requested slices."""
    if not requests:
        return ()
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        lo, end, word = first
        if word.count(word[0]) == 1:
            return (data.count(word, lo, end),) * len(requests)
        return _batch(data, (first,)) * len(requests)
    return _batch(data, requests)
