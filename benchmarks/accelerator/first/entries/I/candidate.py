"""Share pure projections inside one job, deferring the index on cold values."""


def _repeats(xs):
    n = len(xs)
    if n <= 48:
        return 4 * len(set(xs)) <= 3 * n
    # Prefix and stride witness every exact period up to n - step.
    step = 1 << (n.bit_length() // 2)
    sample = xs[:step] + xs[step::step]
    return len(set(sample)) < len(sample)


class _Post(dict):
    __slots__ = ("fn",)

    def __init__(self, post):
        self.fn = post

    def __missing__(self, x):
        y = self.fn(x)
        self[x] = y
        return y


def _first(xs, value, k):
    if k == 1:
        return (xs.index(value),)
    positions = []
    pos = -1
    for _ in range(k):
        pos = xs.index(value, pos + 1)
        positions.append(pos)
    return tuple(positions)


def _rank(values, k):
    n = len(values)
    if k == 1 or 16 * k < n:
        high = max(values)
        if k == 1 or values.count(high) >= k:
            return _first(values, high, k)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1 and len(frames[0][1]) <= 1:
        changes, items = frames[0]
        if not items:
            return ((),)
        if k:
            return ((0,),)
        if not initial:
            return ((post(score(items[0])),),)
        fields = dict(initial)
        fields.update(changes)
        return ((post(score(items[0], fields.__getitem__)),),)
    fields = dict(initial) if initial else None
    answers = []
    previous = group = prior_raw = prior_values = table = None
    indexed = False

    for changes, items in frames:
        same = items == previous
        changed = False
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
        if same and not changed:
            answers.append(answers[-1])
            continue

        previous = items
        n = len(items)
        if not n or (k and n == 1):
            answers.append((0,) if k else ())
            prior_raw = prior_values = None
            continue

        if not same:
            group = dict.fromkeys(items) if n > 1 and _repeats(items) else None
        keys = items if group is None else group
        if k and len(keys) == 1:
            answers.append(tuple(range(k)))
            prior_raw = prior_values = None
            continue
        if fields is None:
            raw = tuple(map(score, keys))
        else:
            raw = tuple(score(key, fields.__getitem__) for key in keys)

        if raw == prior_raw:
            values = prior_values
        else:
            first, last = raw[0], raw[-1]
            if first == last and raw.count(first) == len(raw):
                # Ranking a single class requires no projection.
                if k:
                    answer = tuple(range(k))
                else:
                    if table is None and len(frames) > 1:
                        table = _Post(post)
                    answer = ((post(first) if table is None else table[first]),) * n
                answers.append(answer)
                prior_raw = prior_values = None
                continue

            # The last direct pass already paid for these values. Index
            # them only on evidence of overlap with a comparable request.
            mid = len(raw) // 2
            promote = (prior_raw is not None and not indexed
                       and len(prior_raw) <= 2 * len(raw)
                       and ((len(prior_raw) == len(raw) and raw[mid] == prior_raw[mid])
                            or first in prior_raw or last in prior_raw))
            hot = table is not None and (first in table or last in table or raw[mid] in table)
            indexed = promote or hot or _repeats(raw)
            if indexed:
                if table is None:
                    table = _Post(post)
                if promote:
                    table.update(zip(prior_raw, prior_values))
                values = tuple(map(table.__getitem__, raw))
            else:
                values = tuple(map(post, raw))

        prior_raw = raw
        if same and values == prior_values:
            answers.append(answers[-1])
            continue
        prior_values = values
        if group is not None:
            # Groups are in first-occurrence order. A single winning
            # group can fill a small ranking without expanding all scores.
            if k and (k == 1 or 16 * k < n):
                peak = max(values)
                if k == 1 or values.count(peak) == 1:
                    winner = tuple(group)[values.index(peak)]
                    if k == 1 or items.count(winner) >= k:
                        answers.append(_first(items, winner, k))
                        continue
            group.update(zip(group, values))
            values = tuple(map(group.__getitem__, items))
        answers.append(_rank(values, k) if k else values)
    return tuple(answers)
