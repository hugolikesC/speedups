"""Choose on each frame whether to reuse items, raw scores, or neither."""


class _Memo(dict):
    def __init__(self, compute):
        self.compute = compute

    def __missing__(self, key):
        value = self.compute(key)
        self[key] = value
        return value


def _sample(seq):
    n = len(seq)
    mid = n // 2
    part = seq if n <= 48 else seq[:16] + seq[mid-8:mid+8] + seq[-16:]
    keys = set(part)
    size = len(part)
    return keys, 4 * (size - len(keys)) * n >= size * size


def _answer(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _direct(items, score, post, fields):
    if fields:
        return tuple(post(score(x, fields.__getitem__)) for x in items)
    return tuple(map(post, map(score, items)))


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1 and len(frames[0][1]) < 16:
        changes, items = frames[0]
        fields.update(changes)
        return (_answer(_direct(items, score, post, fields), k),)

    users = {}
    posts = _Memo(post)

    def watched(x):
        def read(name):
            group = users.get(name)
            if group is None:
                users[name] = {x}
            else:
                group.add(x)
            return fields[name]

        raw = score(x, read)
        del read
        return posts[raw]

    sources = _Memo(watched if initial else lambda x: posts[score(x)])
    previous = set()
    last_items = last_values = None
    traced = False
    churn = None
    replies = []
    for index, (changes, items) in enumerate(frames):
        refresh = False
        flush = False
        if changes:
            changed = []
            dirty = set()
            for name, value in changes:
                if value != fields[name]:
                    fields[name] = value
                    changed.append(name)
                    if name in users:
                        dirty.update(users.pop(name))
            refresh = bool(changed)
            if dirty:
                if 2 * len(dirty) >= len(sources):
                    sources.clear()
                    users.clear()
                    flush = True
                else:
                    for x in dirty:
                        sources.pop(x, None)
            elif traced:
                refresh = False
            elif changed == churn:
                flush = True
            churn = changed if flush else None
        else:
            churn = None

        if not refresh and items == last_items:
            replies.append(replies[-1])
            continue

        tracked = False
        if len(items) < 16:
            values = _direct(items, score, post, fields)
            previous = set()
        else:
            keys, repeat = _sample(items)
            overlap = 3 * len(keys & previous) >= len(keys)
            if overlap and not initial and not traced:
                sources.update(zip(last_items, last_values))
            previous = keys
            if (repeat or overlap) and not flush and (sources or index + 1 < len(frames)):
                values = tuple(map(sources.__getitem__, items))
                tracked = True
            elif repeat:
                # One-frame reuse needs no dependency tracking.
                table = dict.fromkeys(items)
                if initial:
                    for x in table:
                        table[x] = posts[score(x, fields.__getitem__)]
                else:
                    for x in table:
                        table[x] = posts[score(x)]
                values = tuple(map(table.__getitem__, items))
            else:
                if initial:
                    raw = [score(x, fields.__getitem__) for x in items]
                else:
                    raw = tuple(map(score, items))
                raw_keys, collapse = _sample(raw)
                if collapse or (posts and 3 * len(raw_keys & posts.keys()) >= len(raw_keys)):
                    values = tuple(map(posts.__getitem__, raw))
                else:
                    values = tuple(map(post, raw))

        if k and values == last_values:
            replies.append(replies[-1])
        else:
            replies.append(_answer(values, k))
        last_items, last_values, traced = items, values, tracked
    return tuple(replies)
