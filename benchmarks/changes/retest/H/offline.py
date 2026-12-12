"""Offline minimum evaluator calls for a fixed order of read-only requests."""
from heapq import heapify, heappop, heappush


def _states(initial, frames, eager):
    state, revisions = initial.copy(), {}
    for delta, requests in frames:
        for key, value in delta.items():
            old = state.get(key)
            if eager and (type(old) is not type(value) or old != value):
                revisions[key] = revisions.get(key, 0) + 1
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        yield state, revisions, requests


def _call(evaluate, request, state, revisions):
    history = []

    def read(key):
        value = state.get(key)
        history.append((key, type(value), value, revisions.get(key, 0)))
        return value

    answer = evaluate(request, read)
    return (request, tuple(history)), answer


def trace(evaluate, initial, frames, *, eager=False):
    """Run every position once. Return immutable (ID, history) pairs without answers."""
    pages = []
    for state, revisions, requests in _states(initial, frames, eager):
        for request in requests:
            page, _ = _call(evaluate, request, state, revisions)
            pages.append(page)
    return tuple(pages)


def _links(pages, latest):
    # At most one outgoing and one incoming candidate per position.
    after = [-1] * len(pages)
    last = {}
    for j, page in enumerate(pages):
        key = page[0] if latest else page
        i = last.get(key)
        if i is not None and pages[i] == page:
            after[i] = j
        last[key] = j
    return after


def _pack(after, slots, bypass, blocked=()):
    # Optional admission uses gaps [i,j). Compulsory service uses the
    # interior positions [i+1,j), leaving one slot for the current request.
    shift = 0 if bypass else 1
    limit = slots - shift
    live, heap, removed = set(), [], set(blocked)
    for i, end in enumerate(after):
        start = i + shift
        live.discard(start)
        if end <= start or end in removed:
            continue  # Empty interiors always fit.
        live.add(end)
        heappush(heap, -end)
        if len(live) > limit:
            # Expired ends are smaller than every live end.
            victim = -heappop(heap)
            live.remove(victim)
            removed.add(victim)
        if len(heap) > 2 * max(1, limit):
            heap = [-j for j in live]
            heapify(heap)
    return tuple((i, j) for i, j in enumerate(after) if j >= 0 and j not in removed)


def _retained(pages, after, slots):
    # One slot per ID, yet bypass can preserve an older version. Relax the
    # per-ID constraint for an upper bound and branch on a violating pair.
    # Earliest finish separately per ID bounds the answer from above.
    # Packing that subset is already optimal if the slot limit never binds.
    last, disjoint, upper = {}, [-1] * len(after), 0
    for j, i in sorted((j, i) for i, j in enumerate(after) if j >= 0):
        key = pages[i][0]
        if i >= last.get(key, -1):
            disjoint[i], last[key] = j, j
            upper += 1
    best = _pack(disjoint, slots, True)
    pending = [frozenset()]
    while pending and len(best) < upper:
        blocked = pending.pop()
        plan = _pack(after, slots, True, blocked)
        if len(plan) <= len(best):
            continue
        last_end = {}
        for i, j in plan:
            request = pages[i][0]
            prior = last_end.get(request, -1)
            if prior > i:
                pending.append(blocked | {prior})
                pending.append(blocked | {j})
                break
            last_end[request] = j
        else:
            best = plan
    return best


def schedule(pages, slots, *, policy="latest", bypass=True):
    """Return optimal (save_at, hit_at) intervals in zero-based request order.

    latest discards an older version on any conflicting request.
    retained may keep one older version instead of admitting a miss.
    multi allows different versions to use different slots.
    """
    if type(slots) is not int or slots < 0:
        raise ValueError("slots must be a nonnegative integer")
    if policy not in ("latest", "retained", "multi"):
        raise ValueError("unknown storage policy")
    if type(bypass) is not bool:
        raise ValueError("bypass must be a boolean")
    if pages and not bypass and not slots:
        raise ValueError("compulsory service needs at least one slot")
    latest = policy == "latest" or (policy == "retained" and not bypass)
    after = _links(pages, latest)
    if policy == "retained" and bypass and slots > 1:
        return _retained(pages, after, slots)
    return _pack(after, slots, bypass)


def minimum(pages, slots, *, policy="latest", bypass=True):
    """Exact evaluation count, excluding the separate offline trace pass."""
    return len(pages) - len(schedule(pages, slots, policy=policy, bypass=bypass))


def _validate(page, request, state, revisions):
    saved, history = page
    if saved != request:
        raise ValueError("unexpected request at scheduled hit")
    for key, kind, value, revision in history:
        current = state.get(key)
        if (type(current) is not kind or current != value
                or revisions.get(key, 0) != revision):
            raise ValueError("invalid read certificate")


def replay(evaluate, initial, frames, plan, *, eager=False):
    """Realize a schedule on a second pass over the same input, checking every hit."""
    arcs = iter(plan)
    upcoming = next(arcs, None)
    cache = {}
    i = 0
    for state, revisions, requests in _states(initial, frames, eager):
        output = []
        for request in requests:
            if i in cache:
                page, answer = cache.pop(i)
                _validate(page, request, state, revisions)
            else:
                page, answer = _call(evaluate, request, state, revisions)
            if upcoming is not None and i == upcoming[0]:
                cache[upcoming[1]] = page, answer
                upcoming = next(arcs, None)
            output.append(answer)
            del page, answer
            i += 1
        yield output
    if cache or upcoming is not None:
        raise ValueError("schedule and request stream have different positions")


def frame_minimum(pages, lengths, slots):
    """Latest-only variant with free local scratch and a limit between frames."""
    if type(slots) is not int or slots < 0:
        raise ValueError("slots must be a nonnegative integer")
    after, last, pos = [], {}, 0
    for length in lengths:
        if type(length) is not int or length < 0 or pos + length > len(pages):
            raise ValueError("bad frame size")
        unique = {}
        for request, history in pages[pos:pos + length]:
            if unique.setdefault(request, history) != history:
                raise ValueError("two histories for the same ID in one frame")
        pos += length
        # Place every incoming endpoint before every outgoing endpoint.
        base, width = len(after), len(unique)
        after.extend([-1] * (2 * width))
        for i, (request, history) in enumerate(unique.items()):
            if request in last:
                start, old = last[request]
                if old == history:
                    after[start] = base + i
            last[request] = base + width + i, history
    if pos != len(pages):
        raise ValueError("missing frame lengths")
    return len(after) // 2 - len(_pack(after, slots, True))
