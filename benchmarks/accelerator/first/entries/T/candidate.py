"""Share the second stage selectively, even for entirely new source keys."""

_LIMIT = 4096


class _Posts(dict):
    __slots__ = ("post",)

    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        value = self.post(raw)
        if len(self) == _LIMIT:
            self.clear()
        self[raw] = value
        return value


def _top(values, k, shared):
    if k == 1:
        return (values.index(max(values)),)
    if shared and k <= 32 and 8 * k <= len(values):
        # Multiple raw classes may tie for the best final score.
        high = max(values)
        if values.count(high) >= k:
            winners = []
            i = -1
            for _ in range(k):
                i = values.index(high, i + 1)
                winners.append(i)
            return tuple(winners)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    memo = None
    last_items = last_raw = None
    last_sample = direct_values = None
    replies = []

    for changes, items in frames:
        if changes:
            fields.update(changes)
        elif items == last_items:
            replies.append(replies[-1])
            continue
        last_items = items
        n = len(items)

        if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
            x = items[0]
            raw = [score(x) if fields is None else score(x, fields.__getitem__)] * n
        elif fields is None:
            raw = list(map(score, items))
        else:
            raw = [score(x, fields.__getitem__) for x in items]

        if raw == last_raw:
            replies.append(replies[-1])
            continue

        sample = saved = None
        if not n:
            reply = ()
        elif raw[0] == raw[-1] and raw.count(raw[0]) == n:
            if k:
                reply = tuple(range(k))
            else:
                one = post(raw[0]) if memo is None else memo[raw[0]]
                reply = (one,) * n
        else:
            shared = memo is not None and raw[0] in memo and raw[-1] in memo
            if n >= 32:
                # Unequal strides reduce alignment with a repeating sequence.
                mid = n // 2
                stride = 1 + n // 48
                probe = raw[:mid:stride] + raw[mid::stride + 1]
                sample = set(probe)
                overlap = last_sample is not None and len(sample & last_sample) >= 3
                shared = shared or overlap or len(probe) - len(sample) >= 3
                if overlap and direct_values is not None:
                    # Only now pay to index the previous direct evaluation.
                    if memo is None:
                        memo = _Posts(post)
                    elif len(memo) + len(last_raw) > _LIMIT:
                        memo.clear()
                    memo.update(zip(last_raw, direct_values))

            if shared:
                if memo is None:
                    memo = _Posts(post)
                values = tuple(map(memo.__getitem__, raw))
            else:
                values = tuple(map(post, raw))
                if sample is not None and n <= _LIMIT:
                    saved = values
            reply = _top(values, k, shared) if k else values

        replies.append(reply)
        last_raw, last_sample, direct_values = raw, sample, saved
    return tuple(replies)
