"""Cache requested results and log changing reads in dictionary insertion order."""


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _direct(score, post, k, initial, frames):
    fields = dict(initial) if initial else None
    answers = []
    previous = None
    for changes, items in frames:
        if not changes and items == previous:
            answers.append(answers[-1])
            continue
        if initial:
            if changes:
                fields.update(changes)
            values = tuple([post(score(x, fields.__getitem__)) for x in items])
        else:
            values = tuple(map(post, map(score, items)))
        answers.append(_reply(values, k))
        previous = items
    return tuple(answers)


class _Fields(dict):
    def __missing__(self, name):
        # Only fields with a future edit are absent. Repeat reads now hit.
        value = self.pending[name][0]
        self[name] = value
        return value


class _Results(dict):
    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields

    def __missing__(self, item):
        fields = self.fields
        raw = self.score(item, fields.__getitem__)
        # Temporary names follow all permanent names, even on a branch change.
        while len(fields) > self.fixed:
            name, _ = fields.popitem()
            fields.pending[name][1].append(item)
        value = self.post(raw)
        self[item] = value
        return value


def _changing(score, post, k, fields, frames, last):
    pending = {name: [fields.pop(name), []] for name in last}
    fields.pending = pending
    results = _Results(score, post, fields)
    lookup = results.__getitem__
    answers = []
    previous = prev_values = None
    for i, (changes, items) in enumerate(frames):
        before = len(results)
        if i:
            for name, new in changes:
                entry = pending[name]
                if new != entry[0]:
                    for item in entry[1]:
                        results.pop(item, None)
                    entry[1].clear()
                    entry[0] = new
                if i == last[name]:
                    fields[name] = new
                    del pending[name]
        if before == len(results) and items == previous:
            answers.append(answers[-1])
            continue
        results.fixed = len(fields)
        values = tuple(map(lookup, items))
        if k and values == prev_values:
            answers.append(answers[-1])
        else:
            answers.append(_reply(values, k))
        previous, prev_values = items, values
    return tuple(answers)


def _fixed(score, post, k, fields, frames, keys):
    for _, items in frames[3:]:
        keys.update(items)
    if fields is None:
        results = {x: post(score(x)) for x in keys}
    else:
        results = {x: post(score(x, fields.__getitem__)) for x in keys}
    lookup = results.__getitem__
    answers = []
    previous = None
    for _, items in frames:
        if items == previous:
            answers.append(answers[-1])
        else:
            answers.append(_reply(tuple(map(lookup, items)), k))
            previous = items
    return tuple(answers)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) <= 2 and max(len(frames[0][1]), len(frames[-1][1])) < 16:
        return _direct(score, post, k, initial, frames)

    # Check actual overlap before paying for read tracking.
    keys = set()
    count = 0
    for _, items in frames[:3]:
        keys.update(items)
        count += len(items)
    if not count or 4 * len(keys) > 3 * count:
        return _direct(score, post, k, initial, frames)

    # Replaying one distinct-key request requires no result table.
    first = frames[0][1]
    if len(keys) == len(first) and all(
        not frames[i][0] and frames[i][1] == first for i in range(1, len(frames))
    ):
        return _direct(score, post, k, initial, frames[:1]) * len(frames)

    fields = None
    if initial:
        last = {name: i for i in range(1, len(frames)) for name, _ in frames[i][0]}
        fields = _Fields(initial) if last else dict(initial)
        fields.update(frames[0][0])
        if last:
            return _changing(score, post, k, fields, frames, last)
    return _fixed(score, post, k, fields, frames, keys)
