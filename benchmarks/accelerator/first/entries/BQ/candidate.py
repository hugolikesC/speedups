"""Schedule a position only at the next edit that can change its answer."""


def _reply(values, k):
    if not k:
        return tuple(values)
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _fresh(score, post, k, fields, items):
    if fields:
        values = [post(score(x, fields.__getitem__)) for x in items]
    else:
        values = tuple(map(post, map(score, items)))
    return _reply(values, k)


class _Clock:
    __slots__ = ("fields", "dates", "expiry")

    def read(self, name):
        dates = self.dates.get(name)
        if dates and dates[-1] < self.expiry:
            self.expiry = dates[-1]
        return self.fields[name]


def _stable(score, post, k, fields, frames, first, stop, out):
    changes, items = frames[first]
    fields.update(changes)
    # Record effective edit dates only. Actual field values advance in order.
    dates = {}
    latest = {}
    for t in range(first + 1, stop):
        for name, value in frames[t][0]:
            if value != latest.get(name, fields[name]):
                dates.setdefault(name, []).append(t)
                latest[name] = value
    if not dates:
        out.extend([_fresh(score, post, k, fields, items)] * (stop - first))
        return stop
    for stack in dates.values():
        stack.reverse()

    clock = _Clock()
    clock.fields = fields
    clock.dates = dates
    n = len(items)
    values = [None] * n
    keep = 2 * k if 1 < k and 4 * k <= n else k
    due = [[] for _ in range(stop - first)]
    due[0] = range(n)
    dense = False
    for t in range(first, stop):
        batch = due[t - first]
        due[t - first] = None
        dirty = t == first
        pool = None
        if not dirty:
            # Two consecutive broad invalidations make tracking less attractive.
            if 3 * len(batch) >= 2 * n:
                if dense:
                    return t
                dense = True
            else:
                dense = False
            for name, value in frames[t][0]:
                if fields[name] != value:
                    fields[name] = value
                    dates[name].pop()

        for pos in batch:
            clock.expiry = stop
            new = post(score(items[pos], clock.read))
            if clock.expiry < stop:
                due[clock.expiry - first].append(pos)

            old = values[pos]
            if old == new:
                continue
            values[pos] = new
            if dirty:
                continue
            if not k:
                dirty = True
                continue
            # A later position loses ties at the previous cutoff.
            minimum = cutoff if pos <= edge else cutoff + 1
            if old < minimum and new < minimum:
                continue
            if keep == k:
                dirty = True
                continue
            if pool is None:
                pool = set(retained)
            if new >= minimum:
                pool.add(pos)
            else:
                pool.discard(pos)

        if dirty or pool is not None:
            if not k:
                reply = tuple(values)
            else:
                if dirty or len(pool) < k or 2 * len(pool) > n:
                    retained = _reply(values, keep)
                else:
                    order = sorted(pool)
                    order.sort(key=values.__getitem__, reverse=True)
                    retained = tuple(order[:keep])
                edge = retained[-1]
                cutoff = values[edge]
                reply = retained[:k]
        out.append(reply)
    return stop


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        return (_fresh(score, post, k, fields, items),)

    out = []
    first = 0
    while first < len(frames):
        items = frames[first][1]
        stop = first + 1
        while stop < len(frames) and frames[stop][1] == items:
            stop += 1

        if fields and stop - first >= 4 and len(items) >= 8:
            first = _stable(score, post, k, fields, frames, first, stop, out)
        for t in range(first, stop):
            changes = frames[t][0]
            if t == first or changes:
                if changes:
                    fields.update(changes)
                reply = _fresh(score, post, k, fields, items)
            out.append(reply)
        first = stop
    return tuple(out)
