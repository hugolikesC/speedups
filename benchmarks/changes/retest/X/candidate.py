"""Replay an ordered frame and repair sparse changes in place."""

from collections import defaultdict


def _different(old, new):
    return old is not new and (type(old) is not type(new) or old != new)


def run(evaluate, initial, frames):
    """Yield a fresh list for each frame. All bookkeeping belongs to this run."""
    state = initial.copy()
    get = state.get
    users = defaultdict(set)

    def record(key):
        users[key].add(current)
        return get(key)

    # Each subscript assigns current before a possible miss. Only the miss
    # factory calls evaluate, so duplicates share even a False or None answer.
    answers = defaultdict(lambda: evaluate(current, record))
    previous = row = offsets = pressure = None
    partial = False
    hot = floor = 0
    pending = {}
    for delta, requests in frames:
        # Empty frames write an overlay. No reads can observe intermediate
        # writes, so apply just the last write per key before the next reads.
        if not requests:
            pending.update(delta)
            yield []
            continue
        if pending:
            pending.update(delta)
            delta, pending = pending, {}

        n = len(requests)
        same = requests == previous
        if same and not delta:
            yield row.copy()
            continue
        if same and partial:
            # At least one position lacks read tracking. Only an unchanged
            # logical snapshot suffices to replay the entire row.
            for key, value in delta.items():
                if _different(get(key), value):
                    break
            else:
                yield row.copy()
                continue

        # In this mode both indexes are empty. Continued overlapping bursts
        # go straight to evaluation, which still sees the full new snapshot.
        if (pressure is not None and len(delta) >= floor
                and not pressure.isdisjoint(delta)):
            state.update(delta)
            if not same:
                previous = requests.copy()
                offsets = None
            row = [evaluate(r, get) for r in requests]
            yield row.copy()
            continue

        dirty = set()
        if delta:
            if users:
                keys = delta if len(delta) <= 2 * len(users) else users.keys() & delta.keys()
                for key in keys:
                    if key in users and _different(get(key), delta[key]):
                        # Old paths may add extra invalidations, never hide one.
                        dirty.update(users.pop(key))
            # None is an exact tombstone because reads use only dict.get.
            state.update(delta)
        if same and not partial and not dirty:
            yield row.copy()
            continue

        # Endpoint changes merely trigger an overlap check. They never
        # establish equality or authorize reuse.
        common = None
        churn = False
        if not same:
            if (previous is not None and len(previous) == n
                    and requests[0] != previous[0] and requests[-1] != previous[-1]):
                distinct = set(requests)
                shared = distinct.intersection(previous)
                if len(distinct) * 2 > n and len(shared) < len(distinct):
                    common = shared
                    churn = len(shared) * 2 < len(distinct)
            previous = requests.copy()
            offsets = None

        # Bypass tracking on a large invalidation burst or repeated high
        # fanout. These cutoffs affect work only, never cache validity.
        hot = hot + 1 if len(dirty) * 2 >= n else 0
        if (len(delta) * 3 >= n and len(dirty) * 5 >= n) or hot >= 3:
            pressure = set(delta)
            floor = max(1, min((n + 4) // 5, len(delta) // 2))
            hot = 0
        else:
            pressure = None

        if pressure is not None or churn:
            answers.clear()
            users.clear()
            partial = True
            row = [evaluate(r, get) for r in requests]
        else:
            for r in dirty:
                answers.pop(r, None)
            if common is not None:
                row = [answers[current := r] if r in common else evaluate(r, get)
                       for r in requests]
                partial = True
            elif same and not partial and len(dirty) * 7 < n:
                # Pay for the position index only on the first sparse repair.
                if offsets is None:
                    offsets = defaultdict(list)
                    for i, r in enumerate(requests):
                        offsets[r].append(i)
                for r in dirty:
                    positions = offsets.get(r)
                    if positions:
                        value = answers[current := requests[positions[0]]]
                        for i in positions:
                            row[i] = value
            else:
                row = [answers[current := r] for r in requests]
                partial = False
        yield row.copy()
