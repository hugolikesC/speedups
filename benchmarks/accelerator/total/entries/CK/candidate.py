"""Find periodic reuse at either stage by sampling a sparse set of positions."""


def _index(keys):
    n = len(keys)
    if n > 32:
        step = int(n ** 0.5)
        # A dense prefix plus a grid reaching the last index covers every lag.
        sample = keys[:step] + keys[step:-step:step] + keys[-step:]
        if len(set(sample)) == len(sample):
            return None
    groups = dict.fromkeys(keys)
    return groups if len(groups) < n else None


def run(prepare, finish, items):
    n = len(items)
    if not n:
        return ()
    if items[0] == items[-1] and items.count(items[0]) == n:
        return (finish(prepare(items[0])),) * n

    raw = _index(items)
    middle = tuple(map(prepare, items if raw is None else raw))
    if middle[0] == middle[-1] and middle.count(middle[0]) == len(middle):
        return (finish(middle[0]),) * n

    ready = _index(middle)
    if ready is None:
        answers = map(finish, middle)
    else:
        # Only existing values change. Both key iterators keep the same order.
        ready.update(zip(ready, map(finish, ready)))
        answers = map(ready.__getitem__, middle)

    if raw is None:
        return tuple(answers)
    # Stream one reply per raw key straight into the index before expansion.
    raw.update(zip(raw, answers))
    del middle, ready, answers
    return tuple(map(raw.__getitem__, items))
