"""Avoid projecting a previously answered score sequence a second time."""


class _Stage(dict):
    __slots__ = ("evaluate", "pending")

    def __init__(self, evaluate):
        self.evaluate = evaluate
        self.pending = None

    def __missing__(self, x):
        result = self[x] = self.evaluate(x)
        return result

    def apply(self, keys, remember):
        n = len(keys)
        if self:
            hits = (keys[0] in self) + (keys[n // 2] in self) + (keys[-1] in self)
            if hits >= 2:
                return tuple(map(self.__getitem__, keys))

        # A direct pass retains two references, without building an index.
        # Only backfill it on evidence that a similar batch followed.
        if self.pending:
            prior, results = self.pending
            if len(prior) <= 2 * n and (keys[0] in prior[:8] or keys[-1] in prior[-8:]):
                self.update(zip(prior, results))
                self.pending = None
                return tuple(map(self.__getitem__, keys))

        if n >= 16:
            sample = keys if n <= 32 else keys[:16] + keys[-16:]
            if 3 * len(set(sample)) <= 2 * len(sample):
                return tuple(map(self.__getitem__, keys))

        values = tuple(map(self.evaluate, keys))
        if remember:
            self.pending = keys, values
        return values


def _tag(row):
    # Cheap directory address. Only full equality authorizes replay.
    n = len(row)
    return n, row[0], row[n // 2], row[-1]


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if 8 * k <= len(values):
        best = max(values)
        if values.count(best) >= k:
            positions = []
            start = 0
            for _ in range(k):
                pos = values.index(best, start)
                positions.append(pos)
                start = pos + 1
            return tuple(positions)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if initial:
        fields = dict(initial)

        def evaluate(x):
            return score(x, fields.__getitem__)
    else:
        evaluate = score

    many = len(frames) > 1
    if not many and len(frames[0][1]) < 16:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        if k and items.count(items[0]) == len(items):
            return (tuple(range(k)),)
        values = tuple(map(post, map(evaluate, items)))
        return (_rank(values, k) if k else values,)

    source = _Stage(evaluate)
    project = _Stage(post)
    by_items = {}
    by_scores = {}
    replies = []
    for changes, items in frames:
        if changes and any(fields[name] != value for name, value in changes):
            fields.update(changes)
            source.clear()
            source.pending = None
            by_items.clear()
        if not items:
            replies.append(())
            continue

        if many:
            tag = _tag(items)
            saved = by_items.get(tag)
            if saved and saved[0] == items:
                replies.append(saved[1])
                continue

        if k and items[0] == items[-1] and items.count(items[0]) == len(items):
            replies.append(tuple(range(k)))
            continue

        raw = source.apply(items, many)
        if many:
            slot = _tag(raw)
            match = by_scores.get(slot)
            if match and match[0] == raw:
                reply = match[1]
                by_items[tag] = (items, reply)
                replies.append(reply)
                continue

        # A tie across every raw score survives any deterministic post.
        if raw[0] == raw[-1] and raw.count(raw[0]) == len(raw):
            reply = tuple(range(k)) if k else (project[raw[0]],) * len(raw)
        else:
            values = project.apply(raw, many)
            reply = _rank(values, k) if k else values
        if many:
            by_scores[slot] = (raw, reply)
            by_items[tag] = (items, reply)
        replies.append(reply)
    return tuple(replies)
