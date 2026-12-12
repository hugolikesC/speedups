"""Post-study repair of E for a stale saved dashboard. Excluded from timings."""
from operator import itemgetter
from time import perf_counter_ns


class _Answers(dict):
    """A lookup for a requested ID either hits or records its current reads."""
    __slots__ = ("owner", "evaluate", "read")

    def __missing__(self, request):
        self.owner[0] = request
        value = self[request] = self.evaluate(request, self.read)
        return value


def _invalidate(delta, get, users, memo):
    """Remove the union of subscribers to changed keys, before applying edits."""
    size = len(memo)
    trigger = dirty = None
    largest = size // 16
    keys = users.keys() & delta.keys() if len(delta) > max(16, len(users)) else delta
    for key in keys:
        if key not in users:
            continue
        old, new = get(key), delta[key]
        if type(old) is type(new) and old == new:
            continue
        group = users.pop(key)
        if type(group) is str:
            if not largest:
                largest, trigger = 1, key
            if dirty is None:
                dirty = {group}
            else:
                dirty.add(group)
        else:
            if len(group) > largest:
                largest, trigger = len(group), key
            if dirty is None:
                dirty = group
            else:
                dirty.update(group)
    if dirty:
        if len(dirty) >= size:
            # Some subscribers may be obsolete. Discarding extra answers is safe.
            memo.clear()
            users.clear()
        else:
            evict = memo.pop
            for q in dirty:
                evict(q, None)
    return dirty, trigger


def _trial(evaluate, get, requests, memo, cautious):
    """Estimate the fraction of misses affordable on a cold batch."""
    n = len(requests)
    count = n - max(8, n // 6) if cautious else min(16, max(3, n // 32))
    left, right = requests[:count], requests[count:]
    start = perf_counter_ns()
    out = [evaluate(q, get) for q in left]
    mid = perf_counter_ns()
    out.extend(itemgetter(*right)(memo))
    stop = perf_counter_ns()
    direct = (mid - start) / count
    tracked = (stop - mid) / len(memo)
    limit = min(0.8, max(0.1, 0.85 * direct / max(1, tracked)))
    return out, range(count), limit


def _small_trial(evaluate, get, requests):
    """Count reads when there are too few requests for a split trial."""
    calls = 0

    def counted(key):
        nonlocal calls
        calls += 1
        return get(key)

    start = perf_counter_ns()
    out = [evaluate(q, counted) for q in requests]
    elapsed = perf_counter_ns() - start
    # Rough indexing allowance, in ns. This affects admission only.
    return out, elapsed > max(950, 350 * len(requests) + 100 * calls)


def run(evaluate, initial, frames):
    """Apply each complete delta and yield one fresh list in request order."""
    state = initial.copy()
    get = state.get
    compact_at = 2048 + 2 * len(state)
    users = {}
    subscribe = users.setdefault
    current = [None]

    def read(key):
        # Store a single subscriber inline and promote to a set on fanout.
        q = current[0]
        old = subscribe(key, q)
        if type(old) is str:
            if q != old:
                users[key] = {q, old}
        else:
            old.add(q)
        return get(key)

    memo = _Answers()
    memo.evaluate, memo.read, memo.owner = evaluate, read, current
    fetch = memo.get
    absent = object()
    previous = saved = slots = gaps = None
    pause = floor = ceiling = 0
    duplicates = hot = previous_hot = None
    pressure = substantial = False
    repeated = False
    tolerance = 1 / 3
    unseen = set()
    peak = 64
    installs = 0

    for delta, requests in frames:
        n = len(requests)
        if not delta:
            if n == 1 and len(memo) < 4096:
                yield [memo[requests[0]]]
                continue
            if saved is not None and not gaps and previous == requests:
                yield saved.copy()
                continue
        elif len(state) > compact_at:
            # Absent and deleted keys read identically. Limit tombstone growth.
            state = {k: v for k, v in state.items() if v is not None}
            get = state.get
            compact_at = 2048 + 2 * len(state)

        if pause:
            if n > ceiling or (hot is None and len(delta) < floor):
                pause = 0
            elif hot is not None:
                old, new = get(hot), delta.get(hot)
                if hot not in delta or (type(old) is type(new) and old == new):
                    pause = 0
            elif not memo and not repeated:
                # Full churn. Nothing is cached and the edit pressure persists.
                state.update(delta)
                pause -= 1
                if n == 1:
                    yield [evaluate(requests[0], get)]
                else:
                    yield [evaluate(q, get) for q in requests]
                continue

        dirty = None
        if delta and users:
            size = len(memo)
            dirty, trigger = _invalidate(delta, get, users, memo)
            if dirty and n and not pause:
                loss = size - len(memo)
                recurring = trigger is not None and trigger == previous_hot
                costly = loss > size * tolerance
                if loss == size or recurring or (costly and (pressure or trigger is None)):
                    hot = trigger if recurring or loss == size else None
                    floor = max(1, len(delta) // 2)
                    ceiling = max(16, 4 * n)
                    pause = 32
                    if n < 16 and not repeated and not substantial:
                        hot = None
                        memo.clear()
                        users.clear()
                pressure, previous_hot = costly, trigger
            elif not pause:
                pressure, previous_hot = False, None
        if delta:
            state.update(delta)
        if not n:
            if dirty:
                saved = None
            yield []
            continue

        same = saved is not None and requests == previous
        if pause:
            # Stop indexing misses. Retain valid hits, even a small costly subset.
            pause -= 1
            if repeated and n >= 8:
                saved = None
                if requests != duplicates:
                    duplicates = requests.copy()
                    unique = dict.fromkeys(requests)
                    order = itemgetter(*requests)
                for q in unique:
                    value = fetch(q, absent)
                    unique[q] = evaluate(q, get) if value is absent else value
                yield list(order(unique))
            elif not memo:
                saved = None
                yield [evaluate(q, get) for q in requests]
            elif same:
                if dirty:
                    # An intervening detail view may have filled an old gap.
                    # Rebuild both the valid positions and the remaining gaps.
                    gaps = []
                    for i, q in enumerate(requests):
                        value = fetch(q, absent)
                        if value is absent:
                            gaps.append(i)
                        else:
                            saved[i] = value
                for i in gaps or ():
                    saved[i] = evaluate(requests[i], get)
                yield saved.copy()
            else:
                saved = None
                yield [evaluate(q, get) if (v := fetch(q, absent)) is absent else v
                       for q in requests]
            continue

        # Periodically retire old subscriptions from previous branches.
        if installs > 64 * peak or len(memo) > 16 * peak:
            memo.clear()
            users.clear()
            installs = 0
            same = False
        if substantial and n <= 4:
            saved = None
            installs += n
            yield [memo[q] for q in requests]
            continue
        if same:
            # Untracked slots must always be refreshed before reuse.
            if gaps:
                for i in gaps:
                    saved[i] = memo[requests[i]]
                installs += len(gaps)
                gaps = None
            if not dirty:
                yield saved.copy()
                continue
            if 8 * len(dirty) <= n:
                if slots is None:
                    slots = dict(zip(requests, range(n)))
                if len(slots) == n:  # Otherwise gather every duplicate below.
                    for q in dirty:
                        i = slots.get(q)
                        if i is not None:
                            saved[i] = memo[q]
                    installs += len(dirty)
                    yield saved.copy()
                    continue

        # With little apparent overlap, defer admission until an ID recurs.
        if (not same and memo and (n >= 16 or not substantial)
                and requests[0] not in memo and requests[0] not in unseen):
            if (requests[-1] not in memo and requests[n // 2] not in memo
                    and requests[-1 - n // 8] not in memo and len(unseen) < 64):
                unseen.add(requests[0])
                if dirty:
                    saved = None
                if n < 16 and delta:
                    pause, floor, hot, ceiling = 32, 1, None, max(16, 4 * n)
                    memo.clear()
                    users.clear()
                    unseen.clear()
                    saved = None
                yield [evaluate(q, get) for q in requests]
                continue
        if len(unseen) >= 64:
            unseen.clear()

        before = len(memo)
        gaps = None
        if n < 16 and not before and delta and not substantial:
            out, substantial = _small_trial(evaluate, get, requests)
            if substantial:
                tolerance = 0.65
            else:
                pause, floor, hot, ceiling = 32, 1, None, max(16, 4 * n)
            saved = None
            yield out
            continue
        if n >= 24 and not before:
            cautious = 3 * len(delta) > n or len(state) > 8 * n
            out, gaps, tolerance = _trial(evaluate, get, requests, memo, cautious)
        elif n < 16:
            out = [memo[q] for q in requests]
        else:
            out = list(itemgetter(*requests)(memo))
        installs += len(memo) - before
        repeated = n - (len(gaps) if gaps else 0) > 2 * len(memo)
        peak = max(peak, n)
        if previous != requests:
            previous = requests.copy()
            slots = None
        saved = out.copy()
        yield out
