"""Job-local composition with first-change expiration of watched results."""


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if values.count(values[0]) == len(values):
        return tuple(range(k))
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    del order[k:]
    return tuple(order)


def _batch(score, post, state, items):
    """A single snapshot needs no dependency tracking."""
    if len(items) < 16:
        if state is None:
            return tuple(map(post, map(score, items)))
        return tuple(post(score(x, state.get)) for x in items)
    keys = set(items)
    grouped = 4 * len(keys) <= 3 * len(items)
    seq = tuple(keys) if grouped else items
    del keys
    if state is None:
        raw = tuple(map(score, seq))
    else:
        raw = tuple(score(x, state.get) for x in seq)
    inputs = set(raw)
    if len(inputs) == 1:
        return (post(raw[0]),) * len(items)
    if 4 * len(inputs) <= 3 * len(raw):
        table = {r: post(r) for r in inputs}
        result = map(table.get, raw)
    else:
        result = map(post, raw)
    if grouped:
        result = map(dict(zip(seq, result)).get, items)
    return tuple(result)


class _Fields(dict):
    """Constant fields take the native dictionary path."""

    __slots__ = ("moving", "stop", "used")

    def __missing__(self, name):
        value, change = self.moving[name]
        if change < self.stop:
            self.stop = change
        # Repeated reads in this score also take the dictionary path.
        self[name] = value
        self.used.append(name)
        return value


def _plan(fields, frames):
    """Mark each genuine replacement with the time of its successor."""
    n = len(frames)
    updates = [[] for _ in frames]
    fields.used = []
    tail = {}
    for t in range(1, n):
        for name, value in frames[t][0]:
            last = tail.get(name)
            if last is None:
                if fields[name] == value:
                    continue
                fields.moving[name] = fields.pop(name), t
            else:
                if last[0] == value:
                    continue
                last[1] = t
            tail[name] = cell = [value, n]
            updates[t].append((name, cell))
    return updates


class _Results(dict):
    __slots__ = ("score", "post", "state", "posts", "expire")

    def __missing__(self, key):
        state = self.state
        if state is None:
            raw = self.score(key)
        elif not state.moving:
            raw = self.score(key, state.get)
        else:
            state.stop = len(self.expire)
            raw = self.score(key, state.__getitem__)
            if state.used:
                self.expire[state.stop].append(key)
                for name in state.used:
                    del state[name]
                state.used.clear()
        final = self.posts.get(raw)
        if final is None:
            self.posts[raw] = final = self.post(raw)
        self[key] = final
        return final


def run(score, post, k, payload):
    initial, frames = payload
    n = len(frames)
    if not n:
        return ()
    if n == 1 and not frames[0][1]:
        return ((),)
    answers = []
    previous = None
    edits = sum(len(frames[i][0]) for i in range(1, n)) if initial and n > 1 else 0
    if n == 1 or (initial and 2 * edits >= (n - 1) * len(initial)):
        # Dense updates make tracking less attractive.
        state = dict(initial) if initial else None
        for changes, items in frames:
            if items != previous or any(state[name] != v for name, v in changes):
                if changes:
                    state.update(changes)
                reply = _reply(_batch(score, post, state, items), k)
                previous = items
            answers.append(reply)
        return tuple(answers)

    state = None
    if initial:
        state = _Fields(initial)
        state.update(frames[0][0])
        state.moving = {}
        if edits:
            updates = _plan(state, frames)
    table = _Results()
    table.score, table.post, table.state = score, post, state
    table.posts = {}
    table.expire = [[] for _ in frames] if edits else None
    fetch = table.__getitem__
    old_values = None
    for t, (_, items) in enumerate(frames):
        due = None
        if edits:
            due = table.expire[t]
            table.expire[t] = None
            for name, cell in updates[t]:
                if cell[1] == n:
                    state[name] = cell[0]
                    del state.moving[name]
                else:
                    state.moving[name] = cell
            for key in due:
                del table[key]
        if due or items != previous:
            values = tuple(map(fetch, items))
            if not k or values != old_values:
                reply = _reply(values, k)
            old_values = values
            previous = items
        answers.append(reply)
    return tuple(answers)
