"""Adaptive exact evaluation for streams of complete edits."""
from operator import itemgetter


class _Memo(dict):
    """Misses on first appearances can bypass dependency recording."""
    __slots__ = ("current", "evaluate", "read", "get_value", "admit")

    def __missing__(self, q):
        if self.admit is not None and q not in self.admit:
            return self.evaluate(q, self.get_value)
        self.current[0] = q
        value = self[q] = self.evaluate(q, self.read)
        return value


def _validate(evaluate, get, requests, proofs):
    """Check the last read values. Intervening edits can cancel each other."""
    def trace(key):
        x = seen[key] = get(key)
        return x

    out = []
    for q in requests:
        proof = proofs.get(q)
        if proof is not None:
            answer, seen = proof
            for key, old in seen.items():
                new = get(key)
                if type(new) is not type(old) or new != old:
                    break
            else:
                out.append(answer)
                continue
        seen = {}
        answer = evaluate(q, trace)
        proofs[q] = answer, seen
        out.append(answer)
    return out


def _evict(get, delta, users, memo):
    """Drop readers of changed keys and count edits with multiple subscribers."""
    drop = memo.pop
    wide = 0
    keys = users.keys() & delta.keys() if len(delta) > len(users) else delta
    for key in keys:
        if key not in users:
            continue
        old, new = get(key), delta[key]
        if type(old) is type(new) and new == old:
            continue
        targets = users.pop(key)
        if type(targets) is str:
            drop(targets, None)
        else:
            wide += 1
            for q in targets:
                drop(q, None)
    return wide


def run(evaluate, initial, frames):
    """Consume one frame per yield and assemble every list from current answers."""
    state = initial.copy()
    compact_at = 2048 + 2 * len(state)
    get = state.get
    proofs, users = {}, {}
    insert = users.setdefault
    current = [None]

    def read(key):
        # A key starts with one subscriber and grows a set only on fanout.
        q = current[0]
        old = insert(key, q)
        if type(old) is str:
            if old != q:
                users[key] = {old, q}
        else:
            old.add(q)
        return get(key)

    memo = _Memo()
    memo.current, memo.evaluate, memo.read, memo.get_value = current, evaluate, read, get
    previous = None
    pause = floor = ceiling = peak = installs = 0
    absent = object()
    for delta, requests in frames:
        n, d = len(requests), len(delta)
        # A deleted key and an absent key both read as None.
        if len(state) > compact_at:
            state = {k: v for k, v in state.items() if v is not None}
            get = memo.get_value = state.get
            compact_at = 2048 + 2 * len(state)
        if not n:
            if users and d:
                _evict(get, delta, users, memo)
            state.update(delta)
            yield []
            continue

        # On a small view, compare its saved values on demand. Proofs can
        # survive other modes because every one is checked before reuse.
        if n <= 12:
            if memo or users:
                memo.clear()
                users.clear()
            previous = None
            pause = installs = 0
            state.update(delta)
            if len(proofs) > 1024:
                proofs.clear()
            yield _validate(evaluate, get, requests, proofs)
            continue

        if pause:
            # Keep invalidating any survivors while admission is suspended.
            if d < floor or n > ceiling:
                pause = 0
            else:
                pause -= 1
                if memo:
                    _evict(get, delta, users, memo)
                state.update(delta)
                if memo:
                    fetch = memo.get
                    yield [evaluate(q, get) if (v := fetch(q, absent)) is absent else v
                           for q in requests]
                else:
                    yield [evaluate(q, get) for q in requests]
                continue

        size = len(memo)
        wide = _evict(get, delta, users, memo) if d and users else 0
        state.update(delta)
        loss = size - len(memo)
        # A handful of shared edits can invalidate most answers. In that
        # case keep survivors. For broad rewrites retire the index entirely.
        sweeping = loss * 2 > size and wide >= 2
        bulk = d * 3 >= n and (not size or 8 * loss >= size)
        if sweeping or bulk:
            pause = 32
            floor = max(1, min(d // 2, n // 8))
            ceiling = 4 * n
            if bulk:
                memo.clear()
                users.clear()
                installs = 0
            previous = None
            yield [evaluate(q, get) for q in requests]
            continue

        # A new request window may never recur. Remember the IDs without
        # recording dependencies until there is evidence of overlap.
        if previous and requests[0] not in previous and previous.isdisjoint(requests):
            previous = set(requests)
            yield [evaluate(q, get) for q in requests]
            continue

        # Edges left by abandoned branches only invalidate extra answers.
        # Rebuild occasionally to limit this overhead.
        if installs > max(1024, 32 * peak):
            users.clear()
            memo.clear()
            installs = 0
        peak = max(peak, n)
        remaining = len(memo)
        memo.admit = previous
        previous = set(requests)
        results = list(itemgetter(*requests)(memo))
        installs += len(memo) - remaining
        yield results
