"""Choose reuse at the item and raw score stages from small prefixes."""


_LIMIT = 4096


def _answer(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    width = max(64, 8 * k)
    if 4 * width >= n:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # Later ties cannot displace the last winner from the prefix.
    best = sorted(range(width), key=values.__getitem__, reverse=True)[:k]
    floor = values[best[-1]]
    best.extend(i for i in range(width, n) if values[i] > floor)
    if len(best) > k:
        best.sort(key=values.__getitem__, reverse=True)
    return tuple(best[:k])


def _finish(post, raw, outputs):
    if 64 <= len(raw) <= _LIMIT and len(set(raw[:32])) <= 16:
        unique = dict.fromkeys(raw)
        if 8 * len(unique) > 7 * len(raw) and not outputs:
            return tuple(map(post, raw))
        if len(outputs) + len(unique) > _LIMIT:
            outputs.clear()
        for value in unique:
            if value not in outputs:
                outputs[value] = post(value)
        return tuple(map(outputs.__getitem__, raw))
    return tuple(map(post, raw))


def _observe(score, item, state, users):
    def read(name):
        users[name].add(item)
        return state[name]
    return score(item, read)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if not initial and len(frames) == 1 and len(frames[0][1]) < 32:
        return (_answer(tuple(map(post, map(score, frames[0][1]))), k),)
    state = dict(initial)
    replies = []
    previous = prefix = None
    results, outputs = {}, {}
    users = None
    backed = False
    budget = _LIMIT
    resume = 0

    for step, (changes, items) in enumerate(frames):
        changed = False
        if changes:
            before = len(results)
            for name, value in changes:
                if state[name] != value:
                    state[name] = value
                    changed = True
                    if users:
                        for item in users[name]:
                            results.pop(item, None)
                        users[name].clear()
            if changed and (not users or 2 * len(results) < before):
                if users:
                    resume = step + 3
                results.clear()
                users = None
                budget = _LIMIT
        # An identical request also survives writes that hit no tracked key.
        if (not changed or (backed and users and len(results) == before)) and previous == items:
            replies.append(replies[-1])
            continue
        backed = False
        previous = items

        n = len(items)
        if n < 32 or n > _LIMIT:
            if initial:
                values = tuple(post(score(x, state.__getitem__)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
            replies.append(_answer(values, k))
            prefix = None
            continue

        sample = set(items[:32])
        recurring = prefix is not None and 2 * len(sample & prefix) >= len(sample)
        prefix = sample
        if results and sample <= results.keys():
            try:
                values = tuple(map(results.__getitem__, items))
            except KeyError:
                pass  # A later key needs actual scoring.
            else:
                backed = True
                replies.append(_answer(values, k))
                continue

        retain = recurring and step >= resume and step + 1 < len(frames)
        unique = None
        if len(sample) <= 20 or retain or (results and recurring):
            unique = dict.fromkeys(items)
            missing = [x for x in unique if x not in results] if results else unique
            if 8 * len(missing) > 7 * n and (results or not retain):
                # The prefix exaggerated reuse. Keep any existing valid keys.
                unique = None
        if unique is None:
            if initial:
                raw = [score(x, state.__getitem__) for x in items]
            else:
                raw = tuple(map(score, items))
            values = _finish(post, raw, outputs)
        else:
            # Limit cumulative admissions, including stale dependency links.
            if budget < len(missing):
                results.clear()
                users = None
                budget = _LIMIT
                missing = unique
            if (initial and retain and not results and users is None and changed
                    and len(state) <= 128):
                users = {name: set() for name in state}
            if missing:
                budget -= len(missing)
                if users:
                    raw = [_observe(score, x, state, users) for x in missing]
                elif initial:
                    raw = [score(x, state.__getitem__) for x in missing]
                else:
                    raw = tuple(map(score, missing))
                results.update(zip(missing, _finish(post, raw, outputs)))
            values = tuple(map(results.__getitem__, items))
            backed = True
        replies.append(_answer(values, k))
    return tuple(replies)
