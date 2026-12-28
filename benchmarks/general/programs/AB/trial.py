"""Maintain ordered membership only for the groups requested in an online job."""

from bisect import bisect_left, insort
from itertools import chain, islice
from random import Random


_GROUPS = 8
_LIMIT = 32


def _positions(keys, key):
    start = 0
    while True:
        try:
            i = keys.index(key, start)
        except ValueError:
            return
        yield i
        start = i + 1


def _answer(kind, rows, positions, arg):
    if kind == "notify":
        return tuple(rows[i][0] for i in positions if rows[i][1] & arg)
    if kind == "fill":
        picks = []
        remaining = arg
        for i in positions:
            lot, available = rows[i]
            taken = min(remaining, available)
            picks.append((lot, taken))
            remaining -= taken
            if not remaining:
                break
        return tuple(picks), remaining
    if kind == "dispatch":
        x, y = arg
        best = None
        for i in positions:
            vehicle, u, v = rows[i]
            distance = abs(x - u) + abs(y - v)
            if best is None or distance < best[0]:
                best = distance, vehicle
        return best
    raise ValueError("unknown operation")


def direct(payload):
    kind, initial, rows, requests = payload
    keys = list(initial)
    out = []
    for edits, target, arg in requests:
        for i, new in edits:
            keys[i] = new
        out.append(_answer(kind, rows, _positions(keys, target), arg))
    return tuple(out)


def strong(payload):
    """Full reverse index with ordered inserts and deletes."""
    kind, initial, rows, requests = payload
    keys = list(initial)
    groups = {}
    for i, key in enumerate(keys):
        groups.setdefault(key, []).append(i)
    out = []
    for edits, target, arg in requests:
        for i, new in edits:
            old = keys[i]
            if old != new:
                group = groups[old]
                group.pop(bisect_left(group, i))
                if not group:
                    del groups[old]
                insort(groups.setdefault(new, []), i)
                keys[i] = new
        out.append(_answer(kind, rows, groups.get(target, ()), arg))
    return tuple(out)


def optimized(payload):
    """Bounded, demand-built reverse index patched on every assignment."""
    kind, initial, rows, requests = payload
    keys = list(initial)
    active = {}
    out = []
    for edits, target, arg in requests:
        for i, new in edits:
            old = keys[i]
            if old == new:
                continue
            group = active.get(old)
            if group is not None:
                group.pop(bisect_left(group, i))
            group = active.get(new)
            if group is not None:
                if len(group) == _LIMIT:
                    del active[new]
                else:
                    insort(group, i)
            keys[i] = new

        group = active.get(target)
        if group is None:
            matches = _positions(keys, target)
            group = list(islice(matches, _LIMIT + 1))
            if len(group) > _LIMIT:
                group = chain(group, matches)
            else:
                if len(active) == _GROUPS:
                    del active[next(iter(active))]
                active[target] = group
        out.append(_answer(kind, rows, group, arg))
    return tuple(out)


def label():
    return (
        "Deliver events to subscribers as topic assignments change",
        "Quote first-in first-out picks as stock lots move between bins",
        "Find the nearest vehicle as dispatch zones change",
        "Deliver events to a different topic on every request",
    )


def _job(draw, kind, group_count, members):
    n = 3072
    base = (1 << 40) + draw(1 << 20)
    keys = [base + draw(n // 2) for _ in range(n)]
    groups = [base + n + draw(1000) + 1000 * i for i in range(group_count)]
    # Assign multiple members to each selected group at scattered row positions.
    order = list(range(n))
    for i in range(group_count * members + 32):
        j = i + draw(n - i)
        order[i], order[j] = order[j], order[i]
    pools = []
    for j, key in enumerate(groups):
        pool = order[j * members:(j + 1) * members]
        for i in pool:
            keys[i] = key
        pools.append(pool)

    if kind == "notify":
        rows = tuple((10000 + i, 1 + draw(15)) for i in range(n))
    elif kind == "fill":
        rows = tuple((20000 + i, 1 + draw(20)) for i in range(n))
    else:
        rows = tuple((30000 + i, draw(500), draw(500)) for i in range(n))

    requests = []
    for t in range(32):
        if kind == "notify":
            # One subscription leaves and another joins the current topic.
            j = t % group_count
            pool = pools[j]
            k = draw(members)
            incoming = order[group_count * members + t]
            outgoing, pool[k] = pool[k], incoming
            edits = ((outgoing, keys[incoming]), (incoming, groups[j]))
            arg = 1 << draw(4)
        elif kind == "fill":
            # Move a lot into alternating bins. Quotes do not consume inventory.
            j = t % 2
            source = pools[1 - j]
            moved = source.pop(draw(len(source)))
            pools[j].append(moved)
            edits = ((moved, groups[j]),)
            arg = 1 + draw(100)
        else:
            # A shift handoff swaps vehicles between zones every few requests.
            j = draw(group_count)
            edits = ()
            if t % 3 == 0:
                other = (j + 1) % group_count
                a, b = draw(members), draw(members)
                u, v = pools[j][a], pools[other][b]
                pools[j][a], pools[other][b] = v, u
                edits = ((u, groups[other]), (v, groups[j]))
            arg = draw(500), draw(500)
        requests.append((edits, groups[j], arg))
    return kind, tuple(keys), rows, tuple(requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    return {
        "first": _job(draw, "notify", 3, 6),
        "second": _job(draw, "fill", 2, 8),
        "third": _job(draw, "dispatch", 3, 5),
        "adverse": _job(draw, "notify", 32, 6),
    }
