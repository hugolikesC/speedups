"""First-job evaluation with a stable prefix cutoff and sparse rank updates."""


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    get = values.__getitem__
    if n < 48 or k * 8 >= n:
        return tuple(sorted(range(n), key=get, reverse=True)[:k])

    # Every later tie at the prefix cutoff already loses to k earlier positions.
    # A power of two near sqrt(n*k) balances prefix and survivor counts.
    stop = 1 << ((n * k).bit_length() // 2)
    best = sorted(range(stop), key=get, reverse=True)[:k]
    floor = values[best[-1]]
    if values[best[0]] == floor == max(values):
        return tuple(best)
    tail = [i for i in range(stop, n) if values[i] > floor]
    if tail:
        best.extend(tail)
        best.sort(key=get, reverse=True)
    return tuple(best[:k])


def _expand(items, table, k, keys=None):
    get = table.__getitem__
    n = len(items)
    groups = table if keys is None else keys
    if k and 8 * k * len(groups) <= n:
        # The best class may fill all slots before we expand the entire frame.
        peak = max(table.values()) if keys is None else max(map(get, keys))
        found = []
        for i in range(n // 8):
            if table[items[i]] == peak:
                found.append(i)
                if len(found) == k:
                    return tuple(found)
    values = tuple(map(get, items))
    return _rank(values, k) if k else values


def _classes(xs):
    # A missed repetition here only costs extra pure calls.
    n = len(xs)
    if n < 8 or (n >= 64 and len(set(xs[:16] + xs[-16:])) == 32):
        return None
    keys = dict.fromkeys(xs)
    return keys if len(keys) < n else None


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) > 1:
        return _many(score, post, k, initial, frames)

    changes, items = frames[0]
    if initial:
        fields = dict(initial)
        if changes:
            fields.update(changes)
    if not items:
        return ((),)
    if k and items[0] == items[-1] and items.count(items[0]) == len(items):
        return (tuple(range(k)),)
    if len(items) < 8:
        if initial:
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        return (_rank(values, k) if k else values,)

    keys = _classes(items)
    basis = keys or items
    if initial:
        raw = tuple(score(x, fields.__getitem__) for x in basis)
    else:
        raw = tuple(map(score, basis))
    bins = _classes(raw)
    if bins:
        for x in bins:
            bins[x] = post(x)
        if not keys:
            return (_expand(raw, bins, k),)
        values = tuple(map(bins.__getitem__, raw))
    else:
        values = tuple(map(post, raw))
    if keys:
        keys.update(zip(keys, values))
        return (_expand(items, keys, k),)
    return (_rank(values, k) if k else values,)


def _many(score, post, k, initial, frames):
    fields = dict(initial) if initial else None
    table, converted, readers = {}, {}, {}

    def fill(key):
        if initial:
            def read(name):
                bucket = readers.get(name)
                if bucket is None:
                    readers[name] = {key}
                else:
                    bucket.add(key)
                return fields[name]
            raw = score(key, read)
            del read
        else:
            raw = score(key)
        value = converted.get(raw)
        if value is None:
            value = converted[raw] = post(raw)
        table[key] = value
        return value

    replies = []
    previous = None
    for changes, items in frames:
        same = items == previous
        if same and not changes:
            replies.append(replies[-1])
            continue
        removed = {}
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                for key in readers.pop(name, ()):
                    old = table.pop(key, None)
                    if old is not None:
                        removed[key] = old

        if same:
            # Refresh every affected key even when the old ranking survives.
            safe = True
            for key, old in removed.items():
                if key in keys:
                    new = fill(key)
                    if old != new and (not k or old >= floor or new >= floor):
                        safe = False
            if safe:
                replies.append(replies[-1])
                continue
        else:
            previous = items
            keys = dict.fromkeys(items)
            for key in keys:
                if key not in table:
                    fill(key)

        reply = _expand(items, table, k, keys)
        if k:
            floor = table[items[reply[-1]]]
        replies.append(reply)
    return tuple(replies)
