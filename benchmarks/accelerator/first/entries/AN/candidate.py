"""Start with direct maps and admit repeated work within a job."""

_LIMIT = 2048


class _Observed(dict):
    """One entry per field actually read since the last invalidation."""

    def __missing__(self, name):
        value = self.current[name]
        self[name] = value
        return value


class _Answers(dict):
    """A bounded map of final values. Misses still evaluate the real request."""

    def __missing__(self, item):
        if self.fields is None:
            value = self.post(self.score(item))
        else:
            value = self.post(self.score(item, self.fields.__getitem__))
        if len(self) < _LIMIT:
            self[item] = value
        return value


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = observed = None
    if initial:
        current = dict(initial)
        if len(frames) == 1:
            fields = current
        else:
            fields = observed = _Observed()
            observed.current = current

    last_items = older_items = hot_items = None
    last_values = last_reply = older_reply = hot_reply = None
    memo = prior_keys = None
    replies = []
    for changes, items in frames:
        if changes:
            current.update(changes)
            if observed:
                for name, value in changes:
                    if name in observed and observed[name] != value:
                        observed.clear()
                        last_items = older_items = hot_items = None
                        memo = prior_keys = None
                        break

        # Protect a confirmed repeat from unrelated one-off batches.
        if items == last_items:
            hot_items, hot_reply = items, last_reply
            replies.append(last_reply)
            continue
        if items == hot_items:
            replies.append(hot_reply)
            continue
        if items == older_items:
            hot_items, hot_reply = items, older_reply
            replies.append(older_reply)
            continue

        n = len(items)
        use = False
        keys = None
        if n >= 8:
            if memo:
                hits = ((items[0] in memo) + (items[n // 2] in memo)
                        + (items[-1] in memo))
                use = hits >= 2
            if not use:
                prefix = items[:64]
                keys = set(prefix)
                overlap = prior_keys and len(keys & prior_keys) * 2 >= len(keys)
                if overlap or len(keys) * 4 <= len(prefix) * 3:
                    memo = _Answers()
                    memo.fields, memo.score, memo.post = fields, score, post
                    if overlap:
                        memo.update(zip(last_items[:n], last_values[:n]))
                    use = True

        if use:
            values = tuple(map(memo.__getitem__, items))
        elif fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            values = tuple(post(score(x, fields.__getitem__)) for x in items)

        if not k:
            reply = values
        elif values == last_values:
            # This comparison stays valid even across a field change.
            reply = last_reply
        else:
            reply = _rank(values, k)
        replies.append(reply)
        prior_keys = keys if not use and n <= _LIMIT else None
        older_items, older_reply = last_items, last_reply
        last_items, last_values, last_reply = items, values, reply
    return tuple(replies)
