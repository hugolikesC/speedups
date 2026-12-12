"""Bounded admission and conservative invalidation for pure incremental queries."""

from collections import defaultdict
from time import perf_counter_ns as clock

_WINDOW = 2048
_ENTRIES = 4096
_READS = 32768
_PROBE_NS = 165


def run(evaluate, initial, frames):
    """Yield one fresh ordered list after each complete edit."""
    state = initial.copy()
    del initial
    get = state.get
    hot = {}
    lookup = hot.get
    missing = object()
    watchers = defaultdict(set)
    remaining = _READS
    recent = set()
    older = set()
    cost_ns = pause = burst = 0

    def read(key):
        nonlocal remaining
        if remaining:
            watchers[key].add(request)  # Includes absent keys and branch selectors.
            remaining -= 1
        return get(key)

    for delta, ids in frames:
        n, edits = len(ids), len(delta)
        before = len(hot)
        if before and edits:
            keys = delta if edits < 12 else watchers.keys() & delta.keys()
            for key in keys:
                prior, new = get(key), delta[key]
                if type(prior) is not type(new) or prior != new:
                    for victim in watchers.pop(key, ()):
                        hot.pop(victim, None)
            # Stale subscriptions to other fields can only cause extra misses.
            del keys
        if None in delta.values():
            for key, value in delta.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
        else:
            state.update(delta)
        del delta
        if not n:
            del ids
            yield []
            continue

        # Try a whole list of hits when the edit spared every cached result.
        if before and len(hot) == before and n <= 2 * before:
            try:
                out = [hot[x] for x in ids]
            except KeyError:
                pass
            else:
                del ids
                yield out
                continue

        # Back off temporarily if a large edit just evicted most cheap answers.
        if before >= 4 and 2 * len(hot) < before and cost_ns < 1600 and 20 * edits > n:
            pause, burst = 16, edits
            hot.clear()
            watchers.clear()
            remaining = _READS

        if not hot and cost_ns and (
            (pause and 3 * edits >= burst)
            or cost_ns < 130
            or (cost_ns < 380 and 8 * edits >= n)
            or (cost_ns < 900 and 2 * edits >= n)
        ):
            start = clock()
            out = [evaluate(x, get) for x in ids]
            cost_ns = (clock() - start) // n
            if pause:
                pause -= 1
            del ids
            yield out
            continue

        # Retain a bounded sample even when the request list is enormous.
        track = bool(hot)
        if track:
            current = set()
        else:
            step = (n + _WINDOW - 1) // _WINDOW
            current = set(ids if step == 1 else ids[::step])
        # Estimate saved direct work per sampled ID from the last timed batch.
        if not track and cost_ns:
            overlap = len(current & recent)
            if older and overlap * cost_ns < _PROBE_NS * len(current):
                overlap += len((current - recent) & older)
            track = overlap * cost_ns >= _PROBE_NS * len(current)
            if not track:
                # Recheck soon when the last sample had little useful reuse.
                pause, burst = 3, 0

        if not track:
            start = clock()
            if n <= _WINDOW and 5 * len(current) < 4 * n:
                answers = {x: evaluate(x, get) for x in current}
                out = [answers[x] for x in ids]
                cost_ns = (clock() - start) // len(current)
                del answers
            else:
                out = [evaluate(x, get) for x in ids]
                cost_ns = (clock() - start) // n
        else:
            pause = 0
            out = []
            # A first sighting costs no dependency bookkeeping. Admission
            # requires a sighting in an earlier sampled frame.
            for request in ids:
                value = lookup(request, missing)
                if value is missing:
                    if request not in recent and request not in older:
                        value = evaluate(request, get)
                        if len(current) < _WINDOW:
                            current.add(request)
                    elif remaining and len(hot) < _ENTRIES:
                        value = evaluate(request, read)
                        if remaining:  # Never publish an incomplete trace.
                            hot[request] = value
                    else:
                        value = evaluate(request, get)
                out.append(value)
            if not remaining or len(hot) == _ENTRIES:
                hot.clear()
                watchers.clear()
                remaining = _READS

        if len(recent) + len(current) > _WINDOW:
            older, recent = recent, current
        elif current:
            recent.update(current)
        del current, ids
        yield out
