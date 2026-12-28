"""Bounded edit schedules with one expiration per cached source key."""


class _Fields(dict):
    def plan(self, frames, start, stop):
        # Only look at edit lists. Record the old value and its exclusive end.
        self.chains = {}
        self.due = {}
        self.used = []
        budget = 64
        for t in range(start + 1, stop):
            edits = frames[t][0]
            if len(edits) > budget or 2 * len(edits) > len(self):
                stop = t
                break
            if edits:
                budget -= len(edits)
                self.due[t] = []
                for name, new in edits:
                    old = self[name]
                    if old != new:
                        self.chains.setdefault(name, []).append((old, t))
                        self[name] = new

        # Static names remain ordinary dictionary hits. Hide changing names
        # until a score actually needs their value at the current frame.
        for name, chain in self.chains.items():
            chain.append((self.pop(name), stop))
            chain.reverse()
        self.stop = self.until = stop
        return stop

    def __missing__(self, name):
        chain = self.chains[name]
        while chain[-1][1] <= self.frame:
            chain.pop()
        value, end = chain[-1]
        self[name] = value
        if end < self.stop:
            self.used.append(name)
            if end < self.until:
                self.until = end
        return value


class _Results(dict):
    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields
        self.outputs = {}

    def __missing__(self, item):
        fields = self.fields
        if fields is None:
            raw = self.score(item)
        else:
            raw = self.score(item, fields.__getitem__)
            if fields.used:
                # Only the first real change to any observed field matters.
                fields.due[fields.until].append(item)
                fields.until = fields.stop
                for name in fields.used:
                    del fields[name]
                fields.used.clear()

        result = self.outputs.get(raw)
        if result is None:
            result = self.outputs[raw] = self.post(raw)
        self[item] = result
        return result


def _answer(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = _Fields(initial) if initial else None
    replies = []
    start = 0
    while start < len(frames):
        changes, items = frames[start]
        stop = min(start + 32, len(frames))
        if fields is not None:
            if changes:
                fields.update(changes)
            if stop > start + 1:
                stop = fields.plan(frames, start, stop)

        # No reuse across this boundary. Bypass both tables unless a short
        # prefix suggests substantial repetition within this frame.
        if stop == start + 1:
            if len(items) >= 12 and len(set(items[:12])) < 10:
                if fields is not None:
                    fields.used = []
                values = tuple(map(_Results(score, post, fields).__getitem__, items))
            elif fields is None:
                values = tuple(map(post, map(score, items)))
            else:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
            replies.append(_answer(values, k))
            start = stop
            continue

        cache = _Results(score, post, fields)
        tracked = fields is not None and fields.chains
        previous = last_values = None
        for t in range(start, stop):
            items = frames[t][1]
            expired = ()
            if tracked:
                fields.frame = t
                expired = fields.due.pop(t, ())
                for item in expired:
                    del cache[item]
            if not expired and items == previous:
                replies.append(replies[-1])
                continue
            values = tuple(map(cache.__getitem__, items))
            if k and values == last_values:
                replies.append(replies[-1])
            else:
                replies.append(_answer(values, k))
            previous = items
            last_values = values
        if tracked:
            for name, chain in fields.chains.items():
                fields[name] = chain[0][0]
        del cache
        start = stop
    return tuple(replies)
