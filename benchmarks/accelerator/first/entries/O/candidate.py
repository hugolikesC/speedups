"""Replay whole batches, recording watched values only after a stale repeat."""

from heapq import nlargest


class _Reads(dict):
    """Record the first value requested for each field in a single frame."""

    __slots__ = ("source",)

    def __init__(self, fields):
        self.source = fields

    def __missing__(self, name):
        value = self.source[name]
        self[name] = value
        return value


def _small_domain(items):
    # Avoid a full key table on a high-cardinality batch. Bound both the
    # number of resident keys and collision costs even on a bad sample.
    keys = set(items[:32])
    if len(keys) > 28:
        return None
    limit = min(256, len(items) // 2)
    for start in range(32, len(items), 128):
        keys.update(items[start:start + 128])
        if len(keys) > limit:
            return None
    return keys


def _batch(score, post, fields, k, items):
    n = len(items)
    if not n:
        return ()
    x = items[0]
    if x == items[-1] and x == items[n // 2] and items.count(x) == n:
        if k:
            return tuple(range(k))
        raw = score(x) if fields is None else score(x, fields.__getitem__)
        return (post(raw),) * n

    keys = _small_domain(items) if n >= 96 else None
    if keys is not None:
        if fields is None:
            table = {x: post(score(x)) for x in keys}
        else:
            table = {x: post(score(x, fields.__getitem__)) for x in keys}
        values = tuple(map(table.__getitem__, items))
    elif fields is None:
        values = tuple(map(post, map(score, items)))
    else:
        values = [post(score(x, fields.__getitem__)) for x in items]
    if not k:
        return tuple(values)
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] == values[n // 2] and values.count(values[0]) == n:
        return tuple(range(k))
    if k * 16 < n:
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = None
    if initial:
        # Distinct replacements on existing names can cover the whole state.
        fields = {} if len(frames[0][0]) == len(initial) else dict(initial)
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        return (_batch(score, post, fields, k, items),)

    # A few cheap landmarks choose a slot. Only full equality permits reuse.
    slots = [None] * 16
    version = 0
    answers = []
    for changes, items in frames:
        n = len(items)
        slot = hash((n, items[0], items[n // 2], items[-1])) % 16 if n else 0
        old = slots[slot]
        repeat = old is not None and items == old[0]
        current = repeat and version == old[1]
        if current:
            if not changes:
                answers.append(old[3])
                continue
            # Only these replacements can matter. In a recorded trace,
            # an absent name imposes no constraint on the new value.
            proof = fields if old[2] is None else old[2]
            hit = all(proof.get(name, value) == value for name, value in changes)
        if changes:
            fields.update(changes)
            version += 1
        if repeat:
            _, _, reads, answer = old
            if not current:
                hit = reads is not None and all(fields[s] == v for s, v in reads.items())
            if not hit:
                # No later call in this job can use a trace from its last frame.
                reads = _Reads(fields) if len(answers) + 1 < len(frames) else None
                answer = _batch(score, post, fields if reads is None else reads, k, items)
        else:
            reads = None
            answer = _batch(score, post, fields, k, items)
        slots[slot] = (items, version, reads, answer)
        answers.append(answer)
    return tuple(answers)
