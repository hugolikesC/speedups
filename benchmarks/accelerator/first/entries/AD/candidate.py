"""Select a direct or grouped calculation from the current request and its edits."""

from collections import defaultdict


def _rank(points, k):
    if k == 1:
        best = max(points)
        return (points.index(best),), best
    order = sorted(range(len(points)), key=points.__getitem__, reverse=True)
    return tuple(order[:k]), points[order[k - 1]]


def _expand(items, keys, values, k):
    get = values.__getitem__
    if len(keys) == 1:
        v = get(items[0])
        return (tuple(range(k)) if k else (v,) * len(items)), v
    if not k:
        return tuple(map(get, items)), None

    # Try at most four levels. An untied level needs no per-position mapping.
    points = None
    if len(keys) * 4 <= len(items) and k * 6 <= len(items):
        leaders = sorted(keys, key=get, reverse=True)
        if get(leaders[0]) == get(leaders[-1]):
            return tuple(range(k)), get(leaders[0])
        positions = []
        for j, x in enumerate(leaders[:4]):
            level = get(x)
            if j and level == get(leaders[j - 1]):
                continue
            if j + 1 < len(leaders) and level == get(leaders[j + 1]):
                if points is None:
                    points = tuple(map(get, items))
                source, target = points, level
            else:
                source, target = items, x
            start = 0
            try:
                while len(positions) < k:
                    i = source.index(target, start)
                    positions.append(i)
                    start = i + 1
            except ValueError:
                continue
            return tuple(positions), level
    return _rank(points if points is not None else tuple(map(get, items)), k)


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    values = {}
    converted = {}
    readers = None
    previous = keys = cutoff = None
    answers = []

    for step, (changes, items) in enumerate(frames):
        same = items == previous
        changed = ()
        if changes:
            changed = [name for name, value in changes if fields[name] != value]
            fields.update(changes)
        if same and not changed:
            answers.append(answers[-1])
            continue

        # A field owns its subscriptions until its next actual replacement.
        patch = False
        if changed:
            if readers is None:
                values.clear()
            else:
                dirty = set()
                for name in changed:
                    dirty.update(readers.pop(name, ()))
                if same:
                    for x in dirty - keys:
                        values.pop(x, None)
                    missing = dirty & keys
                    if not missing:
                        answers.append(answers[-1])
                        continue
                    patch = True
                else:
                    for x in dirty:
                        values.pop(x, None)

        n = len(items)
        more = step + 1 < len(frames)
        sparse = len(changed) * 3 <= len(fields)
        direct = n < 12
        if not direct and not patch:
            prior = keys
            if not same:
                keys = set(items)
            if len(values) > 2 * len(keys):
                values.clear()
                readers = None
            missing = keys.difference(values) if values else keys
            # Admit even a nearly unique batch if recent overlap suggests reuse.
            if 2 * len(missing) > n:
                direct = not (more and sparse and prior and
                              items[0] in prior and items[n // 2] in prior)

        if direct:
            readers = None
            values.clear()
            if n < 12:
                keys = None
            if fields:
                points = tuple(post(score(x, fields.__getitem__)) for x in items)
            else:
                points = tuple(map(post, map(score, items)))
            if k:
                answer, cutoff = _rank(points, k)
            else:
                answer = points
        else:
            if not more or not sparse or (patch and len(missing) * 2 > len(keys)):
                readers = None
            elif fields and readers is None and not values:
                readers = defaultdict(set)
            refresh = not patch
            for x in missing:
                if readers is not None:
                    raw = score(x, lambda name: readers[name].add(x) or fields[name])
                elif fields:
                    raw = score(x, fields.__getitem__)
                else:
                    raw = score(x)
                v = converted.get(raw)
                if v is None:
                    v = converted[raw] = post(raw)
                if not refresh:
                    old = values[x]
                    if v != old and (not k or old >= cutoff or v >= cutoff):
                        refresh = True
                values[x] = v
            if refresh:
                answer, cutoff = _expand(items, keys, values, k)
            else:
                answer = answers[-1]
        answers.append(answer)
        previous = items

    return tuple(answers)
