"""Incremental evaluation with reverse subscriptions and demand-driven refresh."""

from collections import defaultdict
from time import perf_counter_ns


class _Memo(dict):
    __slots__ = ("load",)

    def __missing__(self, key):
        value = self[key] = self.load(key)
        return value


def _expire(delta, get, reverse, answers):
    """Detach changed buckets. A shared one-item list expires just once."""
    dirty = []
    keys = reverse.keys() & delta.keys() if len(delta) > 16 else delta
    for key in keys:
        users = reverse.get(key)
        if not users:
            continue
        old, new = get(key), delta[key]
        if old is new or (type(old) is type(new) and old == new):
            continue
        del reverse[key]
        for ticket in users.values():
            if ticket:
                request = ticket.pop()
                del answers[request]
                dirty.append(request)
    return dirty


def _compact(reverse, answers):
    """Discard expired subscriptions on inputs that rarely change."""
    for key in list(reverse):
        live = {q: t for q, t in reverse[key].items() if t and q in answers}
        if live:
            reverse[key] = live
        else:
            del reverse[key]


def run(evaluate, initial, frames):
    """Yield a fresh list per frame and consume no future frames."""
    # None is a deletion marker. The read interface also returns None for absence.
    if len(initial) > 4096:
        state = _Memo()
        state.load = initial.get
        get = state.__getitem__
    else:
        state = initial.copy()
        get = state.get

    answers = _Memo()
    reverse = defaultdict(dict)
    current = ticket = None

    def plain(key):
        return get(key)

    def read(key):
        reverse[key][current] = ticket
        return get(key)

    def compute(request):
        nonlocal current, ticket
        current = request
        ticket = [request]
        return evaluate(request, read)

    answers.load = compute
    lookup = answers.__getitem__
    previous = batch = positions = None
    history = set()
    pending = {}
    active = trial = costly = False
    pause, delay = 0, 8
    total = misses = losses = expired = 0
    sweep_at = 4096

    for delta, requests in frames:
        # Empty frames still commit edits. Only the last write per key matters
        # before the next observation, including a deletion or a reversion.
        if not requests:
            pending.update(delta)
            yield []
            continue
        if pending:
            pending.update(delta)
            delta, pending = pending, {}
        if pause:
            state.update(delta)
            pause -= 1
            yield [evaluate(q, plain) for q in requests]
            continue

        n = len(requests)
        # No subscribed input changed, so the previous projection also stays valid.
        if (n == 1 and active and requests[0] in answers
                and reverse.keys().isdisjoint(delta)):
            state.update(delta)
            total += 1
            yield [answers[requests[0]]]
            continue
        dirty = _expire(delta, get, reverse, answers) if delta and reverse else ()
        state.update(delta)
        valid = len(answers)
        expired += len(dirty)
        if expired and (expired > max(2048, valid) or len(reverse) > sweep_at):
            _compact(reverse, answers)
            sweep_at = max(4096, 2 * len(reverse))
            expired = 0

        warming = not active
        if warming:
            if trial and len(dirty) > valid:
                # Most pilot results expired before any opportunity for reuse.
                answers.clear()
                reverse.clear()
                expired, sweep_at = 0, 4096
                history.clear()
                trial = False
                pause, delay = delay, min(128, 2 * delay)
                yield [evaluate(q, plain) for q in requests]
                continue

            if n > 16:
                old_size = len(history)
                history.update(requests)
                if not old_size and 2 * len(history) > n:
                    # Two disjoint slices of real demand. The second slice has
                    # no dependency trace, so its results stay out of the cache.
                    t0 = perf_counter_ns()
                    out = list(map(lookup, requests[:8]))
                    t1 = perf_counter_ns()
                    out.extend([evaluate(q, plain) for q in requests[8:16]])
                    direct = perf_counter_ns() - t1
                    costly = direct > 5600 or 2 * direct > t1 - t0
                    if costly:
                        out.extend(map(lookup, requests[16:]))
                        history.clear()
                        active = True
                        window = max(192, 3 * n)
                    else:
                        trial = True
                        out.extend([evaluate(q, plain) for q in requests[16:]])
                    yield out
                    continue
                if 3 * (len(history) - old_size) > n:
                    trial = False
                    if len(history) > max(8192, 8 * n):
                        history.clear()
                    yield [evaluate(q, plain) for q in requests]
                    continue

            history.clear()
            trial = False
            active = True
            window = max(192, 2 * n)

        # An unchanged sequence can reuse its private result vector. For a
        # sparse edit patch unique positions, otherwise project by request ID.
        if n < 32:
            previous = batch = positions = None
            out = [answers[q] for q in requests]
        else:
            if previous != requests:
                previous = requests.copy()
                positions = None
                batch = list(map(lookup, requests))
            elif dirty:
                if 10 * len(dirty) <= n and positions is None:
                    positions = dict(zip(requests, range(n)))
                if positions is not None and len(positions) == n and 10 * len(dirty) <= n:
                    for q in dirty:
                        i = positions.get(q)
                        if i is not None:
                            batch[i] = answers[q]
                else:
                    batch = list(map(lookup, requests))
            out = batch.copy()

        if warming:
            # Give a newly admitted working set one batch to populate.
            yield out
            continue
        total += n
        losses += len(dirty)
        misses += len(answers) - valid
        if total >= window:
            limit = 0.65 if costly else 0.20
            if misses > limit * total and (losses > total // 6 or misses > 0.90 * total):
                answers.clear()
                reverse.clear()
                expired, sweep_at = 0, 4096
                previous = batch = positions = None
                active = costly = False
                pause, delay = delay, min(128, 2 * delay)
            else:
                delay = 8
                if len(answers) > max(16384, 8 * n):
                    # Retain the current working set on very long streams.
                    for q in answers.keys() - set(requests):
                        del answers[q]
                    _compact(reverse, answers)
                    sweep_at = max(4096, 2 * len(reverse))
                    expired = 0
            total = misses = losses = 0
        yield out
