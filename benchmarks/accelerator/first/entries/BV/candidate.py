"""Expire an item at the first effective edit to a field it read."""


def _calendar(fields, frames):
    """Link each write to the next different value of the same field."""
    state = fields.copy()
    # The final slot holds each field's first edit, before frame zero.
    links = [{} for _ in range(len(frames) + 1)]
    last = {}
    for t, (changes, _) in enumerate(frames):
        for name, value in changes:
            if state[name] != value:
                state[name] = value
                links[last.get(name, -1)][name] = t
                last[name] = t
    for name, t in last.items():
        links[t][name] = len(frames)
    return links.pop(), links, max(last.values(), default=0)


def run(score, post, k, payload):
    initial, frames = payload
    stop = len(frames)
    fields = dict(initial)
    last_edit = 0
    if initial and stop > 1:
        dates, links, last_edit = _calendar(fields, frames)

    def tracked(item):
        end = stop

        def read(name):
            nonlocal end
            when = dates.get(name, stop)
            if when < end:
                end = when
            return fields[name]

        value = post(score(item, read))
        if end < stop:
            due[end].append(item)
        return value

    due = [[] for _ in frames] if last_edit else [()] * stop
    cache = {}
    previous = None
    broad = None
    output = []
    for t, (changes, items) in enumerate(frames):
        if changes:
            fields.update(changes)
            if t < last_edit:
                dates.update(links[t])

        expired = due[t]
        same = items == previous
        if same and not expired:
            output.append(reply)
            continue
        due[t] = ()

        if same:
            if len(cache) == len(active):
                needed = expired
            else:
                needed = []
                for x in expired:
                    if x in active:
                        needed.append(x)
                    else:
                        del cache[x]
        else:
            for x in expired:
                del cache[x]
            active = set(items)
            needed = active.difference(cache) if cache else active
            positions = None

        # Bypass tracking for mostly fresh work with little immediate reuse.
        direct = False
        if items and 4 * len(needed) >= 3 * len(items):
            if same and len(changes) == 1:
                broad = changes[0][0]
            if t + 1 == stop or (t < last_edit and dates.get(broad) == t + 1):
                direct = True
            else:
                following = frames[t + 1][1]
                direct = not any(x in active for x in following[:4])

        if direct:
            if same:
                for x in needed:
                    del cache[x]
            if initial:
                rows = [post(score(x, fields.__getitem__)) for x in items]
            else:
                rows = tuple(map(post, map(score, items)))
            previous = None
        else:
            broad = None
            edits = []
            rerank = not same
            for x in needed:
                if t < last_edit:
                    value = tracked(x)
                elif initial:
                    value = post(score(x, fields.__getitem__))
                else:
                    value = post(score(x))
                if same:
                    old = cache[x]
                    if value == old:
                        continue
                    edits.append(x)
                    if k and (old >= cutoff or value >= cutoff):
                        rerank = True
                cache[x] = value

            if same and (not edits or (k and not rerank)):
                output.append(reply)
                continue

            # A skipped ranking can leave rows stale. Always gather before sorting.
            if not k and same and 8 * len(edits) <= len(active) and (
                    positions is not None or t < last_edit):
                unique = len(active) == len(items)
                if positions is None:
                    if unique:
                        positions = dict(zip(items, range(len(items))))
                    else:
                        positions = {x: [] for x in active}
                        for i, x in enumerate(items):
                            positions[x].append(i)
                if unique:
                    for x in edits:
                        rows[positions[x]] = cache[x]
                else:
                    for x in edits:
                        for i in positions[x]:
                            rows[i] = cache[x]
            else:
                rows = list(map(cache.get, items))
            previous = items

        if k == 0:
            reply = tuple(rows)
        elif len(active) == 1:
            reply = tuple(range(k))
        elif k == 1:
            reply = (rows.index(max(rows)),)
        else:
            order = sorted(range(len(items)), key=rows.__getitem__, reverse=True)
            reply = tuple(order[:k])
        if k:
            cutoff = rows[reply[-1]]
        output.append(reply)
    return tuple(output)
