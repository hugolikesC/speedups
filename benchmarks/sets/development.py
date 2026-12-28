"""Six public development profiles for stable top-k after score replacements."""

from random import Random


def _urgent(rng):
    n = 12_288
    scores = [rng.randrange(100_000) for _ in range(n)]
    leader = rng.randrange(n)
    scores[leader] = 100_000
    scores[(leader + 2) % n] = scores[(leader + 1) % n]
    requests = [()]
    for t in range(1, 96):
        changed = {i: rng.randrange(100_000) for i in rng.sample(range(n), rng.randrange(1, 7))}
        if t % 3:
            # Resolve the previous escalation and mark the next one.
            changed[leader] = rng.randrange(100_000)
            leader = rng.randrange(n)
            changed[leader] = 100_000
        else:
            changed.pop(leader, None)
        requests.append(tuple(changed.items()))
    return (tuple(scores), 1), requests


def _drift(rng):
    n, k = 4096, 32
    scores = tuple(30_000 - 3 * i + rng.randrange(4) for i in range(n))
    scores = scores[:-1] + (scores[-2],)
    requests = []
    for t in range(80):
        if t == 19:
            requests.append(())
            continue
        ids = rng.sample(range(k - 22, k + 34), rng.randrange(6, 29))
        requests.append(tuple((i, scores[i] + rng.randrange(-68, 69)) for i in ids))
    return (scores, k), requests


def _ratings(rng):
    n = 6144
    scores = tuple(rng.randrange(6) for _ in range(n))
    requests = []
    for t in range(72):
        if t == 36:
            requests.append(())
            continue
        ids = rng.sample(range(n), rng.randrange(96, 225))
        requests.append(tuple((i, rng.randrange(6)) for i in ids))
    return (scores, 256), requests


def _steady(rng):
    n = 10_240
    current = [rng.randrange(-2000, 2001) for _ in range(n)]
    initial = tuple(current)
    requests = []
    for t in range(88):
        if t % 8 == 7:
            base = rng.randrange(n // 256) * 256
            changes = tuple((i, rng.randrange(-2000, 2001)) for i in range(base, base + 256))
            for i, value in changes:
                current[i] = value
        elif t % 3:
            changes = ()
        else:
            # Resend a known snapshot without changing its contents.
            changes = tuple((i, current[i]) for i in rng.sample(range(n), rng.randrange(5, 30)))
        requests.append(changes)
    return (initial, 160), requests


def _refresh(rng):
    n = 2048
    scores = tuple(rng.randrange(-20_000, 20_001) for _ in range(n))
    scores = scores[:-1] + (scores[-2],)
    ids = list(range(n))
    requests = []
    for t in range(64):
        if t % 4 == 3:
            requests.append(())
        else:
            rng.shuffle(ids)
            requests.append(tuple((i, rng.randrange(-20_000, 20_001)) for i in ids))
    return (scores, 1024), requests


def _shift(rng):
    n = 8192
    scores = tuple(rng.randrange(-500, 501) for _ in range(n))
    requests = [()]
    for t in range(1, 72):
        if 24 <= t < 48:
            size = rng.randrange(512, 1025)
        else:
            size = rng.randrange(1, 9) if t < 24 else rng.randrange(5)
        ids = rng.sample(range(n), size)
        requests.append(tuple((i, rng.randrange(-500, 501)) for i in ids))
    return (scores, 768), requests


def cases(seed):
    """Return six independent (spec, requests) samples in a fixed order."""
    rng = Random(seed)
    return {
        "urgent-front": _urgent(rng),
        "rank-drift": _drift(rng),
        "coarse-ratings": _ratings(rng),
        "steady-board": _steady(rng),
        "wide-refresh": _refresh(rng),
        "season-shift": _shift(rng),
    }
