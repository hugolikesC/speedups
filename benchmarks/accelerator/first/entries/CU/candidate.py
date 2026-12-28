"""Job-local expiry of composed answers at the first relevant field change."""


class _Fields(dict):
    """Ordinary dictionary hits for fixed fields and repeated reads."""

    __slots__ = ("history", "opened", "until", "end")

    def __init__(self, initial, frames):
        super().__init__(initial)
        self.update(frames[0][0])
        self.until = self.end = len(frames)
        self.opened = []
        self.history = {}
        # Each version records its exclusive end and the value in effect
        # before that change. Ignore replacements by the same integer.
        for i in range(1, len(frames)):
            for name, value in frames[i][0]:
                old = self[name]
                if old != value:
                    self.history.setdefault(name, []).append((i, old))
                    self[name] = value
        for name, versions in self.history.items():
            versions.reverse()
            del self[name]

    def advance(self, i, changes):
        for name, value in changes:
            versions = self.history.get(name)
            if versions and versions[-1][0] == i:
                versions.pop()
                if not versions:
                    self[name] = value

    def __missing__(self, name):
        until, value = self.history[name][-1]
        if until < self.until:
            self.until = until
        self.opened.append(name)
        self[name] = value
        return value

    def close(self, key, due):
        due[self.until].append(key)
        for name in self.opened:
            del self[name]
        self.opened.clear()
        self.until = self.end


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _flat(score, post, k, initial, frames):
    """Bypass lifetime tracking on short or heavily rewritten jobs."""
    fields = dict(initial)
    answers = []
    previous = None
    for changes, items in frames:
        if items == previous and all(fields[name] == v for name, v in changes):
            answers.append(answers[-1])
            continue
        fields.update(changes)
        keys = dict.fromkeys(items) if len(items) >= 8 else None
        if keys and len(keys) < len(items):
            for x in keys:
                raw = score(x, fields.__getitem__) if initial else score(x)
                keys[x] = post(raw)
            values = tuple(map(keys.__getitem__, items))
        elif initial:
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        answers.append(_reply(values, k))
        previous = items
    return tuple(answers)


def run(score, post, k, payload):
    initial, frames = payload
    n = len(frames)
    if not n:
        return ()
    if n == 1:
        return _flat(score, post, k, initial, frames)

    watched = bool(initial)
    if watched:
        edits = sum(len(frames[i][0]) for i in range(1, n))
        if 2 * edits >= (n - 1) * len(initial):
            return _flat(score, post, k, initial, frames)
        fields = _Fields(initial, frames)
    due = [[] for _ in frames]
    cache, transformed = {}, {}
    answers = []
    previous = prior_values = None

    for i, (changes, items) in enumerate(frames):
        if watched and i and changes:
            fields.advance(i, changes)
        expired = due[i]
        same = items == previous
        if same and not expired:
            answers.append(answers[-1])
            continue

        if same:
            candidates = expired
        else:
            for x in expired:
                del cache[x]
            active = dict.fromkeys(items)
            candidates = active
        changed = not same
        for x in candidates:
            if same:
                if x not in active:
                    del cache[x]
                    continue
            elif x in cache:
                continue
            if watched:
                raw = score(x, fields.__getitem__)
                if fields.opened:
                    fields.close(x, due)
            else:
                raw = score(x)
            value = transformed.get(raw)
            if value is None:
                value = transformed[raw] = post(raw)
            if not changed:
                old = cache[x]
                if value != old and (not k or old >= cutoff or value >= cutoff):
                    changed = True
            cache[x] = value
        due[i] = None
        if not changed:
            answers.append(answers[-1])
            continue

        values = tuple(map(cache.__getitem__, items))
        if values == prior_values:
            answers.append(answers[-1])
        else:
            answers.append(_reply(values, k))
            if k:
                cutoff = values[answers[-1][-1]]
            prior_values = values
        previous = items
    return tuple(answers)
