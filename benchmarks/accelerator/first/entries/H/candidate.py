"""One-job, two-stage mapping with selective reuse."""

from collections import defaultdict
from heapq import nlargest


def _answer(values, k):
    if not k:
        return values
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 8 * k >= n:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])
    best = max(values)
    if values.count(best) >= k:
        indices, i = [], -1
        for _ in range(k):
            i = values.index(best, i + 1)
            indices.append(i)
        return tuple(indices)
    return tuple(nlargest(k, range(n), key=values.__getitem__))


def _missing(xs, table):
    """A sample justifies building a full set. None selects straight mapping."""
    n = len(xs)
    if not n or (n < 12 and not table):
        return None
    mid = n // 2
    probe = xs if n <= 48 else xs[:16] + xs[mid - 8:mid + 8] + xs[-16:]
    keys = set(probe)
    if (4 * n * (len(probe) - len(keys)) < len(probe) ** 2
            and (not table or table.keys().isdisjoint(keys))):
        return None
    if n > 48:
        keys = set(xs)
    if len(table) > 4 * n:
        missing = tuple(x for x in keys if x not in table)
    else:
        keys.difference_update(table)
        missing = tuple(keys)
    return missing if 4 * len(missing) <= 3 * n else None


def _watched(score, x, fields, users):
    def read(name):
        users[name].add(x)
        return fields[name]
    return score(x, read)


def _evaluate(xs, score, post, fields, posts, users=None):
    if not xs:
        return ()
    if users is not None:
        raw = [_watched(score, x, fields, users) for x in xs]
    elif fields:
        raw = [score(x, lambda name: fields[name]) for x in xs]
    elif len(xs) < 12 and not posts:
        return tuple(map(post, map(score, xs)))
    else:
        raw = tuple(map(score, xs))
    need = _missing(raw, posts)
    if need is None:
        return tuple(map(post, raw))
    if need:
        posts.update(zip(need, map(post, need)))
    return tuple(map(posts.__getitem__, raw))


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1 and len(frames[0][1]) < 12:
        changes, items = frames[0]
        if not initial:
            values = tuple(map(post, map(score, items)))
        else:
            fields = dict(initial)
            fields.update(changes)
            values = tuple([post(score(x, lambda name: fields[name])) for x in items])
        return (_answer(values, k),)
    fields = dict(initial)
    table, posts = {}, {}
    users = previous = broad = None
    replies, values = [], ()
    for t, (changes, items) in enumerate(frames):
        edits = ()
        if changes:
            edits = [name for name, v in changes if fields[name] != v]
            fields.update(changes)
        same = items == previous
        if same and not edits:
            replies.append(replies[-1])
            continue

        # Pay for tracking only after a repeated batch shows sparse edits.
        if not same:
            broad = None
            if users is not None and table.keys() != set(items):
                users = None
        learn = (users is None and edits and edits != broad and len(items) >= 12
                 and 4 * len(edits) <= len(fields) and t + 3 < len(frames)
                 and previous and (same or (len(items) == len(previous)
                                            and set(items) == set(previous))))
        if learn:
            table.clear()
            users = defaultdict(set)
            dirty = set(items)
        elif users is not None:
            dirty = set()
            for name in edits:
                dirty.update(users.pop(name, ()))
            if 2 * len(dirty) > len(table):
                users = None
                broad = edits
        if users is not None:
            if same and not dirty:
                replies.append(replies[-1])
                continue
            needed = tuple(dirty)
            fresh = _evaluate(needed, score, post, fields, posts, users)
            if learn or not same:
                table.update(zip(needed, fresh))
            else:
                # Scores strictly below the cutoff before and after cannot enter.
                cutoff = table[items[replies[-1][-1]]] if k else None
                redraw = False
                for x, value in zip(needed, fresh):
                    old = table[x]
                    if value != old:
                        table[x] = value
                        if not k or old >= cutoff or value >= cutoff:
                            redraw = True
                if not redraw:
                    replies.append(replies[-1])
                    continue
            values = tuple(map(table.__getitem__, items))
        else:
            if edits:
                table.clear()
            elif (not table and previous and len(items) >= 12
                  and len(previous) <= 4 * len(items)):
                # Reuse the previous direct output only on evidence of overlap.
                probe = set(items[:24])
                if len(probe.intersection(previous)) * 2 >= len(probe):
                    table = dict(zip(previous, values))
            need = _missing(items, table)
            if need is None:
                values = _evaluate(items, score, post, fields, posts)
            else:
                if need:
                    table.update(zip(need, _evaluate(need, score, post, fields, posts)))
                values = tuple(map(table.__getitem__, items))
        previous = items
        replies.append(_answer(values, k))
    return tuple(replies)
