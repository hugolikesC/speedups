"""Expire a shared result on the first effective change to a field it read."""

from operator import itemgetter


class _Window:
    __slots__ = ("cells", "until")

    def read(self, name):
        value, stop = self.cells[name]
        if stop < self.until:
            self.until = stop
        return value


def _schedule(initial, frames):
    # Each value has an exclusive end frame. Link it once, when replaced.
    n = len(frames)
    window = _Window()
    window.cells = {name: [value, n] for name, value in initial}
    for name, value in frames[0][0]:
        window.cells[name][0] = value
    latest = window.cells.copy()
    updates = [[] for _ in frames]
    for i in range(1, n):
        for name, value in frames[i][0]:
            old = latest[name]
            if old[0] != value:
                old[1] = i
                latest[name] = cell = [value, n]
                updates[i].append((name, cell))
    return window, updates


def _rank(values, k):
    # A frequent maximum can fill all the places with disjoint forward scans.
    if k == 1:
        return (values.index(max(values)),)
    if len(values) >= 4 * k:
        top = max(values)
        count = values.count(top)
        if count == len(values):
            return tuple(range(k))
        if count >= k:
            result = []
            start = 0
            for _ in range(k):
                pos = values.index(top, start)
                result.append(pos)
                start = pos + 1
            return tuple(result)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    n = len(frames)
    scheduled = False
    if initial and n > 1:
        edits = sum(len(changes) for changes, _ in frames) - len(frames[0][0])
        scheduled = 0 < 2 * edits <= (n - 1) * len(initial)
    if scheduled:
        window, updates = _schedule(initial, frames)
        expire = [[] for _ in frames]
    elif initial:
        state = dict(initial)
        state.update(frames[0][0])

    replies = []
    final = {}
    posts = {}
    previous = previous_values = None
    for i, (changes, items) in enumerate(frames):
        repeat = items == previous
        removed = ()
        if scheduled:
            window.cells.update(updates[i])
            removed = expire[i]
            expire[i] = None
            for key in removed:
                del final[key]
        elif i and changes and any(state[name] != value for name, value in changes):
            # Dense edits: pay for neither a read trace nor a schedule.
            state.update(changes)
            final.clear()

        if repeat:
            if not final:
                missing = active
            elif not removed or active.isdisjoint(removed):
                replies.append(replies[-1])
                continue
            else:
                missing = active.intersection(removed)
        else:
            active = set(items)
            missing = active.difference(final) if final else active
            gather = None
            previous = items

        # No need to populate tables for one use of unique keys.
        if (not scheduled and not final and len(active) == len(items)
                and (i + 1 == n or frames[i + 1][0])):
            if initial:
                values = tuple(post(score(x, state.__getitem__)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
        else:
            for key in missing:
                if scheduled:
                    window.until = n
                    raw = score(key, window.read)
                    if window.until < n:
                        expire[window.until].append(key)
                elif initial:
                    raw = score(key, state.__getitem__)
                else:
                    raw = score(key)
                value = posts.get(raw)
                if value is None:
                    posts[raw] = value = post(raw)
                final[key] = value

            if len(active) < 2:
                values = (final[items[0]],) * len(items) if items else ()
            else:
                if gather is None:
                    gather = itemgetter(*items)
                values = gather(final)

        if not k:
            reply = values
        elif values == previous_values:
            reply = replies[-1]
        else:
            reply = _rank(values, k)
        replies.append(reply)
        previous_values = values
    return tuple(replies)
