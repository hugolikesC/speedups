"""Share complete requests, repeated values and stable ranking decisions."""


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if len(values) >= 16:
        best = max(values)
        tied = values.count(best)
        if tied == len(values):
            return tuple(range(k))
        if tied >= k:
            # Each index search resumes just past the previous match.
            found = []
            pos = -1
            for _ in range(k):
                pos = values.index(best, pos + 1)
                found.append(pos)
            return tuple(found)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _project(score, post, fields, keys):
    if fields:
        raw = (score(x, fields.__getitem__) for x in keys)
    else:
        raw = map(score, keys)
    if len(keys) < 16:
        return tuple(map(post, raw))
    raw = tuple(raw)
    distinct = dict.fromkeys(raw)
    if len(distinct) == len(raw):
        return tuple(map(post, raw))
    if len(distinct) == 1:
        return (post(raw[0]),) * len(raw)
    for value in distinct:
        distinct[value] = post(value)
    return tuple(map(distinct.__getitem__, raw))


def _fixed(score, post, fields, k, frames):
    first = frames[0][1]
    if len(frames) == 1 or all(items == first for _, items in frames[1:]):
        if first and first[0] == first[-1] and first.count(first[0]) == len(first):
            if k:
                return (tuple(range(k)),) * len(frames)
            answer = _project(score, post, fields, first[:1]) * len(first)
            return (answer,) * len(frames)
        keys = dict.fromkeys(first) if len(first) >= 16 else first
        if len(keys) == len(first):
            values = _project(score, post, fields, first)
        else:
            results = _project(score, post, fields, keys)
            values = tuple(map(dict(zip(keys, results)).__getitem__, first))
        return (_reply(values, k),) * len(frames)

    pages = dict.fromkeys(items for _, items in frames)
    domain = set()
    for items in pages:
        domain.update(items)
    keys = tuple(domain)
    lookup = dict(zip(keys, _project(score, post, fields, keys)))
    previous = None
    for items in pages:
        values = tuple(map(lookup.__getitem__, items))
        if values != previous:
            answer = _reply(values, k)
            previous = values
        pages[items] = answer
    return tuple(pages[items] for _, items in frames)


def _tracked(score, x, fields, users):
    def read(name):
        group = users.get(name)
        if group is not None:
            group.add(x)
        return fields[name]

    return score(x, read)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if not initial:
        return _fixed(score, post, None, k, frames)

    fields = dict(initial)
    fields.update(frames[0][0])
    varying = {name for changes, _ in frames[1:] for name, v in changes
               if v != fields[name]}
    if not varying:
        return _fixed(score, post, fields, k, frames)

    users = {name: set() for name in varying}
    memo = {}
    converted = {}
    replies = []
    prior_items = prior_values = None
    for changes, items in frames:
        expired = set()
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                expired.update(users[name])
                users[name].clear()

        same = items == prior_items
        if not same:
            for x in expired:
                memo.pop(x, None)
            active = set(items)
        refresh = not same
        for x in (expired if same else active):
            if same:
                if x not in active:
                    memo.pop(x, None)
                    continue
            elif x in memo:
                continue
            raw = _tracked(score, x, fields, users)
            value = converted.get(raw)
            if value is None:
                value = converted[raw] = post(raw)
            if not refresh:
                old = memo[x]
                if old != value:
                    if not k or old > cutoff or value > cutoff:
                        refresh = True
                    elif old == cutoff or value == cutoff:
                        # A tie after the last winner cannot break into the reply.
                        if prefix is None:
                            prefix = set(items[:answer[-1] + 1])
                        refresh = x in prefix
            memo[x] = value

        if refresh:
            values = tuple(map(memo.__getitem__, items))
            if values != prior_values:
                answer = _reply(values, k)
                prior_values = values
                if k:
                    cutoff = values[answer[-1]]
            prior_items = items
            prefix = None
        replies.append(answer)
    return tuple(replies)
