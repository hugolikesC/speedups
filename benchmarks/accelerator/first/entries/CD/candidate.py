"""First-job mapping with exact tie handling and sparse ranking updates."""


def _select(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n >= 64 and values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    if n < 64 or 12 * k > n:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # A subset's kth score is a lower bound on the whole frame's kth score.
    # A stride near sqrt(n/k) balances sample and survivor counts on a mix.
    step = 1 << (((n // k).bit_length() - 1) // 2)
    sample = sorted(values[::step])
    bound = sample[-k]
    if sample[-1] == bound and max(values) == bound:
        ids = []
    else:
        ids = [i for i, value in enumerate(values) if value > bound]
        ids.sort(key=values.__getitem__, reverse=True)
        if len(ids) >= k:
            return tuple(ids[:k])

    # No sort for the boundary tie, and no repeated scans of the same prefix.
    i = -1
    while len(ids) < k:
        i = values.index(bound, i + 1)
        ids.append(i)
    return tuple(ids)


def _stage(fn, xs):
    keys = dict.fromkeys(xs)
    if len(keys) * 2 > len(xs):
        return tuple(map(fn, xs))
    answers = dict(zip(keys, map(fn, keys)))
    return tuple(map(answers.__getitem__, xs))


def _repair(xs, final, changed, prior, cutoff):
    # No key can place more than its first k occurrences.
    k = len(prior)
    pool = set(prior)
    for x in changed:
        if final[x] >= cutoff:
            i = -1
            try:
                for _ in range(k):
                    i = xs.index(x, i + 1)
                    pool.add(i)
            except ValueError:
                pass
    best = sorted(pool, key=lambda i: (-final[xs[i]], i))[:k]
    last = best[-1]
    value = final[xs[last]]
    # Every unaffected outsider still trails the old boundary.
    if value > cutoff or (value == cutoff and last <= prior[-1]):
        return tuple(best)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        changes, xs = frames[0]
        first = score
        if initial:
            state = dict(initial)
            state.update(changes)

            def first(x):
                return score(x, state.__getitem__)
        if len(xs) < 64:
            values = tuple(map(post, map(first, xs)))
        else:
            values = _stage(post, _stage(first, xs))
        return (_select(values, k),)

    evaluate = score
    if initial:
        fields = dict(initial)
        users = {}

        def evaluate(x):
            def read(name):
                group = users.get(name)
                if group is None:
                    users[name] = {x}
                else:
                    group.add(x)
                return fields[name]
            return score(x, read)

    final = {}
    projected = {}
    previous = None
    replies = []
    for changes, xs in frames:
        same = previous == xs
        if changes:
            dirty = set()
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    dirty.update(users.pop(name, ()))
            # A key may have old subscriptions after a branch switch.
            old = {x: final.pop(x) for x in dirty if x in final}

        if same:
            if not changes or not old:
                replies.append(replies[-1])
                continue
            missing = tuple(active.intersection(old))
        else:
            active = set(xs)
            missing = tuple(active.difference(final))

        if missing:
            raw = tuple(map(evaluate, missing))
            unseen = tuple(set(raw).difference(projected))
            if unseen:
                projected.update(zip(unseen, map(post, unseen)))
            final.update(zip(missing, map(projected.__getitem__, raw)))

        reply = None
        if same:
            # The old answer survives if every changed value was and stays
            # below the old last winner, including its position tie break.
            for x in missing:
                before, after = old[x], final[x]
                if before == after:
                    continue
                if not k or max(before, after) > cutoff:
                    break
                if before == cutoff or after == cutoff:
                    if prefix is None:
                        prefix = set(xs[:last + 1])
                    if x in prefix:
                        break
            else:
                replies.append(replies[-1])
                continue
            if k and 16 * k <= len(xs) and len(missing) <= 3:
                reply = _repair(xs, final, missing, replies[-1], cutoff)

        if reply is None:
            reply = _select(tuple(map(final.__getitem__, xs)), k)
        if k:
            last = reply[-1]
            cutoff = final[xs[last]]
            prefix = None
        replies.append(reply)
        previous = xs
    return tuple(replies)
