"""Reuse equal frames, observing field reads only ahead of a likely repeat."""


class _Reads(dict):
    """Hold the values actually read while evaluating one ordered batch."""

    __slots__ = ("state",)

    def __init__(self, state):
        self.state = state

    def __missing__(self, name):
        value = self.state[name]
        self[name] = value
        return value


def _reply(score, post, k, items, source):
    n = len(items)
    if n == 1 or (n > 1 and items[0] == items[1] and items.count(items[0]) == n):
        if k:
            return tuple(range(k))
        item = items[0]
        raw = score(item) if source is None else score(item, source.__getitem__)
        return (post(raw),) * n

    if source is None:
        mapped = map(post, map(score, items))
        if not k:
            return tuple(mapped)
        values = list(mapped)
    else:
        values = [post(score(x, source.__getitem__)) for x in items]
        if not k:
            return tuple(values)

    positions = range(n)
    if k == 1:
        return (max(positions, key=values.__getitem__),)
    order = sorted(positions, key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    count = len(frames)
    if not count:
        return ()
    state = dict(initial) if initial else None

    # A repeated batch of absolute replacements is idempotent.
    first = frames[0]
    if count == 1 or (first == frames[-1] and
                      (count == 2 or frames.count(first) == count)):
        changes, items = first
        if changes:
            state.update(changes)
        return (_reply(score, post, k, items, state),) * count

    replies = []
    previous = None
    source = state
    # Nonadjacent returns to an ordered batch are safe in a plain job.
    saved = {} if state is None and count > 2 else None
    for index, (changes, items) in enumerate(frames):
        if items == previous:
            # Compare before updating. An unobserved field cannot invalidate
            # a recorded read. With the full state, every field is checked.
            for name, value in changes:
                if source.get(name, value) != value:
                    break
            else:
                if changes:
                    state.update(changes)
                replies.append(replies[-1])
                continue

        previous = items
        if saved is not None:
            reply = saved.get(items)
            if reply is not None:
                replies.append(reply)
                continue

        if changes:
            state.update(changes)
        source = state
        if state and index + 1 < count:
            edits, following = frames[index + 1]
            if edits and len(edits) < len(state) and items == following:
                source = _Reads(state)

        reply = _reply(score, post, k, items, source)
        replies.append(reply)
        if saved is not None:
            saved[items] = reply
    return tuple(replies)
