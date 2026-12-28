"""First-job ranking with a prefix cutoff and exact score classes."""


class _Memo(dict):
    """Use only on streams showing repetition. Keep the table job-local."""

    def __init__(self, compute):
        self.compute = compute

    def __missing__(self, key):
        if len(self) >= 4096:
            self.clear()
        result = self[key] = self.compute(key)
        return result


def _repeats(seq):
    # Sample roughly a square root of the positions, capped for long batches.
    width = min(64, 1 << ((len(seq).bit_length() + 1) // 2))
    return len(set(seq[:width])) <= width - 2


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 64 and values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    if n < 64 or 4 * k >= n:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # Establish a cutoff using roughly sqrt(n*k) actual positions.
    width = 1 << ((n * k).bit_length() // 2)
    leaders = sorted(range(width), key=values.__getitem__, reverse=True)[:k]
    floor = values[leaders[-1]]
    if values[leaders[0]] == floor and max(values) == floor:
        return tuple(leaders)

    # Any later tie at the cutoff loses to all k leaders.
    extra = [i for i in range(width, n) if values[i] > floor]
    if not extra:
        return tuple(leaders)
    leaders.extend(extra)
    leaders.sort(key=values.__getitem__, reverse=True)
    return tuple(leaders[:k])


def _class_top(raw, codes, projection, k):
    """Coalesce equal final scores before collecting any positions."""
    if len(codes) == 1:
        return tuple(range(k))
    scores = dict(zip(codes, map(projection.__getitem__, codes)))
    groups = {s: [] for s in scores.values()}
    if len(groups) == 1:
        return tuple(range(k))
    best = max(groups)
    if k <= 32 and k * len(codes) <= len(raw):
        winners = [x for x in codes if scores[x] == best]
        if len(winners) == 1:
            places = []
            start = 0
            for _ in range(k):
                try:
                    i = raw.index(winners[0], start)
                except ValueError:
                    break
                places.append(i)
                start = i + 1
            else:
                return tuple(places)

    # Each raw code points directly at its final-score list. Ties interleave.
    buckets = {x: groups[s] for x, s in scores.items()}
    first = groups[best]
    for i, x in enumerate(raw):
        buckets[x].append(i)
        if len(first) == k:
            return tuple(first)
    places = []
    for s in sorted(groups, reverse=True):
        places.extend(groups[s][:k - len(places)])
        if len(places) == k:
            break
    return tuple(places)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if initial:
        fields = dict(initial)

        def compute(item):
            return score(item, fields.__getitem__)
    else:
        compute = score

    source = projection = previous = previous_raw = previous_values = None
    replies = []
    for changes, items in frames:
        changed = False
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
        if changed:
            source = None
        if not changed and items == previous:
            replies.append(replies[-1])
            continue
        old, previous = previous, items
        n = len(items)
        overlap = (n >= 64 and not changed and previous_values is not None and
                   (old[:8] == items[:8] or old[-8:] == items[-8:]))
        if n < 64:
            values = tuple(map(post, map(compute, items)))
            previous_raw = None
        elif overlap or _repeats(items):
            if source is None:
                source = _Memo(lambda x: post(compute(x)))
                if overlap and len(old) <= 2048:
                    source.update(zip(old, previous_values))
            values = tuple(map(source.__getitem__, items))
            previous_raw = None
        else:
            raw = tuple(map(compute, items))
            if raw == previous_raw:
                replies.append(replies[-1])
                continue
            previous_raw = raw
            if _repeats(raw):
                if projection is None:
                    projection = _Memo(post)
                if k and n <= 4096:
                    codes = dict.fromkeys(raw)
                    if len(codes) <= 64:
                        previous_values = None
                        replies.append(_class_top(raw, codes, projection, k))
                        continue
                values = tuple(map(projection.__getitem__, raw))
            else:
                values = tuple(map(post, raw))
        if k and values == previous_values:
            replies.append(replies[-1])
        else:
            replies.append(_top(values, k) if k else values)
        previous_values = values
    return tuple(replies)
