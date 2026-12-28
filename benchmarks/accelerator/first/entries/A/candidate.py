"""Compose cold maps and defer indexing until there is evidence of reuse."""

from operator import itemgetter


def _repeats(values):
    n = len(values)
    sample = values if n <= 32 else values[:16] + values[16::(n - 1) // 16]
    m = len(sample)
    repeats = m - len(set(sample))
    return repeats >= 2 and 4 * repeats * n >= m * m


def _fresh(score, post, fields, items):
    grouped = len(items) >= 12 and _repeats(items)
    keys = dict.fromkeys(items) if grouped else items
    if len(keys) < 64:
        if fields:
            values = tuple([post(score(x, fields.get)) for x in keys])
        else:
            values = tuple(map(post, map(score, keys)))
    else:
        # Many different items can produce the same raw score.
        raw = [score(x, fields.get) for x in keys] if fields else tuple(map(score, keys))
        if _repeats(raw):
            distinct = dict.fromkeys(raw)
            if len(distinct) == 1:
                values = (post(raw[0]),) * len(raw)
            else:
                # Only values change. Key order and dictionary size stay fixed.
                distinct.update(zip(distinct, map(post, distinct)))
                values = itemgetter(*raw)(distinct)
        else:
            values = tuple(map(post, raw))
    if grouped:
        if len(keys) == 1:
            return values * len(items)
        keys.update(zip(keys, values))
        return itemgetter(*items)(keys)
    return values


def _overlap(items, old):
    a = items[0] in old
    b = items[-1] in old
    return a if a == b else items[len(items) // 2] in old


class _Live(dict):
    def __init__(self, score, post, fields, track):
        super().__init__()
        self.score = score
        self.post = post
        self.fields = fields
        self.users = {} if track else None

    def read(self, name):
        bucket = self.users.get(name)
        if bucket is None:
            bucket = self.users[name] = set()
        bucket.add(self.key)
        return self.fields[name]

    def __missing__(self, key):
        if not self.fields:
            raw = self.score(key)
        elif self.users is None:
            raw = self.score(key, self.fields.get)
        else:
            self.key = key
            raw = self.score(key, self.read)
        self[key] = result = self.post(raw)
        return result


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if k * 8 <= len(values):
        best = max(values)
        count = values.count(best)
        if count == len(values):
            return tuple(range(k))
        if count >= k:
            leaders = []
            start = 0
            for _ in range(k):
                i = values.index(best, start)
                leaders.append(i)
                start = i + 1
            return tuple(leaders)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if not k and len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        if not initial and len(items) < 12:
            return (tuple(map(post, map(score, items))),)
        return (_fresh(score, post, fields, items),)

    live = previous = values = None
    replies = []
    for frame, (changes, items) in enumerate(frames):
        changed = False
        before = len(live) if live else 0
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
                if live is not None:
                    if live.users is None:
                        live = None  # untraced results expire together
                    else:
                        # Other fields can keep stale edges until they change.
                        for key in live.users.pop(name, ()):
                            live.pop(key, None)

        if (not changed or (live and len(live) == before)) and items == previous:
            replies.append(replies[-1])
            continue

        if not items:
            replies.append(())
            previous = values = live = None
            continue
        if k and items[0] == items[-1] and items.count(items[0]) == len(items):
            replies.append(tuple(range(k)))
            previous = values = None
            continue
        if live is not None:
            if not _overlap(items, live):
                live = None
        elif (previous and len(previous) <= 4 * len(items)
              and (not changed or frame + 1 < len(frames)) and _overlap(items, previous)):
            # Install a value index only after seeing a second, related batch.
            live = _Live(score, post, fields, changed)
            if not changed:
                live.update(zip(previous, values))

        old = values
        if live is None:
            values = _fresh(score, post, fields, items)
        elif len(items) == 1:
            values = (live[items[0]],)
        else:
            values = itemgetter(*items)(live)
        previous = items
        if k and values == old:
            replies.append(replies[-1])
        else:
            replies.append(_top(values, k) if k else values)
    return tuple(replies)
