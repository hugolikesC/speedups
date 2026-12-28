"""Pay for each kind of reuse only after seeing evidence for it."""

from collections import defaultdict


class _Lookup(dict):
    def __init__(self, score, post, fields, track):
        self.score = score
        self.post = post
        self.fields = fields
        self.readers = defaultdict(set) if track else None
        self.outputs = {}

    def __missing__(self, item):
        fields, readers = self.fields, self.readers
        if fields is None:
            raw = self.score(item)
        elif readers is None:
            raw = self.score(item, fields.__getitem__)
        else:
            def read(name):
                readers[name].add(item)
                return fields[name]

            raw = self.score(item, read)

        value = self.outputs.get(raw)
        if value is None:
            self.outputs[raw] = value = self.post(raw)
        self[item] = value
        return value


def _fresh(score, post, fields, items):
    n = len(items)
    if not n:
        return ()
    if n < 8 and items[0] != items[-1]:
        if fields is None:
            return tuple(map(post, map(score, items)))
        return tuple([post(score(x, fields.__getitem__)) for x in items])

    # Test for repeats at each stage separately. Expand only after post.
    probe = items[0] if n < 8 else items[n // 2]
    copies = items.count(probe)
    if copies == n:
        raw = score(probe) if fields is None else score(probe, fields.__getitem__)
        return (post(raw),) * n
    source = dict.fromkeys(items) if copies > 1 else items
    if fields is None:
        raw = list(map(score, source))
    else:
        raw = [score(x, fields.__getitem__) for x in source]

    sample = raw[len(raw) // 2]
    hits = raw.count(sample)
    if hits == len(raw):
        return (post(sample),) * n
    if hits > 1:
        unique = dict.fromkeys(raw)
        # Fill existing slots without changing the keys or their order.
        unique.update(zip(unique, map(post, unique)))
        results = map(unique.__getitem__, raw)
    else:
        results = map(post, raw)
    if copies > 1:
        source.update(zip(source, results))
        results = map(source.__getitem__, items)
    return tuple(results)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        if k and items[0] == items[-1] and items.count(items[0]) == len(items):
            return (tuple(range(k)),)
        values = _fresh(score, post, fields, items)
        return (_rank(values, k) if k else values,)

    replies = []
    previous = memo = values = None
    for i, (changes, items) in enumerate(frames):
        changed = False
        resident = len(memo) if memo is not None else 0
        for name, value in changes:
            if fields[name] == value:
                continue
            changed = True
            fields[name] = value
            if memo is not None:
                if memo.readers is None:
                    memo = None
                else:
                    # Old branches can leave extra subscriptions. Removing
                    # a valid entry merely turns its next lookup into a miss.
                    for key in memo.readers.pop(name, ()):
                        memo.pop(key, None)

        same = items == previous
        if same and (not changed or (memo is not None and len(memo) == resident)):
            replies.append(replies[-1])
            continue

        n = len(items)
        if memo is not None:
            if (not n or 2 * len(memo) < resident or
                    (not same and items[n // 2] not in memo and items[-1] not in memo)):
                memo = None
        elif n >= 4 and previous and len(previous) <= 4 * n:
            if same or items[n // 2] in previous or items[-1] in previous:
                if not changed:
                    # The preceding calculation already supplied these values.
                    memo = _Lookup(score, post, fields, False)
                    memo.update(zip(previous, values))
                elif len(frames) - i >= 4 and 2 * len(changes) <= len(fields):
                    memo = _Lookup(score, post, fields, True)

        if memo is None:
            current = _fresh(score, post, fields, items)
        else:
            current = tuple(map(memo.__getitem__, items))
        if k and current == values:
            replies.append(replies[-1])
        else:
            replies.append(_rank(current, k) if k else current)
        previous, values = items, current
    return tuple(replies)
