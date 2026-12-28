"""Late indexing of completed results within one job."""


class _Lookup(dict):
    def __init__(self, keys, values, evaluate):
        super().__init__(zip(keys, values))
        self.evaluate = evaluate

    def __missing__(self, key):
        value = self.evaluate(key)
        self[key] = value
        return value


def _index(keys, values, score, post, fields):
    if fields is None:
        return _Lookup(keys, values, lambda x: post(score(x)))
    return _Lookup(keys, values, lambda x: post(score(x, fields.__getitem__)))


def _leaders(values, k):
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        changes, items = frames[0]
        n = len(items)
        if n < 32:
            if not n:
                return ((),)
            uniform = n == 1 or (items[0] == items[-1] and items.count(items[0]) == n)
            if k and uniform:
                return (tuple(range(k)),)
            if initial:
                fields = dict(initial)
                if changes:
                    fields.update(changes)
                if uniform:
                    return ((post(score(items[0], fields.__getitem__)),) * n,)
                values = tuple([post(score(x, fields.__getitem__)) for x in items])
            else:
                if uniform:
                    return ((post(score(items[0])),) * n,)
                values = tuple(map(post, map(score, items)))
            return (_leaders(values, k) if k else values,)

    fields = dict(initial) if initial else None
    previous = prior_values = prior_raw = None
    reply = transformed = None
    source = finals = None
    answers = []
    for changes, items in frames:
        # Drop field-dependent work only. The post function has no reader.
        if changes:
            if len(changes) > 4:
                fields.update(changes)
                previous = source = None
            else:
                for name, replacement in changes:
                    if fields[name] != replacement:
                        fields[name] = replacement
                        previous = source = None

        n = len(items)
        if not n:
            answers.append(())
            continue
        if k and n == 1:
            answers.append((0,))
            continue
        if items == previous:
            answers.append(reply)
            continue

        # Promote an ordered result only when the new request suggests reuse.
        middle = items[n // 2]
        if source is not None:
            if middle not in source:
                source = None
        elif (previous and len(previous) <= 4 * n
              and middle in previous and items[n // 4] in previous):
            source = _index(previous, prior_values, score, post, fields)

        if source is not None:
            values = tuple(map(source.__getitem__, items))
        elif n < 32:
            if fields is None:
                values = tuple(map(post, map(score, items)))
            else:
                values = tuple([post(score(x, fields.__getitem__)) for x in items])
        else:
            # A native tuple scan avoids hashing every item to gauge repeats.
            copies = items.count(middle)
            if copies == n:
                keys = (middle,)
            else:
                keys = dict.fromkeys(items) if copies >= 3 else items
            if fields is None:
                raw = list(map(score, keys))
            else:
                raw = [score(x, fields.__getitem__) for x in keys]

            # These are actual scores from this frame, even after an edit.
            if raw != prior_raw:
                probe = raw[len(raw) // 2]
                if finals is not None and probe not in finals:
                    finals = None
                repeats = raw.count(probe) if finals is None and len(raw) >= 32 else 0
                if repeats == len(raw):
                    transformed = (post(probe),) * repeats
                elif repeats >= 3:
                    distinct = dict.fromkeys(raw)
                    finals = _Lookup(distinct, map(post, distinct), post)
                    transformed = tuple(map(finals.__getitem__, raw))
                else:
                    convert = finals.__getitem__ if finals is not None else post
                    transformed = tuple(map(convert, raw))
                prior_raw = raw
            if copies == n:
                values = transformed * n
            elif copies >= 3:
                source = _index(keys, transformed, score, post, fields)
                values = tuple(map(source.__getitem__, items))
            else:
                values = transformed

        if not k:
            reply = values
        elif values != prior_values:
            reply = _leaders(values, k)
        answers.append(reply)
        previous, prior_values = items, values
    return tuple(answers)
