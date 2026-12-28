"""Two reusable batches with lazy indexes and bounded prefix decisions."""

_LIMIT = 4096


class _Batch(dict):
    """The dictionary records field values observed by this batch."""

    def __init__(self, fields):
        self.fields = fields
        self.dirty = set()
        self.index = self.results = None

    def __missing__(self, name):
        value = self.fields[name]
        self[name] = value
        return value

    def update_fields(self, changes):
        for name, value in changes:
            seen = self.get(name)
            if seen is not None:
                if value == seen:
                    self.dirty.discard(name)
                else:
                    self.dirty.add(name)

    def overlaps(self, items):
        if self.dirty:
            return False
        pool = self.index
        if pool is None:
            if len(self.order) > 4 * len(items):
                return False
            pool = self.order
        return items[1] in pool and items[3] in pool


def _repeats(items):
    n = len(items)
    if n < 8 or n > _LIMIT:
        return False
    prefix = items[:32]
    m = len(prefix)
    # A collision in a short sample matters more for a long batch.
    return (m - len(set(prefix))) * (n + 2 * m) >= m * m


def _evaluate(score, post, items, fields, batch):
    reads = batch if batch is not None else fields
    if batch is not None and batch.results is not None:
        index = batch.index
        if index is None:
            index = dict(zip(batch.order, batch.results))
        try:
            values = tuple(map(index.__getitem__, items))
        except KeyError:
            missing = set(items).difference(index)
        else:
            batch.index = index
            return values
    elif _repeats(items):
        index = {}
        missing = set(items)
    elif fields is None:
        return tuple(map(post, map(score, items)))
    else:
        return tuple([post(score(x, reads.__getitem__)) for x in items])

    if fields is None:
        for x in missing:
            index[x] = post(score(x))
    else:
        for x in missing:
            index[x] = post(score(x, reads.__getitem__))
    if batch is not None:
        batch.index = index if len(index) <= _LIMIT else None
    return tuple(map(index.__getitem__, items))


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n > 32 * k:
        # The kth best of any subset is a lower bound on the kth best.
        cutoff = sorted(values[::n // (16 * k)])[-k]
        positions = [i for i, v in enumerate(values) if v >= cutoff]
        positions.sort(key=values.__getitem__, reverse=True)
    else:
        positions = sorted(range(n), key=values.__getitem__, reverse=True)
    return tuple(positions[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    hot = recent = None
    replies = []
    for changes, items in frames:
        if changes:
            fields.update(changes)
            if hot is not None:
                hot.update_fields(changes)
            if recent is not None:
                recent.update_fields(changes)
        if not items:
            replies.append(())
            continue

        batch = None
        if len(items) <= _LIMIT and len(frames) > 1:
            if hot is not None and not hot.dirty and items == hot.order:
                replies.append(hot.answer)
                continue
            if recent is not None and not recent.dirty and items == recent.order:
                hot, recent = recent, hot
                replies.append(hot.answer)
                continue
            if len(items) >= 4:
                if hot is not None and hot.overlaps(items):
                    batch = hot
                elif recent is not None and recent.overlaps(items):
                    hot, recent = recent, hot
                    batch = hot
            if batch is None and len(replies) + 1 < len(frames):
                batch = _Batch(fields)
                if hot is None:
                    hot = batch
                else:
                    recent = batch

        values = _evaluate(score, post, items, fields, batch)
        if not k:
            answer = values
        elif batch is not None and batch.results == values:
            answer = batch.answer
        else:
            answer = _rank(values, k)
        if batch is not None:
            batch.order, batch.results, batch.answer = items, values, answer
        replies.append(answer)
    return tuple(replies)
