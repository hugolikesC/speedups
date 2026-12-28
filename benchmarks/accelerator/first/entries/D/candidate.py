"""Reuse adjacent replies, with field tracking only for a likely repeat."""


class _Observed(dict):
    """Snapshot the fields actually used by a single evaluation of a row."""
    __slots__ = ("state",)

    def __missing__(self, name):
        value = self.state[name]
        self[name] = value
        return value


def _values(score, post, state, items):
    if (len(items) > 1 and items[0] == items[-1]
            and items.count(items[0]) == len(items)):
        value = score(items[0]) if state is None else score(items[0], state.__getitem__)
        return (post(value),) * len(items)
    if state is None:
        return tuple(map(post, map(score, items)))
    return tuple(post(score(x, state.__getitem__)) for x in items)


def _repair(score, post, state, old, values, items):
    # Match disjoint blocks from opposite ends, even after a length change.
    left, right, old_right = 0, len(items), len(old)
    limit = min(right, old_right)
    while left + 32 <= limit and old[left:left + 32] == items[left:left + 32]:
        left += 32
    while (left + 32 <= min(right, old_right)
           and old[old_right - 32:old_right] == items[right - 32:right]):
        right -= 32
        old_right -= 32
    if not left and right == len(items):
        return _values(score, post, state, items)
    middle = _values(score, post, state, items[left:right])
    return values[:left] + middle + values[old_right:]


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if not initial and not k and len(frames) == 1:
        return (_values(score, post, None, frames[0][1]),)

    state = dict(initial) if initial else None
    replies = []
    previous = values = observed = None
    for index, (changes, items) in enumerate(frames):
        dirty = False
        if changes:
            if previous is not None:
                for name, value in changes:
                    if (observed is None or name in observed) and state[name] != value:
                        dirty = True
                        break
            state.update(changes)
        if not dirty and items == previous:
            replies.append(replies[-1])
            continue

        observed = None
        if (initial and index + 1 < len(frames) and frames[index + 1][0]
                and items == frames[index + 1][1]):
            # Pay to record dependencies only before the same requests with writes.
            observed = _Observed()
            observed.state = state
            current = _values(score, post, observed, items)
        elif (not dirty and previous is not None and len(items) >= 32
              and len(previous) >= 32
              and (items[0] == previous[0] or items[-1] == previous[-1])):
            current = _repair(score, post, state, previous, values, items)
        else:
            current = _values(score, post, state, items)

        if not k:
            reply = current
        elif current == values:
            reply = replies[-1]
        elif k == 1:
            reply = (current.index(max(current)),)
        else:
            reply = tuple(sorted(range(len(current)), key=current.__getitem__,
                                 reverse=True)[:k])
        replies.append(reply)
        previous, values = items, current
    return tuple(replies)
