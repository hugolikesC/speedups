"""First-use scoring with stable selection from repeated integer values."""


class _Answers(dict):
    """A job-local lookup with one value per item in the current field state."""

    __slots__ = ("rate", "post")

    def __missing__(self, item):
        value = self.post(self.rate(item))
        self[item] = value
        return value


def _first(values, target, k):
    """The caller has established that at least k positions match."""
    start = 0
    result = []
    for _ in range(k):
        pos = values.index(target, start)
        result.append(pos)
        start = pos + 1
    return tuple(result)


def _sort(values, k):
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if 4 * k <= len(values):
        # Different items can share the same winning score.
        peak = max(values)
        if values.count(peak) >= k:
            return _first(values, peak, k)
    return _sort(values, k)


def _single(rate, post, k, items):
    """Use first encounter order to avoid expanding repeated winners."""
    n = len(items)
    distinct = dict.fromkeys(items)
    if len(distinct) == 1:
        if k:
            return tuple(range(k))
        return (post(rate(items[0])),) * n
    if len(distinct) == n:
        values = tuple(map(post, map(rate, items)))
        return _rank(values, k) if k else values

    keys = tuple(distinct)
    levels = tuple(map(post, map(rate, keys)))
    if k:
        peak = max(levels)
        winner = keys[levels.index(peak)]
        if k == 1:
            return (items.index(winner),)
        ties = levels.count(peak)
        if ties == len(keys):
            return tuple(range(k))
        if ties == 1 and 4 * k <= n and items.count(winner) >= k:
            return _first(items, winner, k)

    # Interleave tied keys in position order before selecting.
    distinct.update(zip(keys, levels))
    values = tuple(map(distinct.__getitem__, items))
    if not k:
        return values
    return _rank(values, k) if ties > 1 else _sort(values, k)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if initial:
        fields = dict(initial)

        def rate(item):
            return score(item, fields.__getitem__)
    else:
        rate = score

    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        return (_single(rate, post, k, items),)

    answers = _Answers()
    answers.rate = rate
    answers.post = post
    lookup = answers.__getitem__
    replies = []
    previous = None
    for changes, items in frames:
        if changes:
            changed = False
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    changed = True
            if changed:
                answers.clear()
                previous = None
        if items != previous:
            if k and len(items) == 1:
                reply = (0,)
            else:
                values = tuple(map(lookup, items))
                reply = _rank(values, k) if k else values
            previous = items
        replies.append(reply)
    return tuple(replies)
