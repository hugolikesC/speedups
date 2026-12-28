"""Reuse final values by item and invalidate through actual field reads."""

from collections import defaultdict


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _fresh(score, post, fields, items, k):
    # A single evaluation needs no read log. Group only a repetitive batch.
    sample = items[:32]
    if len(sample) > 1 and 4 * len(set(sample)) <= 3 * len(sample):
        unique = dict.fromkeys(items)
        if fields:
            for x in unique:
                unique[x] = post(score(x, fields.__getitem__))
        else:
            for x in unique:
                unique[x] = post(score(x))
        values = tuple(map(unique.__getitem__, items))
    elif fields:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    else:
        values = tuple(map(post, map(score, items)))
    return _reply(values, k)


def _watched(score, x, fields, users):
    last = None

    def read(name):
        nonlocal last
        if last != name:
            users[name].add(x)
            last = name
        return fields[name]

    return score(x, read)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1:
        changes, items = frames[0]
        fields.update(changes)
        return (_fresh(score, post, fields, items, k),)

    users = defaultdict(set)
    memo = {}
    previous = None
    replies = []
    next_edit = 0 if initial else len(frames)
    for i, (changes, items) in enumerate(frames):
        dirty = set()
        edited = False
        for name, value in changes:
            if fields[name] != value:
                edited = True
                fields[name] = value
                dirty.update(users.pop(name, ()))

        # Inspect only edit counts. Each revision is passed at most once.
        if i == next_edit:
            next_edit += 1
            while next_edit < len(frames) and not frames[next_edit][0]:
                next_edit += 1
        later = next_edit < len(frames)
        same = items == previous
        if same and not dirty and (memo or not edited):
            replies.append(replies[-1])
            continue

        # A cold batch before a broad edit, or a burst destroying most
        # of the cache. Keep only the exact reply until a real edit.
        immediate = later and next_edit == i + 1
        broad = immediate and 2 * len(frames[next_edit][0]) >= len(fields)
        burst = immediate and bool(dirty) and 4 * len(dirty) >= 3 * len(memo)
        if burst or (not memo and (broad or i + 1 == len(frames))):
            users.clear()
            memo.clear()
            replies.append(_fresh(score, post, fields, items, k))
            previous = items
            continue

        if same and memo:
            work = dirty & active
            for x in dirty - active:
                memo.pop(x, None)
            rebuild = False
        else:
            for x in dirty:
                memo.pop(x, None)
            active = set(items)
            work = active if not memo else [x for x in active if x not in memo]
            rebuild = True

        for x in work:
            if later:
                result = post(_watched(score, x, fields, users))
            else:
                result = post(score(x, fields.__getitem__)) if fields else post(score(x))
            # With fixed positions, edits strictly below the old cutoff
            # on both sides cannot change a winner or an ordering tie.
            if not rebuild and result != memo[x]:
                if not k or result >= cutoff or memo[x] >= cutoff:
                    rebuild = True
            memo[x] = result

        if rebuild:
            values = tuple(map(memo.__getitem__, items))
            reply = _reply(values, k)
            if k:
                cutoff = values[reply[-1]]
        else:
            reply = replies[-1]
        replies.append(reply)
        previous = items
    return tuple(replies)
