"""Per-job promotion of repeated items and repeated intermediate values."""


class _Memo(dict):
    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, key):
        value = self.fn(key)
        self[key] = value
        return value


def _route(keys, previous, memo):
    """Measure collisions on this column, independent of the other stage."""
    if len(keys) < 32:
        return None
    sample = keys[:96]
    unique = set(sample)
    if 4 * len(unique) <= 3 * len(sample):
        return "reuse"
    if memo and sum(x in memo for x in sample[:12]) >= 6:
        return "reuse"
    if previous and 2 * len(unique.intersection(previous[:96])) >= len(sample):
        return "seed"
    return None


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    if 8 * k <= n:
        best = max(values)
        if values.count(best) >= k:
            # The entire answer lies in one tie. Each search resumes at
            # the first position that could still enter the answer.
            result = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                result.append(i)
                start = i + 1
            return tuple(result)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if len(frames) == 1 and len(frames[0][1]) < 32:
        changes, items = frames[0]
        if initial:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        return (_rank(values, k) if k else values,)

    users = {}
    track = len(initial) > 1 and len(frames) > 1

    def finish_item(x):
        if not initial:
            return posts[score(x)]
        if not track:
            return posts[score(x, fields.__getitem__)]

        def read(name):
            bucket = users.get(name)
            if bucket is None:
                users[name] = bucket = set()
            bucket.add(x)
            return fields[name]

        return posts[score(x, read)]

    by_item = posts = previous = raw = values = None
    covered = False
    results = []
    for changes, items in frames:
        changed = 0
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed += 1
                if not by_item:
                    continue
                if track:
                    # Old edges on other fields only cause extra misses.
                    affected = users.pop(name, ())
                    if affected:
                        covered = False
                    for x in affected:
                        by_item.pop(x, None)
                else:
                    by_item.clear()
                    covered = False

        if (not changed or covered) and previous == items:
            results.append(reply)
            continue

        # Once the preceding frame used the item table, test its surviving
        # entries directly. A similar input can have lost all its cached scores.
        prior = None
        if raw is not None and (not changed or 4 * changed <= len(fields)):
            prior = previous
        route = _route(items, prior, by_item)
        covered = route is not None
        if covered:
            if posts is None:
                posts = _Memo(post)
            if by_item is None:
                by_item = _Memo(finish_item)
            # A directly computed watched result has no dependency record.
            if route == "seed" and not initial:
                by_item.update(zip(previous, values))
            final = tuple(map(by_item.__getitem__, items))
            raw = None
        else:
            if initial:
                current = tuple(score(x, fields.__getitem__) for x in items)
            else:
                current = tuple(map(score, items))
            if current == raw:
                previous = items
                results.append(reply)
                continue
            route = _route(current, raw, posts)
            if route:
                if posts is None:
                    posts = _Memo(post)
                if route == "seed":
                    posts.update(zip(raw, values))
                final = tuple(map(posts.__getitem__, current))
            else:
                final = tuple(map(post, current))
            raw = current
        if not k:
            reply = final
        elif final != values:
            reply = _rank(final, k)
        previous, values = items, final
        results.append(reply)
    return tuple(results)
