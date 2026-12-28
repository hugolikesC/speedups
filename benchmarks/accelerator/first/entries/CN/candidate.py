"""Replay identical frames and build field subscriptions only on demand."""


def _batch(items, score, post, fields, memo, previous, values):
    # One real key probes overlap. The sample only chooses a strategy.
    n = len(items)
    if n >= 16:
        probe = items[n // 2]
        if memo is None and previous and probe in previous:
            memo = dict(zip(previous, values))
        if memo and probe in memo:
            try:
                return tuple(map(memo.__getitem__, items)), memo
            except KeyError:
                pass
        elif len(set(items[:16])) <= 14:
            memo = {}
        else:
            memo = None
        if memo is not None:
            for x in items:
                if x not in memo:
                    raw = score(x, fields.__getitem__) if fields else score(x)
                    memo[x] = post(raw)
            return tuple(map(memo.__getitem__, items)), memo

    if fields:
        return tuple([post(score(x, fields.__getitem__)) for x in items]), None
    return tuple(map(post, map(score, items))), None


def _observed(score, x, fields, links):
    def read(name):
        bucket = links.get(name)
        if bucket is None:
            bucket = links[name] = set()
        bucket.add(x)
        return fields[name]

    return score(x, read)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    changes, previous = frames[0]
    if changes:
        fields.update(changes)
    values, memo = _batch(previous, score, post, fields, None, None, None)
    first = _rank(values, k) if k else values
    if len(frames) == 1:
        return (first,)

    replies = [first]
    links = None
    blocked = False

    for frame in range(1, len(frames)):
        changes, items = frames[frame]
        same = items == previous
        touched = ()
        if changes:
            touched = [name for name, v in changes if fields[name] != v]
            if touched:
                fields.update(changes)
        if same and not touched:
            replies.append(replies[-1])
            continue

        if not same:
            links = None
            blocked = False

        if same and links is not None:
            # All effective changes apply together. An old subscription on
            # another branch can only cause extra work.
            dirty = set()
            for name in touched:
                dirty.update(links.pop(name, ()))
            if not dirty:
                replies.append(replies[-1])
                continue
            if 2 * len(dirty) >= len(memo):
                # Repair this batch once, then escape tracking on this layout.
                links = None
                blocked = True
            changed = False
            for x in dirty:
                if links is None:
                    raw = score(x, fields.__getitem__)
                else:
                    raw = _observed(score, x, fields, links)
                result = post(raw)
                if memo[x] != result:
                    memo[x] = result
                    changed = True
            if not changed:
                replies.append(replies[-1])
                continue
            current = tuple(map(memo.__getitem__, items))

        elif (same and not blocked and len(items) >= 16 and
              3 * len(touched) <= len(fields) and frame + 1 < len(frames)):
            # A repeated layout with sparse edits justifies recording reads.
            links = {}
            memo = dict.fromkeys(items)
            for x in memo:
                memo[x] = post(_observed(score, x, fields, links))
            current = tuple(map(memo.__getitem__, items))

        else:
            if touched:
                memo = previous = None
            current, memo = _batch(items, score, post, fields, memo, previous, values)

        if not k:
            answer = current
        elif current == values:
            answer = replies[-1]
        else:
            answer = _rank(current, k)
        replies.append(answer)
        previous, values = items, current
    return tuple(replies)
