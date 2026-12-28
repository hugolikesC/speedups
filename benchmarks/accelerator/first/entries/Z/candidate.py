"""Replay equal frames and expand distinct results by ordered dictionary lookup."""

from collections import defaultdict
from operator import itemgetter


def _finish(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if 8 * k <= n:
        # If the maximum fills the answer, search successive disjoint spans.
        high = max(values)
        count = values.count(high)
        if count == n:
            return tuple(range(k))
        if count >= k:
            positions = []
            start = 0
            for _ in range(k):
                i = values.index(high, start)
                positions.append(i)
                start = i + 1
            return tuple(positions)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def _expand(items, keys, table, k):
    if not keys:
        return ()
    if len(keys) == 1:
        return tuple(range(k)) if k else (table[items[0]],) * len(items)
    if k == 1:
        # keys preserves the order of first occurrences, including ties.
        return (items.index(max(keys, key=table.get)),)
    return _finish(itemgetter(*items)(table), k)


def _once(score, post, k, initial, changes, items):
    n = len(items)
    if not n:
        return ()
    copies = items.count(items[0])
    if copies == n and k:
        return tuple(range(k))
    if initial:
        fields = dict(initial)
        fields.update(changes)
    if copies == n:
        raw = score(items[0], fields.__getitem__) if initial else score(items[0])
        return (post(raw),) * n
    # Also catch clusters when the very first item is unusual.
    if copies > 1 or (n >= 16 and len(set(items[:16])) < 16):
        table = dict.fromkeys(items)
        if initial:
            for x in table:
                table[x] = post(score(x, fields.__getitem__))
        else:
            for x in table:
                table[x] = post(score(x))
        return _expand(items, table, table, k)
    if initial:
        return _finish(tuple(post(score(x, fields.__getitem__)) for x in items), k)
    return _finish(tuple(map(post, map(score, items))), k)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    first = frames[0]
    if len(frames) == 1 or (first == frames[1] and frames.count(first) == len(frames)):
        # Absolute replacements are idempotent. No dependency index needed.
        return (_once(score, post, k, initial, *first),) * len(frames)

    applied = first[0]
    users = None
    if not initial:
        evaluate = score
    else:
        fields = dict(initial)
        fields.update(applied)
        # Avoid subscriptions if every later edit is a whole-state write.
        if any(c and len(c) < len(fields) for c, _ in frames[1:]):
            users = defaultdict(set)

            def evaluate(x):
                def read(name):
                    users[name].add(x)
                    return fields[name]
                return score(x, read)
        else:
            def evaluate(x):
                return score(x, fields.__getitem__)

    table = {}
    previous = None
    replies = []
    for changes, items in frames:
        same = items == previous
        refill = rebuild = not same
        if changes and changes != applied:
            applied = changes
            if users is None:
                if any(fields[name] != value for name, value in changes):
                    fields.update(changes)
                    table.clear()
                    refill = rebuild = True
            else:
                affected = set()
                for name, value in changes:
                    if fields[name] != value:
                        fields[name] = value
                        # An old branch can leave extra subscriptions. Consume
                        # each subscription on the next change of its field.
                        affected.update(users.pop(name, ()))
                for x in affected:
                    if same and x in keys:
                        new = post(evaluate(x))
                        if new != table[x]:
                            table[x] = new
                            rebuild = True
                    else:
                        table.pop(x, None)
        if not same:
            keys = dict.fromkeys(items)
            previous = items
        if refill:
            for x in keys:
                if x not in table:
                    table[x] = post(evaluate(x))
        if rebuild:
            reply = _expand(items, keys, table, k)
        replies.append(reply)
    return tuple(replies)
