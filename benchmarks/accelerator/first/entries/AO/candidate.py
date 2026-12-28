"""Keep one proven batch through bursts and adapt both map stages on misses."""

from itertools import repeat


def _domain(xs):
    """Choose between mapping directly and expanding a distinct-key table."""
    n = len(xs)
    if n < 24:
        return xs
    if n >= 96:
        sample = xs[::n // 32]
        if len(set(sample)) == len(sample):
            return xs
    keys = dict.fromkeys(xs)
    return keys if 4 * len(keys) <= 3 * n else xs


def _expand(keys, values, xs):
    table = dict(zip(keys, values))
    return tuple(map(table.__getitem__, xs))


def _evaluate(score, post, fields, keys):
    if fields:
        raw = map(score, keys, repeat(fields.__getitem__))
    else:
        raw = map(score, keys)
    if len(keys) >= 128:
        # A diverse source can collapse to a few distinct post inputs.
        raw = tuple(raw)
        codes = _domain(raw)
        if len(codes) < len(raw):
            return _expand(codes, map(post, codes), raw)
    return tuple(map(post, raw))


def _fresh(score, post, fields, items, keys):
    values = _evaluate(score, post, fields, keys)
    if len(keys) < len(items):
        return _expand(keys, values, items)
    return values


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _edit(fields, changes, delta):
    """Remember only fields currently different from the protected state."""
    edited = False
    for name, value in changes:
        old = fields[name]
        if old != value:
            if name not in delta:
                delta[name] = old
            elif delta[name] == value:
                del delta[name]
            fields[name] = value
            edited = True
    return edited


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    stream = iter(frames)
    changes, items = next(stream)
    if changes:
        fields.update(changes)
    keys = _domain(items)
    values = _fresh(score, post, fields, items, keys)
    answer = _reply(values, k)
    if len(frames) == 1:
        return (answer,)

    replies = [answer]
    hot = last = (items, keys, values, answer)
    delta = {}
    index = None
    repeats = 0
    for changes, items in stream:
        edited = changes and _edit(fields, changes, delta)
        same = items == last[0]
        if same and not edited:
            replies.append(last[3])
            repeats += 1
            if repeats == 2 and items != hot[0]:
                # Promote a repeated challenger. Retain the displaced page
                # only if its field state still agrees with the current one.
                if delta:
                    hot = last
                else:
                    hot, last = last, hot
                delta.clear()
                index = None
                repeats = 0
            continue

        repeats = 0
        protected = items == hot[0]
        if protected and not delta:
            # Preserve a second page across alternation, unless fields moved.
            if edited:
                last = hot
            replies.append(hot[3])
            continue

        if same:
            keys = last[1]
        elif protected:
            keys = hot[1]
        else:
            keys = None

        # Index the protected page only on evidence of overlapping requests.
        n = len(items)
        values = None
        if not delta and n >= 24 and len(hot[0]) <= 3 * n:
            if index is None and items[0] in hot[0]:
                index = dict(zip(hot[0], hot[2]))
            if index and items[0] in index and items[-1] in index:
                try:
                    values = tuple(map(index.__getitem__, items))
                except KeyError:
                    missing = tuple(set(items).difference(index))
                    index.update(zip(missing, _evaluate(score, post, fields, missing)))
                    values = tuple(map(index.__getitem__, items))
                    if len(index) > 2 * len(hot[0]):
                        index = None

        if values is None:
            if keys is None:
                keys = _domain(items)
            values = _fresh(score, post, fields, items, keys)
        answer = _reply(values, k)
        last = (items, keys, values, answer)
        replies.append(answer)
    return tuple(replies)
