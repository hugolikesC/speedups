"""Stream two maps, splice stable ends, and repair sparse watched rankings."""

from collections import defaultdict


def _batch(items, score, post, fields):
    # Only build a table for the current span if repeats look common.
    compact = len(items) >= 32 and len(set(items[:32])) <= 20
    keys = dict.fromkeys(items) if compact else items
    if fields:
        output = (post(score(x, fields.__getitem__)) for x in keys)
    else:
        output = map(post, map(score, keys))
    if compact:
        lookup = dict(zip(keys, output))
        output = map(lookup.__getitem__, items)
    return tuple(output)


def _splice(items, previous, values, score, post, fields):
    n, m = len(items), len(previous)
    limit = min(n, m)
    left = right = 0
    while left + 32 <= limit and items[left:left + 32] == previous[left:left + 32]:
        left += 32
    while left + right + 32 <= limit:
        if items[n - right - 32:n - right] != previous[m - right - 32:m - right]:
            break
        right += 32
    if not left and not right:
        return _batch(items, score, post, fields), None
    stop = n - right
    middle = _batch(items[left:stop], score, post, fields)
    changed = range(left, stop) if n == m else None
    values = tuple(values)
    return values[:left] + middle + values[m - right:], changed


def _patch(items, values, score, post, fields, readers, touched, cutoff):
    # Reads left over from a previous branch merely request an extra refresh.
    refresh = False
    for i in touched:
        def read(name):
            readers[name].add(i)
            return fields[name]

        raw = score(items[i], read)
        del read
        value = post(raw)
        if value != values[i]:
            if cutoff is None or value >= cutoff or values[i] >= cutoff:
                refresh = True
            values[i] = value
    return refresh


def _rank(values, k, cutoff, winners, changed):
    n = len(values)
    if changed is not None and 4 * (k + len(changed)) <= n:
        # Start in position order so equal scores retain the smaller index.
        pool = sorted(set(winners).union(changed))
        pool.sort(key=values.__getitem__, reverse=True)
        new, prior = pool[k - 1], winners[-1]
        if values[new] > cutoff or (values[new] == cutoff and new <= prior):
            return tuple(pool[:k])
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    previous = values = answer = ()
    readers = None
    watchable = False
    results = []
    for changes, items in frames:
        dirty = ()
        if changes:
            dirty = [name for name, value in changes if fields[name] != value]
            fields.update(changes)

        same = items == previous
        if same and (not dirty or not items):
            results.append(answer)
            continue

        changed = None
        if not same:
            readers = None
            watchable = len(items) >= 32
        elif readers is not None:
            changed = set()
            for name in dirty:
                changed.update(readers.pop(name, ()))
            if 2 * len(changed) > len(items):
                # A widely shared field makes index maintenance expensive.
                readers = None
                changed = None
                watchable = False
        elif watchable and len(frames) - len(results) >= 4 and 4 * len(dirty) <= len(fields):
            # Delay subscriptions until a stable layout has an actual edit.
            readers = defaultdict(set)
            values = list(values)
            changed = range(len(items))

        if changed is not None:
            cutoff = values[answer[-1]] if k else None
            if changed and _patch(items, values, score, post, fields, readers, changed, cutoff):
                answer = _rank(values, k, cutoff, answer, changed) if k else tuple(values)
            results.append(answer)
            continue

        old = values
        if not dirty and len(items) >= 32 and len(previous) >= 32:
            values, changed = _splice(items, previous, old, score, post, fields)
        else:
            values = _batch(items, score, post, fields)

        if not k:
            answer = values
        elif values != old:
            cutoff = old[answer[-1]] if changed is not None else None
            answer = _rank(values, k, cutoff, answer, changed)
        results.append(answer)
        previous = items
    return tuple(results)
