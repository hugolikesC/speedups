"""Direct evaluation with bounded, job-local suppression of repeated work."""


class _Memo(dict):
    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields

    def __missing__(self, item):
        if self.fields:
            value = self.post(self.score(item, self.fields.get))
        else:
            value = self.post(self.score(item))
        self[item] = value
        return value


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    positions = None
    if n >= 512 and 16 * k <= n:
        # Any sample with k positions certifies a lower bound on kth place.
        step = n // max(64, 4 * k)
        sample = sorted(values[::step])
        floor = sample[-k]
        if floor > sample[0]:
            positions = [i for i, value in enumerate(values) if value >= floor]
    if positions is None:
        positions = list(range(n))
    positions.sort(key=values.__getitem__, reverse=True)
    return tuple(positions[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    previous = old_keys = memo = None
    shifted = False
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                previous = old_keys = memo = None

        if previous == items:
            replies.append(replies[-1])
            continue

        n = len(items)
        keys = None
        if 16 <= n <= 4096:
            if n <= 64:
                sample = items
            else:
                # Move both windows after a misleading prediction.
                start = n // 4 if shifted and n >= 128 else 0
                middle = start + n // 2
                sample = items[start:start + 32] + items[middle:middle + 32]
            keys = set(sample)
            if memo is not None:
                if len(memo) + n > 8192 or 2 * len(keys & memo.keys()) < len(keys):
                    memo = None
            elif old_keys is not None and len(previous) <= 2 * n:
                # Estimate overlap from two samples before indexing old values.
                common = len(keys & old_keys)
                if common >= 2 and 2 * common * len(previous) >= len(keys) * len(old_keys):
                    memo = _Memo(score, post, fields)
                    memo.update(zip(previous, values))
            if memo is None:
                repeats = len(sample) - len(keys)
                if repeats >= 2 and 2 * repeats * n >= len(sample) ** 2:
                    memo = _Memo(score, post, fields)
        else:
            memo = None

        if memo is not None:
            before = len(memo)
            values = tuple(map(memo.__getitem__, items))
            if n >= 128 and 4 * (len(memo) - before) > 3 * n:
                shifted = not shifted
        elif fields:
            values = [post(score(item, fields.get)) for item in items]
            if not k:
                values = tuple(values)
        else:
            values = tuple(map(post, map(score, items)))
        replies.append(_top(values, k) if k else values)
        previous, old_keys = items, keys
    return tuple(replies)
