"""Bounded reuse of repeated integer inputs and scores within one job."""

from functools import lru_cache


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n >= 64 and values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))

    key = values.__getitem__
    if n < 96 or 8 * k > n:
        return tuple(sorted(range(n), key=key, reverse=True)[:k])

    # Later ties with the prefix cutoff cannot displace a prefix winner.
    width = max(32, 4 * k)
    leaders = sorted(range(width), key=key, reverse=True)[:k]
    cutoff = values[leaders[-1]]
    if cutoff == values[leaders[0]] and cutoff == max(values):
        return tuple(leaders)
    better = [i for i in range(width, n) if values[i] > cutoff]
    if better:
        leaders.extend(better)
        leaders.sort(key=key, reverse=True)
        del leaders[k:]
    return tuple(leaders)


def _shared_prefix(old, new):
    # The first 48 positions already matched. Stop at a small unchecked tail.
    lo, hi = 48, min(len(old), len(new))
    while hi - lo > 16:
        mid = (lo + hi) // 2
        if old[lo:mid] == new[lo:mid]:
            lo = mid
        else:
            hi = mid
    return lo


def run(score, post, k, payload):
    initial, frames = payload
    state = dict(initial) if initial else None
    answers = []
    previous = previous_raw = previous_values = None
    by_item = by_score = None

    for changes, items in frames:
        if changes:
            state.update(changes)
            if by_item is not None:
                by_item.cache_clear()
        elif items == previous:
            answers.append(answers[-1])
            continue

        n = len(items)
        raw = None
        if n and items[0] == items[-1] and items.count(items[0]) == n:
            if k:
                answers.append(tuple(range(k)))
                previous, previous_raw, previous_values = items, None, None
                continue
            first = score(items[0], state.__getitem__) if initial else score(items[0])
            values = (post(first),) * n
        elif n < 96:
            if initial:
                values = tuple(post(score(x, state.__getitem__)) for x in items)
            else:
                values = tuple(map(post, map(score, items)))
        else:
            prefix = items[:48]
            # In a longer frame, even a few repeats suggest scope for reuse.
            limit = 36 if n < 256 else 43 if n < 768 else 46
            if len(set(prefix)) <= limit:
                if by_item is None:
                    if initial:
                        by_item = lru_cache(1024)(lambda x: post(score(x, state.__getitem__)))
                    else:
                        by_item = lru_cache(1024)(lambda x: post(score(x)))
                values = tuple(map(by_item, items))
            elif not changes and previous_values is not None and prefix == previous[:48]:
                keep = _shared_prefix(previous, items)
                tail = items[keep:]
                if initial:
                    rest = tuple(post(score(x, state.__getitem__)) for x in tail)
                else:
                    rest = tuple(map(post, map(score, tail)))
                values = previous_values[:keep] + rest
            else:
                # Observe the actual raw results once, before applying post.
                if initial:
                    raw = [score(x, state.__getitem__) for x in items]
                else:
                    raw = tuple(map(score, items))
                if raw == previous_raw:
                    previous = items
                    answers.append(answers[-1])
                    continue
                if len(set(raw[:48])) <= limit:
                    if by_score is None:
                        by_score = lru_cache(512)(lambda x: post(x))
                    values = tuple(map(by_score, raw))
                else:
                    values = tuple(map(post, raw))

        if not k:
            answers.append(values)
        elif values == previous_values:
            answers.append(answers[-1])
        else:
            answers.append(_rank(values, k))
        previous, previous_raw, previous_values = items, raw, values
    return tuple(answers)
