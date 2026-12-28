"""Reuse final values by raw score, even when the scoring inputs change."""

from functools import cache


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 8 * k <= n:
        # A large tie for first can fill a small request without a sort.
        best = max(values)
        found = []
        start = 0
        try:
            for _ in range(k):
                pos = values.index(best, start)
                found.append(pos)
                start = pos + 1
        except ValueError:
            pass
        else:
            return tuple(found)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()

    if initial:
        fields = dict(initial)

        def project(item):
            return score(item, fields.__getitem__)
    else:
        project = score

    if len(frames) == 1 and len(frames[0][1]) <= 1:
        changes, items = frames[0]
        if not items:
            return ((),)
        if k:
            return ((0,),)
        if changes:
            fields.update(changes)
        return ((post(project(items[0])),),)

    finish = cache(post)
    by_item = None
    previous = ranked = None
    replies = []
    for changes, items in frames:
        if changes:
            changed = False
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    changed = True
            if changed:
                previous = None
                if by_item is not None:
                    by_item.cache_clear()

        if items == previous:
            replies.append(reply)
            continue
        previous = items
        if not items:
            reply = ()
        elif items[0] == items[-1] and items.count(items[0]) == len(items):
            ranked = None
            if k:
                reply = tuple(range(k))
            else:
                reply = (finish(project(items[0])),) * len(items)
        else:
            if by_item is None:
                sample = items[:32]
                if 4 * len(set(sample)) <= 3 * len(sample):
                    by_item = cache(lambda item: finish(project(item)))
            if by_item is None:
                values = tuple(map(finish, map(project, items)))
            else:
                values = tuple(map(by_item, items))

            if not k:
                reply = values
            elif values != ranked:
                reply = _top(values, k)
                ranked = values
        replies.append(reply)
    return tuple(replies)
