"""Replay complete batches, then promote overlapping batches to an item map."""


class _Reads(dict):
    """The first access to a field records its value for later validation."""

    __slots__ = ("fields",)

    def __init__(self, fields):
        self.fields = fields

    def __missing__(self, name):
        value = self[name] = self.fields[name]
        return value


class _Values(dict):
    """Only used after seeing duplicates or evidence of overlap."""

    __slots__ = ("score", "post", "reads")

    def __init__(self, score, post, reads):
        self.score = score
        self.post = post
        self.reads = reads

    def __missing__(self, item):
        if self.reads is None:
            raw = self.score(item)
        else:
            raw = self.score(item, self.reads.__getitem__)
        value = self[item] = self.post(raw)
        return value


def _conflict(reads, changes):
    for name, value in changes:
        if reads.get(name, value) != value:
            return True
    return False


def _evaluate(score, post, items, reads, memo):
    if memo is not None:
        return tuple(map(memo.__getitem__, items))
    if reads is not None:
        return tuple(post(score(x, reads.__getitem__)) for x in items)
    return tuple(map(post, map(score, items)))


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        memo = None
        if len(items) >= 16:
            sample = items[:32]
            if 4 * len(set(sample)) <= 3 * len(sample):
                memo = _Values(score, post, fields)
        return (_reply(_evaluate(score, post, items, fields, memo), k),)

    archive = {}
    replies = []
    last = None
    last_tag = seed_items = ()
    reads = memo = probe = None
    prior_values = prior_reply = None

    for changes, items in frames:
        if changes:
            fields.update(changes)
            if reads and _conflict(reads, changes):
                # Frozen witnesses can still validate an old reply on return.
                reads = memo = probe = None

        if last and items == last[0] and (not changes or not _conflict(last[1], changes)):
            replies.append(last[2])
            continue

        n = len(items)
        tag = (n, items[0], items[n // 2], items[-1]) if n else ()
        saved = archive.get(tag)
        if last:
            # Look up before replacing, so alternating jobs can share a tag.
            archive[last_tag] = last
        last_tag = tag
        if (saved and items == saved[0]
                and (not initial or saved[1].items() <= fields.items())):
            last = saved
            replies.append(saved[2])
            continue

        # The sample decides only how to compute a miss. No unverified hit
        # uses it as evidence that two requests have equal answers.
        sample = items[:32] if n >= 16 else ()
        distinct = set(sample) if sample else None
        overlap = (distinct and probe and len(seed_items) <= 2 * n
                   and (memo is None or len(memo) <= 4 * n)
                   and 2 * len(distinct & probe) >= len(distinct))
        if not overlap:
            memo = None
            if initial:
                reads = _Reads(fields)
        if memo is None and (overlap or (sample and 4 * len(distinct) <= 3 * len(sample))):
            memo = _Values(score, post, reads)
            if overlap:
                memo.update(zip(seed_items, prior_values))

        values = _evaluate(score, post, items, reads, memo)

        if k and values == prior_values:
            reply = prior_reply
        else:
            reply = _reply(values, k)
        prior_values, prior_reply = values, reply
        seed_items, probe = items, distinct
        last = (items, reads, reply)
        replies.append(reply)
    return tuple(replies)
