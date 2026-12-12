"""Incremental evaluation over a forward-only stream of complete edits."""

from collections import defaultdict
from time import perf_counter_ns


class _Overlay(dict):
    """Avoid copying a large base up front. Explicit None masks a deletion."""

    __slots__ = ("base_get",)

    def __missing__(self, key):
        value = self.base_get(key)
        self[key] = value
        return value


def _same(a, b):
    return a is b or (type(a) is type(b) and a == b)


class _Answers(dict):
    """Valid answers indexed by request, with reverse links from observed reads."""

    __slots__ = ("evaluate", "lookup", "links", "owner")

    def __init__(self, evaluate, lookup):
        self.evaluate = evaluate
        self.lookup = lookup
        self.links = {}

    def __missing__(self, request):
        # One shared, single-use token per evaluation, even for repeated reads.
        self.owner = [request]
        value = self.evaluate(request, self.read)
        self[request] = value
        return value

    def read(self, key):
        owner = self.owner
        group = self.links.setdefault(key, owner)
        if group is not owner:
            # A key with one reader needs no separate dictionary.
            if type(group) is list:
                if group:
                    self.links[key] = {group[0]: group, owner[0]: owner}
                else:
                    self.links[key] = owner
            else:
                group[owner[0]] = owner
        return self.lookup(key)

    def invalidate(self, delta):
        """Retire affected evaluations against the state before this edit."""
        links = self.links
        if len(delta) > 8 and links.keys().isdisjoint(delta):
            return (), None
        keys = delta if len(delta) < 4 * len(links) else delta.keys() & links.keys()
        dirty = []
        trigger = None
        for key in keys:
            if key not in links or _same(self.lookup(key), delta[key]):
                continue
            group = links.pop(key)
            for token in (group,) if type(group) is list else group.values():
                if token:
                    # Emptying the token deactivates every other link to this
                    # exact evaluation, including links on abandoned paths.
                    request = token.pop()
                    del self[request]
                    dirty.append(request)
                    trigger = key
            if not self:
                links.clear()
                break
        return dirty, trigger


def _positions(requests):
    index = {request: i for i, request in enumerate(requests)}
    if len(index) != len(requests):
        index = defaultdict(list)
        for i, request in enumerate(requests):
            index[request].append(i)
    return index


def _patch(dirty, index, requests, fetch, buffer):
    for request in dirty:
        loc = index.get(request)
        if type(loc) is int:
            buffer[loc] = fetch(requests[loc])
        elif loc is not None:
            value = fetch(requests[loc[0]])
            for i in loc:
                buffer[i] = value


def run(evaluate, initial, frames):
    """Yield a new ordered result list after applying each complete delta."""
    if len(initial) > 8192:
        state = _Overlay()
        state.base_get = initial.get
        read = state.__getitem__
    else:
        state = initial.copy()
        read = state.get

    memo = _Answers(evaluate, read)
    fetch = memo.__getitem__
    panel = buffer = index = None
    anchor = None
    tiny = 1
    delay = cold = admissions = 0
    for delta, requests in frames:
        n = len(requests)

        # On initially tiny batches, time real work before paying for links.
        if tiny:
            if n <= 9:
                state.update(delta)
                if not n:
                    yield []
                elif tiny == 1:
                    start = perf_counter_ns()
                    out = [evaluate(r, read) for r in requests]
                    tiny = 48 if perf_counter_ns() - start < 440 + 120 * n else 0
                    yield out
                else:
                    tiny -= 1
                    yield [evaluate(r, read) for r in requests]
                continue
            tiny = 0

        # During broad churn, keep surviving answers but temporarily avoid
        # building new links. Retry sooner when the edit pattern changes.
        if delay and (not delta or 4 * len(delta) < width or n > 4 * last_size
                      or (hot in delta and _same(read(hot), delta[hot]))):
            delay = 0
        dirty = ()
        if delta:
            if memo and memo.links:
                old = len(memo)
                dirty, trigger = memo.invalidate(delta)
                if delay and dirty and costly:
                    delay = 0
                elif not delay and (len(dirty) == old or
                                    (old >= 5 and 5 * len(dirty) >= old)):
                    delay, cold = 32, 0
                    hot, width, last_size, distinct = trigger, len(delta), n, old
                    costly = False
            state.update(delta)

        if not n:
            panel = buffer = index = None
            yield []
            continue
        if delay:
            panel = buffer = index = None
            trial = delay == 32 and 3 * len(dirty) < 2 * distinct
            delay = max(0, delay - (1 if hot in delta or len(delta) > 8 else 8))
            if trial:
                start = perf_counter_ns()
            if n > 2 * distinct:
                local = {r: memo[r] if r in memo else evaluate(r, read)
                         for r in dict.fromkeys(requests)}
                out = list(map(local.__getitem__, requests))
            elif memo:
                out = [memo[r] if r in memo else evaluate(r, read) for r in requests]
            else:
                out = [evaluate(r, read) for r in requests]
            if trial:
                costly = perf_counter_ns() - start > 26 * n + 220 * len(dirty)
            yield out
            continue

        same_panel = requests == panel
        if same_panel and not dirty:
            cold = 0
            yield buffer.copy()
            continue
        if cold >= 2 and not same_panel:
            # Sample demand after consecutive batches without a single hit.
            probes = requests[0], requests[n // 2], requests[-1]
            if anchor not in probes and memo.keys().isdisjoint(probes):
                anchor = probes[1]
                cold = cold + 1 if cold < 32 else 0
                panel = buffer = index = None
                yield [evaluate(r, read) for r in requests]
                continue

        before = len(memo)
        if same_panel:
            if 6 * len(dirty) < n:
                if index is None:
                    index = _positions(requests)
                _patch(dirty, index, requests, fetch, buffer)
            else:
                buffer = list(map(fetch, requests))
            yield buffer.copy()
        elif n >= 10:
            panel, index = requests.copy(), None
            buffer = list(map(fetch, requests))
            yield buffer.copy()
        else:
            panel = buffer = index = None
            yield list(map(fetch, requests))

        added = len(memo) - before
        cold = cold + 1 if added == n else 0
        admissions += added
        # Periodically release abandoned links and long tails of old IDs.
        if admissions > 8192 and (admissions > 12 * len(memo)
                                  or len(memo) > max(16384, 8 * n)):
            memo.clear()
            memo.links.clear()
            panel = buffer = index = None
            cold = admissions = 0
